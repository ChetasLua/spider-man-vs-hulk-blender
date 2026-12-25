"""Shot 66. Non-destructive second portrait pass. Works on independently editable surface and motion keys.
Only accepts the native, pre-audited Snarl stage as input; no movie/image reads."""
import os,sys,time,math,json,argparse,hashlib
from pathlib import Path
import bpy, numpy as np
root=Path(__file__).resolve().parents[1];os.chdir(root);sys.path.insert(0,str(root/'code'))
from lab import lampconfig,atomic
def group_lamps(s,c,dest):
    # Keep membership constant per stage; never touch the shot file after the dry save.
    all_lamp={}
    for obj in s.objects:
        if obj.type=='LIGHT':all_lamp.setdefault(obj.data.name,[]).append(obj)
    used=sorted(all_lamp,key=lambda n:-max(o.data.energy for o in all_lamp[n]))
    groups={}
    for k,n in enumerate(used):
        obj=all_lamp[n][0]
        if k<256:idx=k
        else:
            label=n.casefold()
            idx=9+int(any(t in label for t in ['edge','rim','rear','sky','sun','strip','blue','glass','window','east','cool']))
        g='R%02d'%idx;groups.setdefault(g,[]).append(n)
    vl=s.view_layers[0]
    for key,names in groups.items():
        if not vl.lightgroups.get(key):vl.lightgroups.add(name=key)
        for name in names:
            for o in all_lamp[name]:o.lightgroup=key
    if s.world:
        vl.lightgroups.add(name='Rsky');s.world.lightgroup='Rsky'
        groups['Rsky']=['_world_']
    contains=s.use_nodes
    s.use_nodes=True;tree=s.node_tree
    if not contains:
        # The default compositor already connects Render Layers to Composite on creation.
        if not any(n.type=='COMPOSITE' for n in tree.nodes):
            p=tree.nodes.new('CompositorNodeRLayers');f=tree.nodes.new('CompositorNodeComposite')
            tree.links.new(p.outputs['Image'],f.inputs['Image'])
    s.render.use_compositing=True
    layer=tree.nodes.new('CompositorNodeRLayers')
    layer.layer=vl.name
    bpy.context.view_layer.update()
    slots=['Image']+['Combined_'+key for key in groups]
    save=tree.nodes.new('CompositorNodeOutputFile');save.base_path=str(dest.resolve());save.format.file_format='OPEN_EXR';save.format.color_depth='16';save.format.color_mode='RGBA';save.format.exr_codec='ZIP'
    save.file_slots.clear()
    for name in slots:
        if layer.outputs.get(name) is None:raise RuntimeError((name,[v.name for v in layer.outputs]))
        port=save.file_slots.new(name+'-');tree.links.new(layer.outputs[name],port)
    return groups,slots
def readlayers(dest,frame,slots):
    data=[]
    for key in slots:
        fn=dest/('%s-%04d.exr'%(key,frame))
        im=bpy.data.images.load(str(fn.resolve()),check_existing=False)
        w,h=im.size;pix=np.empty(w*h*4,dtype='f');im.pixels.foreach_get(pix);bpy.data.images.remove(im)
        img=pix.reshape(h,w,4)[::-1,:,:3];hh=min(h,round(w*1600/3840));t=(h-hh)//2
        img=img[t:t+hh]
        # 96 x 40 incident-radiance readings, never images from the target.
        x=np.rint(np.linspace(0,w,97)).astype(np.int32)
        y=np.rint(np.linspace(0,hh,41)).astype(np.int32)
        field=np.add.reduceat(np.add.reduceat(img,x[:-1],axis=1),y[:-1],axis=0)/(np.diff(y)[:,None,None]*np.diff(x)[None,:,None])
        data.append(np.clip(np.nan_to_num(field),0,1000).astype('f'))
        fn.unlink()
    np.save(dest/('flux%04d.npy'%frame),np.stack(data).astype('float16'))
def meter(s,c,frames,dest,groups=True):
    dest.mkdir(parents=True,exist_ok=True);lights,slots=group_lamps(s,c,dest) if groups else ({},[])
    readings=[]
    for f in frames:
        start=time.monotonic();s.frame_set(f);bpy.context.view_layer.update()
        name=dest/('%04d.png'%f);s.render.filepath=str(name.resolve())
        result=bpy.ops.render.render(scene=s.name,write_still=True)
        assert 'FINISHED' in result and name.is_file()
        if slots:readlayers(dest,f,slots)
        rec=dict(frame=f,camera=s.camera.name,lens=round(s.camera.data.lens,3),shift=[s.camera.data.shift_x,s.camera.data.shift_y],height=s.render.resolution_y,energy={k:bpy.data.lights[k].energy for group in lights.values() for k in group if k!='_world_'},seconds=round(time.monotonic()-start,2))
        readings.append(rec);print('METER',c['take'],f,rec['seconds'],flush=True)
    atomic(dest/'measures.json',dict(groups=lights,read=readings,aperture=[s.render.resolution_x,s.render.resolution_y],view=s.view_settings.view_transform,exposure=s.view_settings.exposure))

from isolation import audit
from mathutils import Vector
from anatomy_hulk import _basis,_volume,gate,g,ellipse,xyz,mul,mix,COLOUR,SHEEN,RELIEF,sat,_smooth_curve
from pore import _mouth,STAMP
from express import read,write
import anatomy_hulk as H
sc=bpy.context.scene
ap=argparse.ArgumentParser()
ap.add_argument('--pct',type=int,default=25);ap.add_argument('--spp',type=int,default=8)
ap.add_argument('--save',action='store_true');ap.add_argument('--all',action='store_true');ap.add_argument('--stop',type=int,default=0)
ap.add_argument('--frames',type=int,nargs='+',default=[3143,3132,3175,3187])
ap.add_argument('--probe',action='store_true');ap.add_argument('--powers',default='')
a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
assert Path(bpy.data.filepath).name=='Snarl.blend'
sc.frame_set(3143);audit(sc)
rec={'keys':[],'lights':{},'version':'Close study 4','source':hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()}
groups={}
def add(o,base,delta,n,track=None):
    if not o.data.shape_keys:o.shape_key_add(name='Basis',from_mix=False)
    kb=o.shape_key_add(name='Performance | '+n,from_mix=False)
    kb.data.foreach_set('co',np.ascontiguousarray(base+delta,dtype='f').ravel())
    kb.value=1.
    if track:
        for fr,w in track:
            kb.value=w;kb.keyframe_insert('value',frame=fr)
    rec['keys'].append([o.name,n,len(base),round(float(np.max(np.linalg.norm(delta,axis=1))),4)])
def solve(o,label):
    base=_basis(o.data)
    p=H.Paint(o,'bust',label,'face',base)
    x,y,d=H._anatomical(p);fr=gate(d,6,126)
    def E(u,v,r,h,s=0):return ellipse(x,y,u,v,r,h,s)
    up,lo=_mouth(x)
    if label in ['portrait','upper','lower','beard']:
        # Compress the midface vertically without re-opening the sealed lip.
        # Carry both dental arches along the same field as the muzzle.
        a=gate(y,178,358)*gate(y,574,453)*g(x-470,226)
        b=g(x-491,86)*g(y-227,51)
        wid=gate(y,247,331)*gate(y,478,400)
        side=np.clip((x-477)/116.,-1,1)
        z=1.85*g(y-280,49)*g(x-501,102)
        mids=gate(y,152,235)*gate(y,294,232)
        dd=-1.32*g(x-501,55)*mids
        upper=g(y-up+12,19)
        L=gate(x,338,386)*gate(x,611,564)
        lip=(upper*3.74+g(y-lo-12,22)*2.35)*L
        if label in ['portrait','beard']:
            dd+=lip-2.25*g(y-331,34)*L
        add(o,base,mul(_volume(-6.*a+8.74*side*wid+1.04*b,
            -15.62*a-3.86*b+2.5*side*a-2.4*z,dd),fr),'01 / jaw hinge and lip volume')
    if label in ['upper','lower']:
        mid=float(np.mean(x))
        inc=(y-y.min())/max(float(y.max()-y.min()),1)
        gateL=gate(inc,.14,.91)
        if label=='upper':
            add(o,base,_volume(0,gateL*(2.36+3.28*g(mid-475,53)+1.01*math.sin(mid*.47)),2.6*gateL),'05 / lower outer edge of incisors')
        else:
            add(o,base,_volume(0,2.8*(1.-gateL),-5.63*(1.-gateL)),'06 / recess lower arcade')
            if o.data.attributes.get(COLOUR):write(p,COLOUR,.56*read(p,COLOUR))
    if label in ['portrait','beard','tear','brow','lashes']:
        eye=E(582,161,56,13,.124)+E(386,144,56,16,.091)
        brow=E(586,125,57,34,.12)+E(413,111,59,35,.21)
        crease=np.zeros_like(y);pad=np.zeros_like(y)
        for cx,cy in ((582,161),(388,144)):
            t=x-cx
            seam=y-cy-12.5-.101*t+.0043*t*t+.82*np.sin(t*.122)
            pad+=g(seam-6.3,8.8)*g(t,47)
            crease+=(g(seam-13.7,2.62)+.69*g(seam-23.,3.1))*g(t,44)
        corner=E(631,171,32,24,.14)+.87*E(339,147,28,18,-.14)
        inner=E(541,146,22,24,-.64)+E(427,132,25,23,.51)
        wing=g(x-619-.28*(y-147),46)*g(y-148,29)
        snarl=E(606,216,53,46,.31)+E(409,190,44,30,-.4)
        left=(x-_smooth_curve(y,[151,173,188,218,255,302,348,378],[479,445,421,391,354,316,296,293]))
        right=(x-_smooth_curve(y,[169,188,216,260,295,326,365,389],[527,546,564,584,605,614,619,620]))
        cre=g(y-244,94)*gate(y,167,215)*(g(left,16)+.79*g(right,13.6))
        leftpad=E(333,247,71,76,-.6)
        mid=E(498,104,26,49,.18)
        tarsus=E(587,147,43,7,.123)
        # Break the accent above each iris, and turn the eyelid into an asymmetrical lower pad.
        add(o,base,mul(_volume(-1.73*inner-.84*mid,
            (1.-sat(eye))*(4.52*brow+3.02*wing-2.22*pad-1.28*snarl-1.45*inner)-2.72*tarsus,
            (1.-sat(eye))*(7.49*brow+6.7*wing+3.68*pad-1.96*crease+2.1*snarl+6.19*cre+1.82*leftpad+3.3*mid+3.1*corner)),fr),'02 / orbital weight and cheek turnover')
        t=[(3132,.84),(3137,.54),(3143,.21),(3147,.67),(3153,.36),(3161,.22),(3167,.86),(3172,.72),(3176,.13),(3183,.31),(3187,.19)]
        add(o,base,mul(_volume(-1.72*inner,(1.-sat(eye))*(-2.67*pad+.97*mid-.99*snarl),2.38*pad-1.51*crease+.91*inner),fr),'03 / lower lid follows the bite',t)
        if label=='portrait':
            c=read(p,COLOUR)
            cheek=E(610,236,62,79,.37)+.8*E(348,230,75,75,-.46)
            bulb=E(505,217,48,51,-.06)
            lip=g(y-378,56)*g(x-456,119)
            c*=np.array([1.085,1.018,.94],'f')
            c=mix(c,(.108,.111,.067),(.284*cheek+.537*bulb+.16*cre)*fr)
            c=mul(c,1.-.29*lip-.31*brow-.27*wing-.35*inner-.60*pad+.28*leftpad-.11*mid)
            write(p,COLOUR,c)
            write(p,SHEEN,read(p,SHEEN)+.2*bulb+.28*brow-.07*lip-.07*leftpad+.1*cheek)
            write(p,RELIEF,.73*read(p,RELIEF)+.12*cheek+.07*bulb)
    if label in ['portrait','beard','brow','lashes']:
        # Connect the outboard brow to the forehead and turn the underside of
        # each ala out from its base. Reduce the even vertical ribbing of the lip.
        outer=E(597,121,58,32,.11)
        nose=E(498,224,32,23,-.07)
        al=E(453,232,20,11,.23)+E(545,233,18,12,-.29)
        wingL=E(446,221,24,19,.28)
        wingR=E(546,225,21,16,-.27)
        sept=E(498,242,29,14,.02)
        pinch=E(483,113,26,42,-.32)+E(525,114,22,44,.28)
        vessel=g(x-502+.161*(y-117),6.7)*g(y-103,57)
        mass=E(573,120,45,32,.07)+E(412,116,55,34,.15)
        mid=E(475,319,116,56,.01)
        jowl=E(335,300,87,102,-.55)+.73*E(608,289,69,91,.49)
        upper=g(y-up+6.,13.7)*g(x-478,120)
        lower=g(y-lo-9.,13.7)*g(x-478,120)
        lip=(.755*np.sin(.327*x+.024*y)+.483*np.sin(.642*x-.231*y))*(.86*lower+.46*upper)
        faceL=E(343,268,56,64,-.71)
        add(o,base,mul(_volume(4.12*wingR-4.78*wingL+1.24*nose+.038*(x-475.)*jowl,
          2.85*outer+5.1*nose+4.04*sept-2.25*al-3.11*lower+1.7*upper-2.6*mass,
          6.87*nose-1.73*al+4.35*sept+1.98*wingL+4.77*wingR+2.69*pinch-5.*vessel+2.76*mass+7.65*mid+4.72*jowl+lip),fr),'07 / alar wings and the lower muzzle')
        if label=='portrait':
            cc=read(p,COLOUR)
            gain=1.+.20*nose+.15*wingL-.36*outer-.26*pinch-.17*mass-.09*mid+.09*jowl-.18*lower
            write(p,COLOUR,mul(cc,gain))
            write(p,SHEEN,read(p,SHEEN)+.27*nose+.26*wingR-.27*lower-.18*upper+.12*jowl)
        if label=='beard':
            cc=read(p,COLOUR)
            if cc is not None:write(p,COLOUR,mul(cc,1.-.23*mid))
    if label in ['pectoral','filament','neck']:
        side=gate(x,598,773)*gate(x,1169,897)
        rising=side*(.89+.11*g(y-219,103))
        back=gate(x,346,244)
        track=[(3132,.76),(3139,.974),(3146,.93),(3157,.87),(3163,.91),(3171,.97),(3180,.84),(3187,.66)]
        add(o,base,_volume(-6.*rising,-34.7*rising-17.*back,5.7*rising),'04 / bracing shoulder breath',track)
    o.data.update()
for ob in list(sc.objects):
    label=ob.get(STAMP)
    if isinstance(label,str) and ob.type=='MESH':
        groups.setdefault(label,[]).append(ob)
        solve(ob,label)
assert 'portrait' in groups and 'pectoral' in groups
for m in bpy.data.materials:
    if 'Face   •' not in m.name or not m.use_nodes:continue
    for node in m.node_tree.nodes:
        if node.type=='BUMP':
            st=node.inputs['Strength']
            if not st.is_linked:st.default_value*=.79
        if node.type=='BSDF_PRINCIPLED':
            node.inputs['Specular IOR Level'].default_value=.344
            node.inputs['Subsurface Weight'].default_value=.118
for ob in list(sc.objects):
    if ob.type!='LIGHT':continue
    for token,mult in [('Iris card',10.9),('Eye socket',1.32),('brow rake',.31),('Dentine',.72),('Dental wash',.63),('Opposed',1.06),('Chin return',.38),('Wet edge',2.07),('Through spill',1.36),('Skyline kick',1.61),('Shoulder cyan',1.32),('Shoulder edge',3.13),('Window line',1.64)]:
        if token in ob.name:
            ob.data.energy*=mult;rec['lights'][token]=round(ob.data.energy,4)
            break
def lamp(name,pos,target,w,h,power,tint,labels,shine=True):
    l=bpy.data.lights.new('Expression  /  '+name,'AREA')
    o=bpy.data.objects.new(l.name,l);sc.collection.objects.link(o)
    o.location=pos;o.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    l.shape='RECTANGLE';l.size=w;l.size_y=h;l.energy=power;l.color=tint
    o.visible_glossy=shine
    receivers=bpy.data.collections.new('Contributors  /  '+name)
    for tag in labels:
        for obj in groups.get(tag,[]):receivers.objects.link(obj)
    assert receivers.objects[:],labels
    o.light_linking.receiver_collection=receivers
    rec['lights'][name]=power
lamp('Eyeline | broken window',(.308,2.67,.048),(.076,3.29,.001),.074,.028,.665,(.65,.935,1.),['iris','white','pupil','tear'])
lamp('Crest | shoulder ridge',(.326,3.804,.34),(.22,3.54,.016),.052,.18,.427,(.63,.855,1.),['pectoral','neck','filament'])
lamp('Wing | on bridge',(.231,2.966,-.035),(.078,3.29,-.039),.192,.105,.082,(1.,.933,.771),['portrait','beard'],False)
lamp('Rise | brow wet edge',(.289,3.411,.253),(.061,3.28,.055),.048,.22,.163,(.751,.903,1.),['portrait','brow'])
lamp('Thread | cheek turnover',(-.338,2.88,-.066),(-.068,3.293,-.01),.313,.216,.042,(1.,.88,.78),['portrait','beard'],False)
lamp('Rim brush | collar top',(.328,3.843,.105),(.209,3.564,.032),.047,.158,.42,(.774,.929,1.),['filament','pectoral'])
lamp('Crown | behind brow',(.176,3.636,.232),(.144,3.368,.061),.14,.071,.51,(.664,.86,1.),['portrait','beard','brow'])
lamp('Sclera | wet catch',(.187,2.646,-.031),(.064,3.306,0.),.029,.055,.641,(1.,1.,.926),['iris','tear','pupil','white'])
lamp('Fill | glabella',(-.067,2.971,.207),(.016,3.331,.038),.079,.18,.19,(.649,.84,1.),['portrait','brow'])
lamp('Sunlight | low gold',(.382,3.175,-.043),(.04,3.33,-.043),.093,.114,.15,(1.,.88,.71),['portrait','beard'])
lamp('Edge | rear slit',(-.338,3.947,.213),(-.182,3.705,.057),.041,.25,.077,(.586,.802,.946),['pectoral','neck'])
lamp('Catch | nose shine',(.162,3.086,.079),(.020,3.237,-.043),.035,.069,.012,(1.,.979,.74),['portrait'])
sc.frame_set(3143)
if a.probe:
    lampconfig(sc,14,10,17,True)
    meter(sc,{'take':'Snarl'},[3132,3143,3157,3166,3175,3187],Path('/tmp/Facetest'),True)
    print('INTEGRATED',flush=True);sys.exit(0)
if a.powers:
    correction=json.loads(Path(a.powers).read_text());rec['correction']=correction
    for light in bpy.data.lights:
        if light.name in correction:
            light.energy*=correction[light.name]
            if 'Rim brush' in light.name or 'Shoulder cyan' in light.name:light.energy*=1.16
            if 'Skyline kick' in light.name:light.energy*=.95
            if 'brow rake' in light.name:light.energy*=.98
            if 'Dentine' in light.name:light.energy*=1.25
    sc.frame_set(3143)
sc['Closeup']='Anatomy, binding, ocular specular, broken-window return and torso breath study. All changes hold independently in the editable scene.'
sc.render.resolution_percentage=100
sc.render.filepath='//SnarlFrames/'
D=Path('critique/Alternates');D.mkdir(parents=True,exist_ok=True)
dest=D/'Performance.blend'
if a.save:
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest.resolve()),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(dest.resolve()),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    rec['sha256']=hashlib.sha256(dest.read_bytes()).hexdigest()
rec['audit']=audit(sc)
print('FACE_KEYS',len(rec['keys']),list(groups),len(rec['lights']),flush=True)
gpu=lampconfig(sc,a.spp,12,a.pct)
rec['gpu']=gpu;rec['samples']=a.spp;rec['frames']=[]
tic=time.time()
db=Path('/tmp/Portrait66') if a.all else Path('/tmp/Probe66')
db.mkdir(exist_ok=True)
for f in (list(range(3132,3188)) if a.all else a.frames):
    if a.stop and time.time()>a.stop: raise RuntimeError('Time guard')
    sc.frame_set(f);path=db/('%04d.png'%f)
    sc.render.filepath=str(path.resolve())
    assert 'FINISHED' in bpy.ops.render.render(write_still=True)
    assert path.stat().st_size>5000
    rec['frames'].append({'frame':f,'elapsed':round(time.time()-tic,2),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    print('FACE',f,round(time.time()-tic,2),flush=True)
if a.save:(D/'Performance.json').write_text(json.dumps(rec,indent=1))
print('FACE_DONE',len(rec['frames']),gpu,flush=True)
