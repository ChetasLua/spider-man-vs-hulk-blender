"""cc_snarl | shots 66 and 68, on top of stillness: framing, shoulder outline, spent web lines, torn rebar, silver temples."""
import bpy,math,numpy as np
from types import SimpleNamespace
from mathutils import Vector,noise
from mathutils.bvhtree import BVHTree
from keyring import curves,scale
from express import read,write
from lab import SHOTS
import anatomy_hulk as H,titan
from cc_pressure import Cam,material,plain,string,W,HH
#            head shift px, outline of the right shoulder in the reference, its web lines, left web lines
PLAN={'Snarl':(66,3143,10,[(1040,236),(1090,226),(1150,217),(1190,222),(1240,238),(1290,262),(1345,300),(1400,336),(1480,345),(1584,350),(1800,372)],
   [[(1194,214),(1192,240),(1126,312),(1052,410),(950,540)],[(1226,222),(1224,250),(1172,328),(1104,404),(1036,486),(940,600)],[(1290,258),(1286,286),(1246,338),(1118,456),(1028,550),(930,640)],[(1296,262),(1280,300),(1262,318),(1150,400),(1040,520),(940,640)],[(1225,222),(1190,262),(1120,330),(1050,398),(950,500)]],
   [[(142,148),(70,205),(-20,275)],[(346,142),(262,232),(150,335),(60,425),(-20,510)]]),
 'Resolve':(68,3315,0,[(1040,190),(1090,150),(1180,140),(1260,150),(1330,166),(1390,184),(1430,214),(1500,222),(1584,240),(1800,320)],
   [[(1384,160),(1372,174),(1290,188),(1230,220),(1130,318),(1040,432),(960,520)],[(1384,162),(1340,210),(1250,286),(1160,350),(1040,438),(950,520)],[(1512,196),(1490,210),(1420,214),(1320,248),(1200,330),(1056,422),(950,500)],[(1512,200),(1470,240),(1360,300),(1267,359),(1140,410),(1018,470),(950,510)]],
   [[(360,60),(250,130),(120,225),(-20,330)],[(200,70),(90,130),(-20,190)]])}
def pts(o,cam):
    n=len(o.data.vertices);v=np.zeros(n*3,'f');o.data.vertices.foreach_get('co',v);v=v.reshape(-1,3)
    if o.data.shape_keys:
        v=v*0
        ks=o.data.shape_keys.key_blocks;b=np.zeros(n*3,'f');ks[0].data.foreach_get('co',b);b=b.reshape(-1,3);v=b.copy()
        for k in ks[1:]:
            if k.mute or abs(k.value)<1e-5:continue
            q=np.zeros(n*3,'f');k.data.foreach_get('co',q);v+=k.value*(q.reshape(-1,3)-b)
    M=np.array(cam.m.inverted()@o.matrix_world);c=v@M[:3,:3].T+M[:3,3];d=-c[:,2]
    return v,(c[:,0]/d/cam.k+.5-cam.sx)*W,HH*.5-(c[:,1]/d/cam.k-cam.sy)*W,d
def apply(s,ctx):
    t=ctx['take']
    if t not in PLAN or s.get('cc_snarl'):return {}
    n,hero,push,edge,right,left=PLAN[t];ret={}
    s.frame_set(hero);bpy.context.view_layer.update();cd=s.camera.data
    s.camera.delta_location.x+=push*cd.sensor_width/cd.lens*3.25/W;s.frame_set(hero);bpy.context.view_layer.update();cam=Cam(s)
    col=bpy.data.collections.new('CC   /   '+t);s.collection.children.link(col)
    part={}
    for o in H._objects(s):
        fam,k=titan._identity(o) or (None,None)
        if fam=='bust':part.setdefault(k,[]).append(o)
    ret['parts']={k:len(v) for k,v in part.items()}
    pec=part['pectoral'][0]
    # 1  outline of the right shoulder: columns slide down or up to the measured silhouette
    v,px,py,d=pts(pec,cam);E=np.array(edge,float);bins=np.arange(1060,1700,20);top=[]
    for b in bins:
        q=py[(px>b-14)&(px<b+14)];top.append(q.min() if len(q) else np.nan)
    top=np.array(top);ok=np.isfinite(top);dy=np.interp(bins,E[:,0],E[:,1])-np.interp(bins,bins[ok],top[ok])
    dy=np.convolve(np.pad(dy,2,'edge'),np.ones(5)/5,'valid');ret['dy']=[round(float(x)) for x in dy[::4]]
    w=np.clip((px-985)/95,0,1);w=w*w*(3-2*w)
    sh=np.interp(px,bins,dy)*w
    inv=np.array((cam.m.inverted()@pec.matrix_world).to_3x3().inverted());mv=np.zeros((len(v),3));mv[:,1]=-sh*d*cam.k/W
    # soft muscle bundles running away from the neck
    ridge=np.array([noise.fractal(Vector((x*.0062+y*.004,y*.0021-x*.0012,4.)),.8,2.,3) for x,y in zip(px,py)])
    mv[:,2]+=.010*ridge*w
    if not pec.data.shape_keys:pec.shape_key_add(name='Basis',from_mix=False)
    k=pec.shape_key_add(name='CC  Shoulder outline',from_mix=False);base=np.zeros(len(v)*3,'f');pec.data.shape_keys.key_blocks[0].data.foreach_get('co',base)
    k.data.foreach_set('co',(base.reshape(-1,3)+mv@inv.T).astype('f').ravel());k.value=1.
    for name in ('pectoral','neck'):
        for o in part.get(name,[]):
            p=SimpleNamespace(o=o,n=len(o.data.vertices));c=read(p,H.COLOUR)
            if c is not None:g=c.mean(1,keepdims=True)/max(float(c.mean()),1e-5);write(p,H.COLOUR,.35*c*np.array((.6,.7,.5))+.65*np.clip(g,.35,1.9)*np.array((.032,.046,.028)))
            q=read(p,H.SHEEN)
            if q is not None:write(p,H.SHEEN,q*.45)
    done={}
    for name in ('pectoral','neck'):
        for o in part.get(name,[]):
            for sl in o.material_slots:
                m=sl.material
                if not m or not m.use_nodes:continue
                if m.name not in done:
                    c=m.copy();c.name='CC / dry shoulder '+name;done[m.name]=c;nt=c.node_tree
                    for b in [q for q in nt.nodes if q.type=='BSDF_PRINCIPLED']:
                        for key,val in (('Specular IOR Level',.16),('Coat Weight',0.),('Sheen Weight',0.)):
                            for l in list(b.inputs[key].links):nt.links.remove(l)
                            b.inputs[key].default_value=val
                        i=b.inputs['Base Color'];mx=nt.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.blend_type='MULTIPLY';mx.inputs[0].default_value=1.;mx.inputs[7].default_value=(.95,1.1,.72,1) if t=='Snarl' else (1.05,.74,.80,1)
                        mx.inputs[6].default_value=i.default_value
                        if i.is_linked:nt.links.new(i.links[0].from_socket,mx.inputs[6])
                        nt.links.new(mx.outputs[2],i)
                sl.material=done[m.name]
    for o in part.get('filament',[]):o.hide_render=o.hide_viewport=True
    for o in s.objects:
        if o.type=='LIGHT' and any(q in o.name for q in ('Frayed cotton','Crest | shoulder','Rim brush','Wet edge • collar','grazing collar')):scale(o.data,'energy',.62)
    s.frame_set(hero);bpy.context.view_layer.update()
    # 2  spent web lines drawn over the skin
    MW=material('CC / web line',plain((.30,.34,.33),.45,.5));dg=bpy.context.evaluated_depsgraph_get()
    bv=BVHTree.FromObject(pec,dg);Mi=pec.matrix_world.inverted();e=cam.m.translation;traps=pec.parent;rng=np.random.default_rng(n);made=[]
    def lay(way,rad,lift,taut=None):
        A=np.array(way,float);u=np.linspace(0,len(A)-1,44);X=np.interp(u,range(len(A)),A[:,0]);Y=np.interp(u,range(len(A)),A[:,1]);ln=[];last=None
        for _ in range(3):X[1:-1]=(X[:-2]+2*X[1:-1]+X[2:])/4;Y[1:-1]=(Y[:-2]+2*Y[1:-1]+Y[2:])/4
        for i,(x,y) in enumerate(zip(X,Y)):
            x+=rng.normal(0,.35);y+=rng.normal(0,.35)
            dr=cam.world(x,y,1.)-e;h=bv.ray_cast(Mi@e,(Mi.to_3x3()@dr).normalized())
            z=None if h[0] is None else -(cam.m.inverted()@(pec.matrix_world@h[0])).z
            z=z if z is not None else last
            if z is None:continue
            if last is not None:z=min(z,last+.004) if taut else z
            last=z;ln.append(cam.world(x,y,z-lift))
        if len(ln)<4:return
        for q in range(2):
            tw=[p+Vector((math.cos(i*.9+q*math.pi),0,math.sin(i*.9+q*math.pi)))*rad*.85 for i,p in enumerate(ln)]
            o=string(s,col,'CC / web line',tw,rad,MW);m=o.matrix_world.copy();o.parent=traps;o.matrix_parent_inverse=traps.matrix_world.inverted();made.append(o)
    r=cam.r(.62,3.4)
    for a in right:lay(a,r,.0045 if t=='Snarl' else .013)
    for a in left:lay(a,r*.85,.004,True)
    ret['lines']=len(made)
    # 3  torn reinforcement behind the right shoulder
    MI=material('CC / cut iron',plain((.006,.007,.008),.6,.3));MG=material('CC / cut iron, edge',plain((.03,.036,.04),.5,.4));bay=[]
    for i in range(30):
        x=rng.uniform(1090,1640);y=rng.uniform(-30,240);an=rng.choice([.35,-1.1,1.5])+rng.normal(0,.28);tw=rng.normal(0,.09);z=rng.uniform(4.0,4.17);ln=[]
        for j in range(int(rng.integers(6,13))):
            ln.append(cam.world(x,y,z));x+=22*math.cos(an);y+=22*math.sin(an);an+=tw+rng.normal(0,.07)
        bay.append(string(s,col,'CC / bay bar',ln,cam.r(rng.uniform(1.3,2.8),4.1),MI if i%4 else MG))
    # 4  silver temples and grey stubble at the jaw edge
    ash=part.get('crown',[]);seen=0
    for o in s.objects:
        if o.type=='MESH' and 'Groom' in o.name:
            _,hx,hy,_=pts(o,cam);p=SimpleNamespace(o=o,n=len(o.data.vertices));a=o.data.attributes.get(H.COLOUR)
            m0=o.material_slots[0].material.copy();m0.name='CC / silver temple '+o.name[-6:];nt=m0.node_tree;b=next((q for q in nt.nodes if q.type=='BSDF_PRINCIPLED'),None)
            if not b:continue
            side=np.clip((np.abs(hx-725+push)-255)/80,0,1);lock=np.zeros(len(hx));g=24
            f=np.repeat(rng.uniform(.25,1.,len(hx)//g+1),g)[:len(hx)]
            o.data.attributes.new('ccsilver','FLOAT','POINT').data.foreach_set('value',(side*f).astype('f'))
            mx=nt.nodes.new('ShaderNodeMix');mx.data_type='RGBA';at=nt.nodes.new('ShaderNodeAttribute');at.attribute_name='ccsilver'
            i=b.inputs['Base Color'];mx.inputs[6].default_value=i.default_value
            if i.is_linked:nt.links.new(i.links[0].from_socket,mx.inputs[6])
            mx.inputs[7].default_value=(.30,.345,.34,1);nt.links.new(at.outputs['Fac'],mx.inputs[0]);nt.links.new(mx.outputs[2],i);o.material_slots[0].material=m0;seen+=1
    ret['groom']=seen
    from cc_pressure import lamp
    sh=SHOTS[n-1];heads=[o for o in s.objects if o.type=='MESH' and 'Groom' in o.name]
    for nm,p,q,e in (('right',(1420,-160,3.75),(1075,70,3.42),.7),('left',(80,-160,3.75),(370,60,3.42),.6)):
        l=lamp(s,col,cam,'CC / temple rim '+nm,p,q,.16,e,(.78,.93,1.),sh['start'],sh['end']);c=bpy.data.collections.new(l.name)
        for o in heads:c.objects.link(o)
        l.light_linking.receiver_collection=c
    l=lamp(s,col,cam,'CC / shoulder from the opening',(1700,-260,3.75),(1330,330,3.5),.22,.22,(.62,.9,.95),sh['start'],sh['end']);c=bpy.data.collections.new(l.name)
    for o in part['pectoral']+made:c.objects.link(o)
    l.light_linking.receiver_collection=c
    s['cc_snarl']='1';s.frame_set(ctx['start']);bpy.context.view_layer.update();print('AUDIT',ret);return ret
