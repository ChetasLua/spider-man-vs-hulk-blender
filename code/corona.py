"""CORONA / shots 56–58.  Native contact performance, practicals and discharge.
The stage's loaded pose library is the only input. No external asset, shot card,
projection, handler or compositor pass. Distances in metres except in GX tools.
"""
import math
import re
import bpy
import numpy as np
from mathutils import Vector
from anatomy_spider import label, points, mem
from movement import Tracks, Rig, R, rail
from cues import alter
from keyring import scale, card
import surge

VERSION = 'Capacitor 1.3'
MARK = '_capacitor'
SEA = (.085,.87,1.)
SUN = (1.,.903,.687)


def sample(t,marks):
    return np.interp(t,*np.asarray(marks,dtype=float).T)


def pulse(data,channel,marks,lo=2747,hi=2805,multiply=True):
    a=np.arange(lo,hi+1)
    return alter(data,channel,{int(k):float(v) for k,v in zip(a,sample(a,marks))},multiply)


def span(o,keys,axis):
    # Preserve existing curves on all the other channels.
    for f,value in keys:
        setattr(o,axis,value)
        o.keyframe_insert(data_path=axis,frame=int(f),group='Capacitor • physical marks')
    ad=o.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            if fc.data_path==axis:
                for k in fc.keyframe_points:
                    k.interpolation='CONSTANT' if k.co.x==2778 else 'LINEAR'


def tint(m,bs,name,amount):
    tree=m.node_tree
    slot=bs.inputs.get(name)
    if slot is None:return
    nd=tree.nodes.new('ShaderNodeMixRGB')
    nd.blend_type='MULTIPLY'
    nd.label='Capacitor   /   '+name
    nd.location=bs.location+Vector((-274.,233. if name=='Base Color' else -299.))
    nd.inputs[0].default_value=1.
    nd.inputs[2].default_value=tuple(amount)+(1.,)
    if slot.is_linked:
        tree.links.new(slot.links[0].from_socket,nd.inputs[1])
    else:
        nd.inputs[1].default_value=slot.default_value
    tree.links.new(nd.outputs[0],slot)


def face(s,obs,stats):
    # Sculpt the contracting corrugator in the actor's portrait coordinates.
    # Apply one continuous field to the brow hairs, forehead and cheek. Avoid
    # the globe and lash margin. A sharp squeeze precedes the short-circuit.
    for tag,o in obs.items():
        if not tag.startswith(('• sculpt | face','• brow |','• shadow | stubble','• pectoral |',
                               '• nape |','• silk | frayed shoulder')):
            continue
        me=o.data
        if o.type!='MESH' or me.library:continue
        if not me.shape_keys:o.shape_key_add(name='Basis',from_mix=False)
        if not me.shape_keys.use_relative or me.shape_keys.library:continue
        p=points(me.shape_keys.reference_key.data)
        x=466.+250.*p[:,0]
        h=155.-250.*p[:,2]
        d=195.-250.*p[:,1]
        def g(a,b):return np.exp(-np.square(a/b))
        def oval(u,v,w,t,slope=0.):return g(x-u,w)*g(h-v-(x-u)*slope,t)
        if tag.startswith(('• pectoral','• nape','• silk')):
            # Slanted trapezius, fuller junction to neck, lower far deltoid.
            high=g(h-179.,253.)
            peak=g(x-283.,124.)*high
            down=g(x+74.,175.)*high
            foot=g(x-1023.,198.)*high
            delta=np.stack((16.*down,-7.*peak,31.*peak-12.*down-19.*foot),axis=-1)*.004
            if tag.startswith('• nape'):
                delta[:,0]+=.183*g(x-207.,123.)*g(h-186.,171.)
                delta[:,1]+=.096*g(x-207.,127.)*g(h-186.,171.)
            cue=[(2747,.79),(2757,1.),(2764,.95),(2778,.54),(2779,.33),(2794,.6),(2805,.26)]
            title='Clavicle lift'
        else:
            front=np.clip((d-24.)/102.,0.,1.)
            brow=oval(437,103,58,34,.265)+.86*oval(549,121,43,28,-.22)
            radix=oval(495,140,34,44,.12)
            ridge=oval(394,95,82,28,.235)+.86*oval(585,106,71,30,-.118)
            ala=oval(450,214,26,24,.23)+oval(542,228,24,27,-.21)
            cheek=oval(327,236,79,64,-.38)+oval(602,253,57,66,.42)
            crease=x-np.interp(h,[157,190,225,256,306,373],[470,417,387,355,317,296])
            fold=g(crease,23.)*g(h-248.,98.)+oval(583,259,25,68,1.71)
            nose=oval(497,207,71,69)
            lip=oval(488,289,99,36)
            eye=oval(388,144,58,19,.105)+oval(581,161,53,20,.1)
            guard=front*(1.-np.clip(1.55*eye,0.,1.))
            dx=(-.087*(x-496.)*brow+.09*(x-490.)*ala-.02*(x-456.)*cheek-12.6*nose)
            dy=-(8.14*brow+4.28*radix+5.6*ala+5.45*cheek+13.95*fold+3.74*lip+3.79*nose)
            dz=-9.14*brow+5.68*ridge+4.7*cheek+2.81*ala
            delta=np.stack((dx,dy,dz),axis=-1)*(.004*guard[:,None])
            cue=[(2747,.48),(2754,.73),(2759,.94),(2763,1.),(2767,.72),(2778,.48),
                 (2779,.63),(2786,.79),(2794,.92),(2796,1.),(2799,.38),(2805,.45)]
            title='Corrugator • loaded bridge'
        if np.max(np.abs(delta))<1.e-5:continue
        old=o.active_shape_key_index
        k=o.shape_key_add(name='Capacitor  /  '+title,from_mix=False)
        k.data.foreach_set('co',mem(p+delta))
        for f,v in cue:
            k.value=v;k.keyframe_insert(data_path='value',frame=f)
        o.active_shape_key_index=old
        stats['anatomy'].append(o.name)
    o=obs.get('giant | centre of brow')
    if o and not o.parent and o.delta_location.length<.0001:
        span(o,[(2747,(.014,0.,-.005)),(2759,(.018,0.,-.009)),(2778,(.011,0.,-.005)),
                (2779,(.006,0.,-.009)),(2794,(.001,0.,-.021)),(2799,(.007,0.,-.016)),
                (2805,(.017,0.,-.019))],'delta_location')
        stats['anatomy'].append(o.name)


def mask(obs,stats):
    # Give the cowl more profile; retain the captured wrist, hand and shoulder.
    o=next((x for x in obs.values() if x.type=='ARMATURE' and 'Head' in x.pose.bones),None)
    if not o:return
    bank=Tracks(o,2747,2805,{2747,2779})
    arm=Rig(o,bank)
    if arm.bad:
        stats['hold']=arm.bad
        return
    for f in range(2779,2806):
        pose=arm.pose(f)
        gaze,neck=rail(f,[(2779,-1.,.1),(2786,-7.1,3.2),(2794,-13.8,9.7),
                          (2797,-14.7,8.1),(2800,-3.4,3.1),(2805,0.,0.)])
        pose.rotate('Head',R(gaze,0.,neck)@pose.rot('Head'))
        pose.write()
    stats['mask']=bank.commit()
    pb=o.pose.bones['Head']
    if not any(k=='pose.bones["Head"].scale' for k,i in bank.curves):
        for f,w in [(2778,1.),(2779,.964),(2786,.941),(2794,.905),(2799,.93),(2805,1.)]:
            pb.scale=(w,w,w)
            pb.keyframe_insert(data_path='scale',frame=f,group='Head')


def fingers(obs,stats):
    # On the insert the long knuckles close in opposition, not parallel.
    # Their nails, line work and the children carrying current follow them.
    for tag,o in obs.items():
        if tag.startswith(('hand.r | index •','keratin | index')):
            off=(-.012,0.,.003)
        elif tag.startswith(('hand.r | middle •','keratin | middle')):
            off=(.0025,0.,.004)
        else:continue
        if o.delta_location.length>.0001:continue
        span(o,[(f,tuple(w*x for x in off)) for f,w in [(2747,.61),(2754,.91),
          (2759,1.),(2763,.89),(2768,.39),(2775,0.),(2778,0.),(2779,0.)]],'delta_location')
        stats['pads'].append(o.name)
    # Both pressure-pad arc sets share the index transform. The second set
    # returns across the middle finger and must inherit its own correction.
    def contact(frame):
        w=float(sample(frame,[(2747,.61),(2754,.91),(2759,1.),(2763,.89),(2768,.39),(2775,0.)]))
        return (.0145*w,0.,.001*w)
    charge=obs.get('gx3 · discharge • dorsal pad')
    if charge and charge.data.shape_keys and len(charge.data.vertices)==1583:
        for block in charge.data.shape_keys.key_blocks:
            end=block.name.split()[-1]
            t=int(end) if end.isdigit() else 2747
            p=points(block.data)
            p[273:]+=np.asarray(contact(t),'f')
            block.data.foreach_set('co',mem(p))
        charge.data.update()
    glow=obs.get('gx3 · side spill • pressure rim')
    if glow:span(glow,[(f,contact(f)) for f in range(2747,2779)],'delta_location')
    # Arm and vein keys were built independently. Shift every corresponding
    # vertex by the same differentiable world-space field: keep both ends
    # registered to their sockets while the elbow recoils upwards.
    for tag,o in obs.items():
        if not tag.startswith(('hand.r | shoulder','brachial | vein')):continue
        if not o.data.shape_keys:continue
        keys=0
        for k in o.data.shape_keys.key_blocks:
            end=k.name.split()[-1]
            if not end.isdigit() or int(end)<2779:continue
            f=int(end)
            q=points(k.data)
            x,y,z=q.T
            elbow=np.clip((-x-.238)/.46,0.,1.)**1.48
            elbow*=np.clip((y-.85)/.42,0.,1.)*np.clip((2.22-y)/.44,0.,1.)
            dx,dz=rail(f,[(2779,.02,.0),(2786,.057,.009),(2794,.052,.041),
                          (2798,.055,.066),(2802,.064,.113),(2805,.044,.164)])
            q[:,0]+=dx*elbow
            q[:,2]+=dz*elbow
            k.data.foreach_set('co',mem(q))
            keys+=1
        o.data.update()
        stats['elbow_keys']+=keys


def components(me):
    # Spark and radial meshes are separate connected filaments. Establish
    # actual islands once in rest topology rather than assuming a stride.
    root=list(range(len(me.vertices)))
    def find(i):
        while i!=root[i]:
            root[i]=root[root[i]]
            i=root[i]
        return i
    for edge in me.edges:
        a,b=edge.vertices
        root[find(b)]=find(a)
    parts={}
    for v in range(len(root)):
        parts.setdefault(find(v),[]).append(v)
    return sorted([np.array(v,'i') for v in parts.values() if len(v)>2],key=lambda a:int(a[0]))


def plasma(obs,stats):
    # Narrow, faster-cooling copper filings. Keep hot cores on the original
    # ballistic trajectories, avoiding long uniform orange comets at release.
    for tag,o in obs.items():
        sparks=tag=='spall | tungsten sparks'
        if not sparks and tag!='ionisation | radial breakdown':continue
        me=o.data
        if me.library or not me.shape_keys:continue
        if hasattr(o.cycles,'use_motion_blur'):o.cycles.use_motion_blur=False
        groups=components(me)
        stats['bundles'][tag]=[len(groups),[len(g) for g in groups[:4]]]
        rng=np.random.default_rng(7812)
        weights=rng.uniform(.15,1.,len(groups))
        if not sparks:
            # The travelling discharge has more energy in a few leaders.
            # Secondary tendrils darken and diverge before the main flash.
            weights=np.where(weights<.34,.064,np.where(weights<.46,.71,1.65))
        keys=0
        for key in me.shape_keys.key_blocks:
            last=re.search(r'(27[0-9]{2}|280[0-5])$',key.name)
            f=int(last.group(0)) if last else 2747
            if f<2779 and last:continue
            p=points(key.data)
            for j,ids in enumerate(groups):
                q=p[ids]
                if sparks:
                    mid=q.mean(axis=0)
                    if np.linalg.norm(mid)<1.e-6:continue
                    size=(.29+.649*weights[j]**.89) if f>=2796 else (.75+.46*weights[j])
                    if f>=2796 and weights[j]<.33:size=.022
                    if f>=2798:
                        centre=np.array((-.147,.962,.012),dtype='f')
                        mid2=centre+(mid-centre)*np.array((.654,.82,.81))
                        mid2[2]+=(.031*math.sin(.75*j)+.037)*weights[j]
                        transit=min(1.,(f-2797)/5.)
                        p[ids]=mid+transit*(mid2-mid)+(q-mid)*size
                    else:p[ids]=mid+(q-mid)*size
                elif len(ids)%4==0 and len(ids)>=20:
                    pts=q.reshape(-1,4,3)
                    line=pts.mean(axis=1)
                    radial=pts-line[:,None,:]
                    if np.percentile(np.linalg.norm(radial,axis=2),80)>.019:continue
                    u=np.linspace(0.,1.,len(line))
                    taper=(1.1-.55*u+.16*np.sin(21.*u+j))*weights[j]
                    for _ in range(1):
                        line[1:-1]+=.27*(line[:-2]+line[2:]-2.*line[1:-1])
                    p[ids]=(line[:,None,:]+radial*taper[:,None,None]).reshape(-1,3)
            key.data.foreach_set('co',mem(p))
            keys+=1
        stats['arc_keys']+=keys
        me.update()
        if not sparks:
            mat=o.active_material.copy()
            mat.name='Capacitor  /  Corona • leaders'
            o.material_slots[0].material=mat
        else:mat=o.active_material
        if mat and mat.use_nodes:
            for n in mat.node_tree.nodes:
                if n.type not in ('EMISSION','BSDF_PRINCIPLED'):continue
                c=n.inputs['Color' if n.type=='EMISSION' else 'Emission Color']
                power=n.inputs['Strength' if n.type=='EMISSION' else 'Emission Strength']
                if not c.is_linked:c.default_value=(1.,.501,.172,1.) if sparks else (.057,.967,.844,1.)
                if not power.is_linked:
                    for f,w in ([(2779,22.),(2794,37.),(2796,19.),(2799,12.),(2805,14.1)]
                                if sparks else [(2794,10.),(2797,28.),(2800,12.),(2805,9.17)]):
                        power.default_value=w
                        power.keyframe_insert(data_path='default_value',frame=f)


def gas(anchor,name,offset,axes,rgb,frames,drive,stats):
    """Bounded ion cloud. Real volume integration across a smooth ellipsoid;
    geometry contains no surface shader. No image, texture or view input."""
    mat=bpy.data.materials.new('Capacitor / '+name)
    mat.use_nodes=True
    t=mat.node_tree
    t.nodes.clear()
    b=surge.Nodes(t)
    out=b.node('OutputMaterial','Gas only')
    vol=b.node('VolumePrincipled','Ionised air')
    coord=b.node('TexCoord','Local bounds').outputs['Generated']
    r=b.node('VectorMath','Ellipsoidal falloff')
    r.operation='DISTANCE'
    b.put(r,0,coord);b.put(r,1,(.5,.5,.5))
    w=b.smooth(r.outputs['Value'],.023,.497,1.,0.,'Smooth boundary')
    power=b.node('Math','Ion decay')
    power.operation='MULTIPLY'
    b.put(power,0,w)
    surge.animate(power,1,frames,drive)
    surge.linear(t)
    b.put(vol,'Density',b.mul(.028,w))
    b.put(vol,'Color',(.18,.43,.56,1.))
    b.put(vol,'Emission Color',tuple(rgb)+(1.,))
    b.put(vol,'Emission Strength',power.outputs[0])
    b.put(out,'Volume',vol.outputs['Volume'])
    b.finish(out)
    shell=surge.Mesh()
    shell.plate(offset,2.*np.asarray(axes),np.eye(3),0)
    o=shell.build(name,anchor,[mat])
    o.visible_shadow=False
    stats['gas'].append(o.name)
    return o


def leak(obs,stats):
    # Each moving pad has an independent pose library. Its front crest and
    # both sides of a closing crack are read in hand space, not screen space.
    fingers=[obs.get('hand.r | '+d+' • pads') for d in ('index','middle','ring','little')]
    if not all(o and o.data.shape_keys and len(o.data.vertices)==125*47 for o in fingers):
        stats['leak_hold']='alternate hand'
        return
    rings=[]
    for o in fingers:
        table={}
        for k in o.data.shape_keys.key_blocks:
            if k.name.startswith('Pose • ') and k.name.split()[-1].isdigit():
                f=int(k.name.split()[-1])
                if 2779<=f<=2805:
                    table[f]=points(k.data).reshape(125,47,3)*1000.
        if not table:
            stats['leak_hold']='unkeyed'
            return
        rings.append(table)
    frames=np.arange(2779,2806)
    anchor=fingers[0]
    v=surge.v
    states=[]
    tips=[[],[],[]]
    cloud=[]
    for f0 in frames:
        f=int(f0)
        q=surge.Mesh()
        arr=[table.get(f) if f in table else table[min(table,key=lambda x:abs(x-f))] for table in rings]
        def lip(digit,section,normal):
            row=arr[digit][section]
            k=np.argmax(row@v(*normal))
            return row[k]
        def ridge(digit,t,bias):
            row=arr[digit][t]
            center=row.mean(axis=0)
            r=lip(digit,t,bias)
            return r+.063*(r-center)
        # Keep luminous gaps between the fingers. Ribbons are pegged at
        # their ends. The short leads flutter with a different phase per digit.
        for j in range(3):
            lane=(j*2+int(round(2.*math.sin(f*.81+j*3.166))))
            lower=68+lane
            upper=94+lane
            a=lip(j,lower,(-.03,-1.,-.39))
            b=lip(j+1,upper,(.208,-1.,.33))
            mids=[]
            for t in range(lower+5,upper,6):
                hi=ridge(j,t,(.084,-.801,-.531))
                lo=ridge(j+1,t,(-.083,-.793,.593))
                mid=.55*hi+.45*lo
                mid[1]=min(hi[1],lo[1])-4.6
                mids.append(mid)
            center=mids[2]+v(3.,-7.,.0)
            tips[j].append(center)
            knots=[a]+mids+[b]
            tube=surge.drawn(knots,1021*f+127*j,2.18,37)
            width=(.201+.34*np.sin(np.linspace(0.,np.pi,37))**.7)*(1.071-.11*j)
            width*=.863+.146*math.sin(.972*f+.786*j)
            if np.linalg.norm(a-b)>193.:width*=.0001
            q.tube(tube,width,0,5)
            twig=surge.drawn([tube[24],tube[25]+v(2.,-2.,3.),tube[25]+v(-5.,-2.,7.),
                              tube[23]+v(-11.,-.7,13.)],793*f+j,1.07,15)
            q.tube(twig,np.linspace(.522,.021,len(twig)),1,4)
        high=ridge(0,59,(-.26,-.65,.76))
        cloud.append(.62*high+.38*np.mean([a[-1] for a in tips],axis=0)+v(61.,-34.,-8.))
        # Upper streamer escapes off the first knuckle and fractures as
        # the wrist falls away. Filaments decay in width between bends.
        for j in range(3):
            knee=high+v(8.+j*13.,1.+j*7.,27.+j*6.)
            crown=high+v(16.+j*21.,6.+j*12.,43.+j*15.)
            end=high+v(51.+j*12.,4.+j*18.,12.+j*6.)
            path=surge.drawn([high,knee,crown,end],70281+f*17+j,4.283,51)
            q.tube(path,np.linspace(.872-.106*j,.061,len(path)),1,4)
        states.append(q)
    glow=sample(frames,[(2779,.045),(2784,.27),(2787,.32),(2790,.57),(2794,1.),
                        (2795,.83),(2797,2.17),(2799,.67),(2801,.87),(2805,1.09)])
    glow*=.945+.051*np.sin(frames*1.96)
    f=np.r_[2778,frames]
    s=np.r_[0.,glow]
    mats=[surge.phosphor('Capacitor • pressure seam',(.209,1.,.896),f,s*9.8),
          surge.phosphor('Capacitor • venting',(.029,.941,.847),f,s*5.2)]
    arc=states[0].build('Capacitor • arc return',anchor,mats)
    arc.visible_shadow=False
    if hasattr(arc.cycles,'use_motion_blur'):arc.cycles.use_motion_blur=False
    arc.shape_key_add(name='Charge',from_mix=False)
    for i,state in enumerate(states[1:],1):
        k=arc.shape_key_add(name='Release • '+str(i+2779),from_mix=False)
        k.data.foreach_set('co',mem(state.coords()))
        for at,val in [(2778+i,0.),(2779+i,1.),(2780+i,0.)]:
            k.value=val;k.keyframe_insert(data_path='value',frame=at)
    surge.linear(arc.data.shape_keys)
    span(arc,[(2747,True),(2778,True),(2779,False)],'hide_render')
    stats['arc_keys']+=len(states)-1
    for j,positions in enumerate(tips):
        lamp=surge.lamp(anchor,'Capacitor • pad '+str(j+1),s*(.251-.021*j),
                       (.254,.949,.836),positions[0],.018,f)
        span(lamp,[(n,tuple(p*.001)) for n,p in zip(frames,positions)],'location')
        stats['lamps']+=1
    root=surge.parented('Capacitor • decompression',None,anchor)
    root.empty_display_size=.039
    span(root,[(n,tuple(p*.001)) for n,p in zip(frames,cloud)],'location')
    vapour=sample(f,[(2778,0.),(2779,.019),(2785,.048),(2791,.109),(2794,.117),
                   (2796,1.28),(2797,16.8),(2798,7.19),(2799,.96),(2802,2.71),(2805,6.96)])
    gas(root,'Fist • charged air',(12.,-8.,-17.),(194.,135.,162.),(.129,.923,.848),f,vapour,stats)
    # Sustained afterglow. By the last frame the world is lit mainly by
    # the vapour in front of the palm rather than orange tungsten sparks.
    flood=sample(f,[(2778,0.),(2779,.006),(2786,.032),(2794,.032),(2796,.33),
                    (2797,6.13),(2799,.51),(2802,.834),(2805,3.39)])
    surge.lamp(root,'Capacitor • diffuse hand return',flood,(.18,.925,.987),(65.,-75.,-95.),.139,f)
    stats['lamps']+=1
    stats['leak_mm']={int(t):[round(float(k),1) for k in cloud[int(t)-2779]] for t in (2794,2797,2805)}


def dress(obs,take,stats):
    seen=set()
    for o in obs.values():
        for slot in o.material_slots:
            m=slot.material
            if not m or m.library or not m.use_nodes or m.as_pointer() in seen:continue
            seen.add(m.as_pointer())
            name=label(m.name)
            for bs in list(m.node_tree.nodes):
                if bs.type!='BSDF_PRINCIPLED':continue
                if take=='Crush':
                    if name.startswith('h2 / palm'):
                        # Blue shadow side in the insert; retain the greener
                        # original whenever the wrist turns into the sun.
                        tint(m,bs,'Base Color',(.49,.645,.93))
                        if not bs.inputs['Specular IOR Level'].is_linked:
                            bs.inputs['Specular IOR Level'].default_value*=.743
                    elif name.startswith('h2 / face'):
                        tint(m,bs,'Base Color',(.796,.869,1.093))
                    elif name.startswith('h2 / nail'):
                        tint(m,bs,'Base Color',(.116,.149,.248))
                        b=surge.Nodes(m.node_tree)
                        b.put(bs,'Specular IOR Level',.095)
                        b.put(bs,'Coat Weight',.0)
                        b.put(bs,'Roughness',.619)
                    elif name.startswith('h2 / skin'):
                        tint(m,bs,'Base Color',(.813,.839,1.065))
                    elif name.startswith('r2 · s / optical grille'):
                        tint(m,bs,'Base Color',(.876,1.16,1.023))
                        tint(m,bs,'Emission Color',(.911,.982,.889))
                    elif name.startswith(('r2 · s / structural knit','r2 · s / cowl')):
                        tint(m,bs,'Base Color',(1.36,1.03,1.055))
                    elif name.startswith('crush | glove • carmine'):
                        tint(m,bs,'Base Color',(.112,.23,.326))
                    elif name.startswith('gx 12 /'):
                        tint(m,bs,'Emission Color',(.65,.54,.51))
                    else:continue
                else:
                    if name.startswith('cowl • lens') or 'microgrid' in name:
                        tint(m,bs,'Base Color',(.49,.755,.801))
                        tint(m,bs,'Emission Color',(.57,.853,.912))
                    elif name.startswith('cowl • ') and any(w in name for w in ('yarn','red','crimson','knit','lycra','cloth')):
                        tint(m,bs,'Base Color',(1.087,.866,.811))
                    elif name.startswith('r2 · s / structural knit'):
                        tint(m,bs,'Base Color',(1.27,.947,.894))
                    else:continue
                stats['dressed'].append(m.name)


def strain(s,obs,col,stats):
    s.frame_set(2737)
    bpy.context.view_layer.update()
    d=s.camera.data
    scale(d,'shift_x',1.,.0085)
    scale(d,'shift_y',1.,.012)
    pulse(d,'shift_y',[(2702,-.006),(2706,-.019),(2712,-.011),(2723,.0),(2746,.0)],2702,2746,False)
    pulse(d,'shift_x',[(2702,.001),(2707,-.004),(2719,.0),(2746,.0)],2702,2746,False)
    scale(d,'dof.aperture_fstop',.783)
    for tag,o in obs.items():
        if o.type!='LIGHT':continue
        for name,w in [('upper key',.707),('window return',.43),('ambient gap',.67),
                       ('pulse | glove',.54),('pulse | cowl',.652),('cyan return',.66),
                       ('warm deltoid',1.32),('live contact • spill',.68)]:
            if name in tag:
                scale(o.data,'energy',w);break
    for m in list(bpy.data.materials):
        if not m.use_nodes or m.library or not label(m.name).startswith(('a2 · b • plasma air','gx3 · corona • suspended')):continue
        for volume in list(m.node_tree.nodes):
            if volume.type!='PRINCIPLED_VOLUME' or 'Emission Strength' not in volume.inputs:continue
            b=surge.Nodes(m.node_tree)
            gain=b.node('Math','Discharge rise')
            gain.operation='MULTIPLY'
            b.put(gain,0,surge.old(volume,'Emission Strength'))
            surge.animate(gain,1,[2702,2707,2711,2724,2737,2744,2746],[.34,.44,.53,.71,.86,1.,1.])
            b.put(volume,'Emission Strength',gain.outputs[0])
    # Direct warm window edge and a second, colder low-angle reflection.
    card(s,col,56,'Eyepiece • window edge',(-.223,.012,-.825),(-.047,.001,-.943),
         .108,.013,(.396,.966,.93),57.,1.41)
    card(s,col,56,'Cold throat return',(-.159,-.246,-.779),(-.03,-.077,-.985),
         .112,.054,(.446,.698,.958),58.,.72)
    card(s,col,56,'Chin • diffuse lift',(-.067,-.263,-.875),(.015,-.122,-1.048),
         .146,.0136,(1.,.532,.339),62.,.83)
    stats['lamps']+=3
    flare(s,obs,col,stats)


def crush_light(s,obs,col,stats):
    # Reduce frontal washes without suppressing the true rim highlights.
    gains=[('storm • fissure',.37,.618),('crossfire',.76,1.07),('cloud break',.729,.81),
           ('capillary light',.72,1.57),('window edge',1.034,.798),('east return',.873,.697),
           ('ceiling well',.467,.723),('low fill',.337,.611),('negative side',.296,.588),
           ('moving spill 0',.69,1.22),('moving spill 1',.75,1.32),('plasma bounce',.77,1.29),
           ('indirect edge',.53,1.),('shoulder kicker',1.,.611),('arc welder',1.,1.23),
           ('white rupture',1.,.313),('blue sleeve bounce',1.,1.82),('gx • corona',.77,1.32)]
    for tag,o in obs.items():
        if o.type!='LIGHT' or o.data.library:continue
        for name,a,b in gains:
            if name not in tag:continue
            pulse(o.data,'energy',[(2747,a),(2761,a),(2769,.60*a+.40),(2778,.68*a+.32),
                                   (2779,b),(2805,b)])
            break
    def add(*args):
        stats['lamps']+=1
        return card(s,col,n,*args)
    n=57
    s.frame_set(2759);bpy.context.view_layer.update()
    d=s.camera.data
    scale(d,'dof.aperture_fstop',.542)
    scale(d,'shift_x',1.,-.0029)
    scale(d,'shift_y',1.,-.0035)
    pulse(d,'shift_x',[(2747,0.),(2763,0.),(2769,-.016),(2772,-.039),(2777,-.008)],2747,2778,False)
    pulse(d,'shift_y',[(2747,0.),(2763,0.),(2768,.006),(2772,-.004),(2777,.006)],2747,2778,False)
    # Narrow, hard silver streak through the left ear. Larger backlight
    # extends sideways across the neck; front of the face stays in shadow.
    add('Broken sun • ear',(-.478,.442,-2.12),(.081,.148,-1.814),.163,.353,SUN,56.,1.62)
    add('Blade over the collar',(-.855,.344,-2.16),(-.182,.122,-1.844),.233,.806,(1.,.952,.811),63.,2.28)
    add('East • shoulder turn',(.792,.352,-2.314),(.436,.082,-1.921),.112,.079,(.884,.967,1.),67.,1.91)
    add('Nasal plane',(-.137,.146,-1.553),(.139,.094,-1.644),.042,.027,(.806,.94,.995),59.,.81)
    add('Contact • blue knuckle',(-.211,-.036,-.366),(-.12,-.056,-.462),.035,.091,SEA,66.,2.61)
    add('Released display',(-.018,-.129,-.238),(-.019,-.079,-.43),.124,.18,(.549,.946,.976),65.,.54)
    n=58
    s.frame_set(2794);bpy.context.view_layer.update()
    d=s.camera.data
    scale(d,'dof.aperture_fstop',.592)
    pulse(d,'shift_x',[(2779,.006),(2785,.006),(2794,-.003),(2798,-.003),(2805,.006)],2779,2805,False)
    pulse(d,'shift_y',[(2779,.0),(2785,-.002),(2794,.002),(2798,-.002),(2805,.003)],2779,2805,False)
    pulse(d,'lens',[(2779,1.001),(2785,1.018),(2794,.989),(2798,.987),(2805,.958)],2779,2805)
    add('Hair kick through the window',(-.472,.56,-2.641),(.059,.31,-2.24),.123,.168,SUN,65.,1.92)
    add('Aurora • cheek',(-.402,.091,-1.52),(.071,.225,-2.053),.432,.346,(.447,.872,.992),72.,.75)
    add('Elbow • window',(-1.27,.403,-2.305),(-.529,-.046,-1.601),.273,.393,(.821,.858,.916),67.,1.52)
    add('Current under the arm',(-.175,-.517,-.673),(.037,-.193,-.998),.169,1.632,(.249,.747,.982),58.,1.82)
    add('Vane • return',(-.154,.034,-1.046),(.143,-.011,-.973),.091,.208,(.395,.99,.876),74.,1.87)
    add('Shoulder • high orange',(.374,.244,-1.523),(.394,-.284,-1.033),.325,.091,(1.,.624,.427),64.,1.27)
    # Aerosol from the vaporising wrist remains blue through the burnout.
    # Both volumes are in the same working volume as the practical and arm.
    root=bpy.data.objects.new('Capacitor / liberated vapour',None)
    col.objects.link(root)
    root.empty_display_size=.047
    t=np.arange(2747,2806)
    a=sample(t,[(2747,.37),(2755,.52),(2759,.477),(2765,.51),(2771,.315),
                (2778,.02),(2779,.0),(2805,.0)])
    b=sample(t,[(2747,.0),(2778,.0),(2779,.009),(2788,.021),(2794,.026),
                (2796,.096),(2797,.213),(2799,.103),(2801,.074),(2805,.094)])
    gas(root,'Discharge • cold breath',(-41.,239.,-134.),(389.,172.,167.),(.078,.514,.993),t,a,stats)
    gas(root,'Spent plasma • nimbus',(-129.,917.,-44.),(931.,574.,686.),(.099,.612,.845),t,b,stats)



def wardrobe(obs,take,stats):
    # The navy wrist wraps up to the red shoulder seam. Recut the woven suit
    # in the neutral underarm coordinates, never on the projected silhouette.
    from anatomy_spider import arm_field
    attr='Capacitor / forearm dye'
    field='Capacitor / scapula'
    mats={}
    n=0
    close=take=='Strain'
    for tag,o in obs.items():
        if not tag.startswith(('s / seamless athletic form','s / suit • raised radial web',
                               's / suit • fitted panel welt','s / crest •')):continue
        me=o.data
        if o.type!='MESH' or me.library or not len(me.vertices):continue
        keys=me.shape_keys
        p=points(keys.reference_key.data if keys else me.vertices)
        if np.max(abs(p))>2.22 or np.min(p[:,2])<-.08:continue
        q=p.copy()
        q[:,0]=abs(q[:,0])
        x,y,z=q.T
        def fade(v,a,b):
            w=np.clip((v-a)/(b-a),0.,1.)
            return w*w*(3.-2.*w)
        dist,axis,r=arm_field(q)
        area=fade(z,1.2,1.42)*fade(x,.105,.245)*fade(x,.413,.301)*fade(z,1.561,1.49)
        lateral=np.where(p[:,0]<0.,1. if close else .24,.67 if close else 1.)
        delta=np.zeros_like(p)
        delta[:,2]=(.022 if close else .033)*area*lateral
        delta[:,0]=.008*np.sign(p[:,0])*area
        delta[:,1]=-.006*area
        if np.max(np.abs(delta))>.0001 and (not keys or keys.use_relative):
            if not keys:o.shape_key_add(name='Basis',from_mix=False)
            orig=o.active_shape_key_index
            key=o.shape_key_add(name=field,from_mix=False)
            key.data.foreach_set('co',mem(p+delta))
            key.value=1.
            o.active_shape_key_index=orig
            n+=1
        if not tag.startswith('s / seamless athletic form'):continue
        if close:
            weight=fade(x,.148,.216)*fade(dist,.219,.146)*fade(z,1.307,1.412)
        else:
            weight=fade(-p[:,0],.35,.423)*fade(dist,.284,.339)*fade(dist,.569,.513)
        layer=me.attributes.get(attr) or me.attributes.new(name=attr,type='FLOAT',domain='POINT')
        layer.data.foreach_set('value',mem(weight))
        for slot in o.material_slots:
            m=slot.material
            if m and not m.library and m.use_nodes:mats[m.name]=m
    for m in mats.values():
        tree=m.node_tree
        panel=tree.nodes.get('Panel relief · red to navy')
        if not panel or not panel.inputs[0].is_linked:continue
        b=surge.Nodes(tree)
        a=b.node('Attribute','New sleeve seam')
        a.attribute_name=attr
        a.location=panel.location+Vector((-732.,275.))
        w=a.outputs['Fac']
        old=panel.inputs[0].links[0].from_socket
        u=b.scalar('MAXIMUM' if close else 'MINIMUM',old,w if close else b.sub(1.,w),
                   'Capacitor / sleeve allowance')
        u.node.location=panel.location+Vector((-261.,143.))
        if not close:u.node.inputs[1].links[0].from_node.location=panel.location+Vector((-492.,189.))
        b.put(panel,0,u)
    stats['wardrobe']=[n,len(mats)]

def release(s,obs,col,stats):
    # Aim a daylight-coloured return at the inner nickel socket during
    # the insert focus pull. The plasma follows the finger joint, not the lens.
    s.frame_set(2772)
    bpy.context.view_layer.update()
    def rig(n,source,aim,width,watts,c,ratio):
        o=card(s,col,57,n,source,aim,width,watts,c,62.,ratio)
        pulse(o.data,'energy',[(2747,0.),(2760,0.),(2765,.16),(2770,.78),
                              (2772,1.),(2775,.92),(2778,.67)],2747,2778)
        stats['lamps']+=1
    rig('Chamber • arc welding',(-.201,.083,-.275),(-.033,-.062,-.432),.064,.061,
        (.143,.969,1.),1.6)
    rig('Warmed distal nails',(.145,.124,-.258),(.021,.071,-.464),.138,.023,
        (1.,.713,.391),.86)
    for name,o in obs.items():
        if o.type=='LIGHT':
            if any(x in name for x in ('live contact • spill','plasma bounce','moving spill 0')):
                pulse(o.data,'energy',[(2747,1.),(2762,1.),(2768,1.96),(2772,2.31),(2777,1.72),
                                       (2778,1.24),(2779,1.),(2805,1.)])
        if name=='cables | 2779':
            # Allow the long leads to lift in the shock wave.
            span(o,[(2779,(.0,0.,.0)),(2794,(.054,0.,.024)),(2797,(.081,0.,.067)),
                    (2801,(.156,0.,.175)),(2805,(.384,0.,.462))],'delta_location')
    # Widen the knuckle sweep, but not the pads touching the cuff. All
    # parts in this small group are made in the same world-space pose keys.
    for name,o in obs.items():
        if not name.startswith(('hand.r | ','keratin | ','brachial | ','ionisation | ','gx3 · pressure • salt bridge')):continue
        if o.type!='MESH' or not o.data.shape_keys:continue
        for k in o.data.shape_keys.key_blocks:
            m=re.search(r'(27[0-9]{2}|280[0-5])$',k.name)
            if not m:continue
            f=int(m.group())
            if f<2779:continue
            q=points(k.data)
            x,y,z=q.T
            margin=np.clip((-x-.087)/.236,0.,1.)
            reach=np.clip((1.47-y)/.302,0.,1.)
            force=sample(f,[(2779,.17),(2784,.25),(2790,.74),(2794,1.),(2797,.81),
                            (2800,.47),(2805,.19)])
            q[:,0]+=.050*force*reach*margin
            q[:,2]-=.007*force*reach*margin
            k.data.foreach_set('co',mem(q))
        o.data.update()
    # The impulse leaves an electrical residue on the wall of the chamber.
    # Lift the original emitter rather than adding an unrelated arc pattern.
    for m in list(bpy.data.materials):
        if m.library or not m.use_nodes:continue
        name=label(m.name)
        if name not in ('corona | hot core','corona | filigree'):continue
        for n in m.node_tree.nodes:
            if n.type!='EMISSION' or n.inputs['Strength'].is_linked:continue
            gain=1. if name=='corona | hot core' else .79
            for f,x in [(2747,11.3),(2763,11.3),(2771,22.9),(2775,27.6),(2778,22.),
                        (2779,12.),(2784,19.),(2790,15.),(2794,16.7),(2797,26.),(2805,14.)]:
                n.inputs['Strength'].default_value=x*gain
                n.inputs['Strength'].keyframe_insert(data_path='default_value',frame=f)


def flare(s,obs,col,stats):
    # The final spark in 56 comes from the burst of the wrist module. Warm
    # tungsten light traverses the temples and flicks across the left lens.
    s.frame_set(2744)
    bpy.context.view_layer.update()
    a=card(s,col,56,'Arc • sodium flare',(-.306,.068,-.685),(-.016,.044,-.924),.14,
           .325,(1.,.441,.133),72.,1.31)
    pulse(a.data,'energy',[(2702,0.),(2740,0.),(2741,.048),(2742,.31),
                (2743,.77),(2744,1.),(2745,.71),(2746,.36)],2702,2746)
    stats['lamps']+=1
    # Short hot fragments keyed in absolute metres, with separate tails
    # and tips, leaving the failing discharge as it is pulled out of frame.
    base=bpy.data.objects.new('Capacitor • carbon spray',None)
    col.objects.link(base)
    base.empty_display_size=.047
    shell=surge.phosphor('Orange • cooling filament',(1.,.277,.037),None,8.4)
    core=surge.phosphor('Orange • incandescent wire',(1.,.594,.178),None,19.4)
    rng=np.random.default_rng(573741)
    for j in range(12):
        q=surge.Mesh()
        q.tube([(0.,0.,-34.),(0.,0.,-8.),(0.,0.,0.)],[.099,1.12,1.49],0,6)
        q.tube([(0.,0.,0.),(0.,0.,3.7)],[1.55,.41],1,6)
        o=q.build('Bead • '+str(j),base,[shell,core])
        o.visible_shadow=False
        birth=2739+int(rng.integers(0,4))
        source=Vector((-.213+rng.uniform(-.052,.033),.57+rng.uniform(-.063,.12),-.076))
        velocity=Vector((rng.uniform(.3,.9),rng.uniform(-.33,.44),rng.uniform(.91,1.81)))
        o.rotation_mode='QUATERNION'
        length=rng.uniform(.54,1.3)
        for i in range(-1,8):
            t=i*.04
            o.location=source+velocity*t+Vector((0.,0.,-1.81*t*t))
            o.rotation_quaternion=(velocity+Vector((0.,0.,-3.62*t))).to_track_quat('Z','Y')
            size=.0 if i<0 else .83*max(.0,1.-(i/7.)**3)
            o.scale=(size,size,length*size)
            for path in ('location','rotation_quaternion','scale'):
                o.keyframe_insert(data_path=path,frame=birth+i)
        surge.linear(o)
    stats['flecks']=12



def track(s,obs,stats):
    """Report physical positions in mm to check compression, elbow and emitter registration."""
    report={}
    for f in (2759,2772,2784,2794,2805):
        s.frame_set(f)
        bpy.context.view_layer.update()
        row=report[str(f)]={}
        def mm(v):return [round(float(x)*1000,1) for x in v]
        for tag in ('gx | control','gx | choreography • wrist axis','gx • plasma origin',
                'gx • upper jaw','giant | centre of brow','01 | performance • face',
                'cables | 2779','hand.r | index • pads','hand.r | shoulder • active forearm',
                'hand.r | middle • pads','hand.r | metacarpals • pressure pad','keratin | index',
                'keratin | middle','keratin | ring','ionisation | radial breakdown','spall | tungsten sparks'):
            o=obs.get(tag)
            if not o:continue
            if o.type=='EMPTY':
                W=o.matrix_world
                row[tag]=[mm(W.translation),mm(W.to_3x3()@Vector((.1,0.,0.))),o.rotation_mode,
                          o.parent.name if o.parent else '-']
            elif not o.hide_render:
                pts=np.array([tuple(o.matrix_world@Vector(p)) for p in o.bound_box])
                row[tag]=[mm(pts.min(axis=0)),mm(pts.max(axis=0))]
        arm=obs.get('hand.r | shoulder • active forearm')
        if arm and arm.data.shape_keys:
            k=next((k for k in arm.data.shape_keys.key_blocks if k.name.endswith(str(f))),None)
            if k:
                q=points(k.data)
                row['elbow']=mm(q[np.argmin(q[:,0])])
                row['under']=mm(q[np.argmin(q[:,2])])
        row['eye']=[mm(s.camera.matrix_world.translation),mm(s.camera.matrix_world.to_euler())]
    stats['contact_mm']=report


def bounce(s,obs,col,stats):
    # Grazing return along the metal inside the loaded hand. Keep the
    # top of the fingernails in shadow and separate the two contact bays.
    s.frame_set(2772);bpy.context.view_layer.update()
    def glint(title,source,aim,size,watt,color):
        light=card(s,col,57,title,source,aim,size,watt,color,66.,1.32)
        pulse(light.data,'energy',[(2747,0.),(2760,.04),(2766,.44),(2772,1.),
                                  (2776,.72),(2778,.56)],2747,2778)
        stats['lamps']+=1
    glint('Jaw • light through the crack',(.088,.035,-.567),(-.031,-.059,-.402),.083,.864,(.21,.997,.871))
    glint('Nickel strip • from below',(-.041,-.096,-.219),(-.013,-.096,-.434),.047,.112,(.176,.947,.992))
    # At the wider cut the tungsten core under the top finger is now visible.
    s.frame_set(2784);bpy.context.view_layer.update()
    light=card(s,col,58,'Release • gold glint',(-.045,.171,-.728),(-.061,.003,-1.21),.153,.416,
               (1.,.611,.311),71.,.491)
    pulse(light.data,'energy',[(2779,.51),(2784,1.),(2788,.62),(2793,.026),(2805,0.)],2779,2805)
    stats['lamps']+=1
    hub=obs.get('gx • plasma origin')
    if hub:
        f=np.arange(2747,2806)
        energy=sample(f,[(2747,.14),(2759,.53),(2766,3.19),(2772,17.7),(2775,9.7),
                         (2778,6.11),(2779,9.47),(2785,21.1),(2791,4.36),(2794,.041),(2805,.0)])
        gas(hub,'Core • cold arc',(12.,0.,4.),(163.,127.,123.),(.06,.992,.833),f,energy,stats)
        power=sample(f,[(2747,.0),(2763,.0),(2772,1.04),(2778,.61),(2784,3.41),(2792,.089),(2805,.0)])
        surge.lamp(hub,'Conductive core',power,(.221,.969,.839),(49.,3.,41.),.041,f)
        stats['lamps']+=1
    # Old lit forearm creases are thickest around the fully loaded elbow.
    # Fair only this existing low-resolution arm, and retain its pose bank.
    for name,o in obs.items():
        if name=='hand.r | shoulder • active forearm':
            m=o.modifiers.new('Shoulder to elbow • fair outer silhouette','SMOOTH')
            m.factor=.55
            m.iterations=6
    # Metal lattice and rose-red undercollar return light to the facing skin.
    for o in obs.values():
        if not label(o.name).startswith('s / suit • raised radial web'):continue
        for slot in o.material_slots:
            m=slot.material
            if not m or not m.use_nodes:continue
            for bs in list(m.node_tree.nodes):
                if bs.type!='BSDF_PRINCIPLED':continue
                b=surge.Nodes(m.node_tree)
                feed=surge.old(bs,'Base Color')
                b.put(bs,'Base Color',b.mix(.29,feed,(.041,.093,.103,1.),'Cool seam'))
                b.put(bs,'Roughness',.43)
                b.put(bs,'Specular IOR Level',.236)

def arcfx(obs,stats):
    # Secondary brush discharges around the actual leaders. The wires keep
    # their original root points and timing. A corona is not a uniform-width
    # tube; each trunk throws off strands long before the visible burst.
    o=obs.get('ionisation | radial breakdown')
    if not o or not o.data.shape_keys:return
    samples={}
    for key in o.data.shape_keys.key_blocks:
        last=re.search(r'(27[0-9]{2}|280[0-5])$',key.name)
        if not last:continue
        f=int(last.group(0))
        if f<2796 or len(key.data)!=7224:continue
        samples[f]=1000.*points(key.data).reshape(21,86,4,3).mean(axis=2)
    if not samples:return
    frames=sorted(samples)
    out=[]
    for f in frames:
        form=surge.Mesh()
        tubes=samples[f]
        for j,main in enumerate(tubes):
            if j%3==1:continue
            u=np.linspace(0.,1.,len(main))
            n=np.arange(len(u))
            rng=np.random.default_rng(57399+f*43+j)
            phase=.161*f+j*2.317
            da=np.stack((np.sin(n*.473+phase),np.cos(n*.414+1.5*phase),np.sin(n*.297+1.79*phase)),axis=-1)
            db=rng.normal(0.,1.,main.shape)
            seat=np.minimum(1.,np.linalg.norm(main[-1]-main[0])/220.)
            path=main+((da*4.61+db*3.36)*np.sin(u*np.pi)[:,None]**.61)*seat
            r=(1.36+.76*np.sin(n*.726+phase))*(1.-u*.634)*(.846+.17*np.cos(3.55*j))
            form.tube(path,seat*r,0,4)
            first=9+3*(j%9)
            twig=main[first:first+29].copy()
            run=np.linspace(0.,1.,len(twig))
            slope=np.array((math.sin(phase),.78*math.cos(phase),math.sin(phase*1.621)))
            twig+=run[:,None]*(66.*slope+5.*db[first:first+29])*seat
            form.tube(twig,np.geomspace(1.54,.026,len(twig))*seat,1,4)
        out.append(form)
    ts=np.arange(2795,2806)
    w=sample(ts,[(2795,.0),(2796,.21),(2797,1.84),(2798,.69),(2800,.358),(2803,.704),(2805,1.04)])
    mats=[surge.phosphor('Streamer • mist',(.027,.913,.81),ts,w*3.44),
          surge.phosphor('Streamer • split',(.033,.845,.921),ts,w*5.67)]
    overlay=out[0].build('Current • streamer cluster',o,mats)
    overlay.visible_shadow=False
    if hasattr(overlay.cycles,'use_motion_blur'):overlay.cycles.use_motion_blur=False
    overlay.shape_key_add(name='Charged',from_mix=False)
    for f,q in zip(frames[1:],out[1:]):
        k=overlay.shape_key_add(name='Ionisation • '+str(f),from_mix=False)
        k.data.foreach_set('co',mem(q.coords()))
        for moment,val in [(f-1,0.),(f,1.),(f+1,0.)]:
            k.value=val;k.keyframe_insert(data_path='value',frame=moment)
    surge.linear(overlay.data.shape_keys)
    span(overlay,[(2747,True),(frames[0]-1,True),(frames[0],False)],'hide_render')
    stats['leaders']=frames



def nail(obs,stats):
    # Vascular colour beneath the one nail compressed directly against hot
    # copper. The underside remains cooler, matching its fellow fingers.
    o=obs.get('keratin | index')
    if not o or not o.active_material:return
    m=o.active_material.copy()
    m.name='Capacitor / loaded keratin'
    for slot in o.material_slots:slot.material=m
    for bs in list(m.node_tree.nodes):
        if bs.type!='BSDF_PRINCIPLED':continue
        b=surge.Nodes(m.node_tree)
        base=surge.old(bs,'Base Color')
        mix=b.node('MixRGB','Vascular pressure • distal bed')
        b.put(mix,1,base)
        b.put(mix,2,(.198,.108,.047,1.))
        surge.animate(mix,0,[2747,2763,2769,2772,2777,2778,2779,2805],
                     [0.,0.,.51,.72,.56,.43,0.,0.])
        b.put(bs,'Base Color',mix.outputs[0])
    stats['dressed'].append(m.name)

def peel(obs,stats):
    # The near thumb and the two exposed nail beds become a return path
    # during the focus pull. Use the existing pose library on every frame.
    names=('index','middle','ring')
    fingers=[obs.get('hand.r | '+name+' • pads') for name in names]
    if not all(o and o.data.shape_keys and len(o.data.vertices)==5875 for o in fingers):return
    poses=[]
    for o in fingers:
        keybank={}
        for k in o.data.shape_keys.key_blocks:
            if not k.name.startswith('Pose • '):continue
            f=int(k.name.split()[-1])
            if 2761<=f<=2778:
                keybank[f]=1000.*points(k.data).reshape(125,47,3)
        if not keybank:return
        poses.append(keybank)
    shapes=[]
    leads=[]
    v=surge.v
    for f in range(2765,2779):
        q=surge.Mesh()
        for j,bank in enumerate(poses):
            ids=sorted(bank)
            prev=max([n for n in ids if n<=f] or [ids[0]])
            nxt=min([n for n in ids if n>=f] or [ids[-1]])
            w=(f-prev)/max(1,nxt-prev)
            rings=bank[prev]*(1.-w)+bank[nxt]*w
            def tip(t,d):
                row=rings[t]
                return row[np.argmax(row@v(*d))]
            direction=1 if j==0 else -1
            peak=tip(88,(.37*direction,-.85,.32))
            inner=tip(103,(.87*direction,-.48,.2))
            low=tip(116,(.51*direction,-.51,-.58))
            contact=tip(122,(.19*direction,-.48,-.89))
            knee=inner+v(7.9*direction,-4.6,4.2)
            lower=low+v(9.7*direction,-4.3,-11.1)
            path=surge.drawn([peak,knee,lower,contact],3417*f+j,2.73,36)
            u=np.linspace(0.,1.,36)
            width=(.213+.479*np.sin(u*np.pi)**.67)*(.92+.18*math.sin(f*.95+j*1.75))
            q.tube(path,width,0,5)
            branch=surge.drawn([path[8],path[16]+v(.0,-3.11,4.64),
                          path[20]+v(-3.6*direction,-7.,.0),path[24]],417*f+j*3,1.26,19)
            q.tube(branch,np.geomspace(.32,.061,19),1,4)
            if j==1:leads.append(lower)
        shapes.append(q)
    frames=np.arange(2764,2780)
    p=sample(frames,[(2764,.0),(2766,.09),(2769,.48),(2771,.96),(2773,.84),
                     (2775,1.12),(2778,.81),(2779,.0)])
    anchor=fingers[0]
    mats=[surge.phosphor('Loaded • lateral return',(.118,.938,.863),frames,10.21*p),
          surge.phosphor('Loaded • forearc',(.063,.87,.792),frames,6.14*p)]
    o=shapes[0].build('Return • lifted grip',anchor,mats)
    o.visible_shadow=False
    if hasattr(o.cycles,'use_motion_blur'):o.cycles.use_motion_blur=False
    o.shape_key_add(name='Rest',from_mix=False)
    for i,q in enumerate(shapes[1:],2766):
        k=o.shape_key_add(name='Escapement • '+str(i),from_mix=False)
        k.data.foreach_set('co',mem(q.coords()))
        for f,w in ((i-1,0.),(i,1.),(i+1,0.)):
            k.value=w;k.keyframe_insert(data_path='value',frame=f)
    surge.linear(o.data.shape_keys)
    span(o,[(2747,True),(2764,True),(2765,False),(2778,False),(2779,True)],'hide_render')
    lamp=surge.lamp(anchor,'Filaments • pressure',p*.048,(.089,.911,.856),leads[0],.019,frames)
    span(lamp,[(i,tuple(point*.001)) for i,point in enumerate(leads,2765)],'location')
    stats['lamps']+=1
    stats['arc_keys']+=len(shapes)-1


def apply(s,ctx):
    take=str(ctx['take'])
    stats=dict(take=take,version=VERSION,gas=[],lamps=0,dressed=[],bundles={},anatomy=[],
               pads=[],elbow_keys=0,arc_keys=0,errors=[])
    if take not in ('Strain','Crush') or s.get(MARK)==VERSION:return stats
    frame=s.frame_current
    sub=s.frame_subframe
    obs={label(o.name):o for o in s.objects if not o.library}
    col=bpy.data.collections.new('17   /   Capacitor • practicals')
    s.collection.children.link(col)
    try:
        wardrobe(obs,take,stats)
        dress(obs,take,stats)
        if take=='Strain':
            strain(s,obs,col,stats)
        else:
            s.frame_set(2759);bpy.context.view_layer.update()
            face(s,obs,stats)
            fingers(obs,stats)
            nail(obs,stats)
            peel(obs,stats)
            mask(obs,stats)
            plasma(obs,stats)
            release(s,obs,col,stats)
            leak(obs,stats)
            crush_light(s,obs,col,stats)
            bounce(s,obs,col,stats)
            arcfx(obs,stats)
            if ctx.get("survey_corona",False):track(s,obs,stats)
    finally:
        s.frame_set(frame,subframe=sub)
        bpy.context.view_layer.update()
    s[MARK]=VERSION
    print('[Capacitor]',stats,flush=True)
    return stats
