"""Native breakaway soffit: aggregate core, corner grit, steel tails, late dust and ballistic chips."""
from shot import *
from quarry import Scree
from ceiling import palette
import tendon
def fragment(c,root,mats):
    # Asymmetric split section. The bottom face is tessellated radially and textured in object space.
    rng=np.random.default_rng(411)
    rings_n=37;N=163
    theta=np.arange(N)*(2.*math.pi/N)
    ca,sa=np.cos(theta),np.sin(theta)
    width=np.where(ca<0,.683,.877)
    v=np.stack([width*np.sign(ca)*np.abs(ca)**.577,1.087*np.sign(sa)*np.abs(sa)**.649],axis=1)
    strike=.974+.046*np.sin(4.71*theta+.81)+.026*np.cos(13.01*theta)+.024*np.sin(23.09*theta+.251)+rng.uniform(-.021,.014,N)
    v*=strike[:,None]
    rows=[];labels=[]
    def rough(x,y):
        return .0221*np.sin(11.*x+1.36*np.sin(y*4.9))+.016*np.cos(8.46*y-4*x)+.009*np.sin(y*33.7+x*38.56)+.0061*np.cos(91.14*x+y*42.45)
    for t in np.linspace(.016,1.,rings_n):
        w=v*t
        w+=rng.uniform(-.0065,.0062,w.shape)*t
        x,y=w.T
        z=rough(x,y)+.029*t*t+rng.uniform(-.011,.009,N)
        rows.append(np.c_[x,y,z]);labels.append(0)
    for j,t in enumerate([.109,.366,.556,.806,.931,1.]):
        w=v*rng.uniform(.951,1.058,(N,1))
        x,y=w.T
        z=rough(x,y)*.612+.035+t*.334+rng.uniform(-.021,.023,N)
        rows.append(np.c_[x,y,z]);labels.append(1)
    for t in np.linspace(.976,.012,11):
        w=v*t;x,y=w.T
        z=.37+rough(x,y)*t*.702
        rows.append(np.c_[x,y,z]);labels.append(3)
    faces=[];channel=[]
    for j in range(len(rows)-1):
        for i in range(N):
            a=j*N+i;b=j*N+(i+1)%N
            faces.extend(((a,b,a+N),(b,b+N,a+N)))
            rgb=labels[j] if rng.uniform()<.947 else 4
            channel.extend([rgb,rgb])
    # The first ring runs anticlockwise viewed from above, opposite the underside winding.
    faces.extend([tuple(reversed(range(N))),tuple(range(N*(len(rows)-1),N*len(rows)))])
    channel.extend([0,3])
    o=mesh(c,'BLOCK | 01 • fractured concrete',np.asarray(rows),faces,None,False)
    for m in mats:o.data.materials.append(m)
    o.data.polygons.foreach_set('material_index',np.asarray(channel,np.int32))
    o.parent=root
    rind=Scree(mats,rng)
    for j in range(172):
        edge=v[rng.integers(0,len(v))]
        w=rng.uniform(.017,.103)
        p=np.array([*edge,rng.uniform(.019,.348)])
        rind.block(p,(w,w*.89,w*rng.uniform(.6,1.42)),rng.uniform(-47,41,3),
            int(rng.choice([0,0,1,2,3,4])),.166,3)
    exterior=rind.build('BLOCK | 02 • aggregate',c);exterior.parent=root
    steel=g.material('BLOCK | corroded rail',(.047,.031,.027),.47,.492,.89,.00028,561.)
    dark=g.material('BLOCK | severed cable',(.012,.014,.017),.207,.651,.76,.00019,677.)
    rods=g.Forge()
    for i in range(21):
        x,y=v[rng.integers(0,len(v))]
        q=V((x,y,rng.uniform(.021,.215)));d=unit((x,y,rng.uniform(-1.2,.591)))
        for j in range(9):
            u=j/8.;p=q+d*(u*.217-.059)-Z*(u*u*.119)+.013*X*math.sin(u*6+i)
            if j:rods.pin(prev*1000.,p*1000.,5.9 if i%4 else 7.11,dark if i%3 else steel,7)
            prev=p
    iron=rods.bake('BLOCK | 03 • tendrils',c,width=0.,recalc=False);iron.parent=root
    return [o,exterior]
def pieces(c,mats):
    rng=np.random.default_rng(731)
    for j in range(72):
        mass=Scree(mats,rng)
        a=rng.uniform(.014,.089) if j%7 else rng.uniform(.113,.177)
        mass.block((0.,0.,0.),(a,a*rng.uniform(.47,1.7),a*rng.uniform(.267,1.19)),rng.uniform(-54.,55.,3),int(rng.integers(0,5)),.192,2)
        spall=mass.build('Break | chip '+str(j+1).zfill(2),c)
        born=int(rng.choice([2834,2835,2837,2839,2841,2842,2842,2843,2844,2844,2845,2846,2847]))
        gate=CUE[born]
        p=gate.slab((rng.uniform(-.728,.728),rng.choice([-1.,1.])*rng.uniform(.841,1.071),rng.uniform(.0,.093)))
        if j%3==0:p=gate.slab((rng.uniform(-.795,-.567),rng.uniform(-1.03,.982),rng.uniform(.0,.137)))
        v=V((rng.uniform(-.076,.056),rng.uniform(-.073,.072),rng.uniform(-.031,.044)))-Z*.0139*max(0,born-2841)
        axis=unit(rng.uniform(-1.,1.,3))
        rot=rng.uniform(-.651,.677)
        hide_outside(spall,born,S[-1])
        for df in [0,1,3,5,7,9,11,13,15]:
            key(spall,born+df,p+v*df-Z*(.00856*df*df),Quaternion(axis,df*rot))
    # Tails still attached to the roof peel away from the mass after the first tear.
    cache=[]
    rubber=g.material('Loose | jacket',(.009,.011,.014),.068,.47,.461,.00034,644.)
    for f in S:
        q=CUE[f];stage=[]
        for j in range(14):
            x,y=math.sin(j*6.66)*.63,math.cos(j*4.51)*1.071
            start=CUE[2829].slab((x,y,.227));end=q.slab((x,y,.134))
            fall=soft((f-2841.-j%4)/3.51)
            free=start+V((.112*math.cos(j*18.),.114*math.sin(f+j*.66),-.614-.0219*j))
            tip=end.lerp(free,fall)
            mid=start.lerp(tip,.576)+V((.074*math.cos(j),.131*math.sin(j+.241*f),-.157-.027*j))
            spline1=spline([start,mid,tip],np.linspace(0,1,21))
            stage.append(tendon.line(spline1,.0034+.002*math.cos(j),6))
        cache.append(np.asarray(stage))
    faces=[]
    for j in range(14):faces.extend(tuple(21*6*j+k for k in face) for face in rings(21,6))
    ob=mesh(c,'Loose | torn wire tails',cache[0],faces,rubber)
    samples(ob,list(S),cache)
def cloud_material():
    ma=bpy.data.materials.new('Plume | particulate ash');ma.use_nodes=True
    t=ma.node_tree;nodes=t.nodes;nodes.clear();wire=t.links.new
    def n(k,x,y):o=nodes.new('ShaderNode'+k);o.location=(x,y);return o
    uv=n('TexCoord',-1487,211)
    contrast=n('TexNoise',-1276,93)
    contrast.inputs['Scale'].default_value=3.12;contrast.inputs['Detail'].default_value=3.71
    contrast.inputs['Roughness'].default_value=.643;wire(uv.outputs['Generated'],contrast.inputs[0])
    dist=n('VectorMath',-1194,415);dist.operation='DISTANCE';dist.inputs[1].default_value=(.5,)*3
    wire(uv.outputs['Generated'],dist.inputs[0])
    edge=n('MapRange',-869,353);edge.clamp=True;edge.interpolation_type='SMOOTHSTEP'
    edge.inputs[1].default_value=.045;edge.inputs[2].default_value=.489
    edge.inputs[3].default_value=1.;edge.inputs[4].default_value=.0
    wire(dist.outputs['Value'],edge.inputs[0])
    lump=n('MapRange',-837,-17);lump.clamp=True;lump.inputs[1].default_value=.254;lump.inputs[2].default_value=.763
    lump.inputs[3].default_value=.01;lump.inputs[4].default_value=5.59
    wire(contrast.outputs[0],lump.inputs[0])
    level=n('Math',-579,148);level.operation='MULTIPLY';wire(edge.outputs[0],level.inputs[0]);wire(lump.outputs[0],level.inputs[1])
    vol=n('VolumePrincipled',-304,306)
    vol.inputs['Color'].default_value=(.432,.487,.518,1.)
    vol.inputs['Anisotropy'].default_value=.153
    wire(level.outputs[0],vol.inputs['Density'])
    out=n('OutputMaterial',103,351);wire(vol.outputs[0],out.inputs['Volume'])
    return ma
def smoke(c):
    rng=np.random.default_rng(884)
    cloud=cloud_material()
    for j in range(11):
        # Each bank is an animated 3D density field. The emitter does not face the camera.
        x,y,z=np.indices((2,2,2)).reshape(3,8)
        v=np.stack([x,y,z],axis=1)*2.-1.
        faces=[(4,6,7,5),(0,1,3,2),(0,4,5,1),(2,3,7,6),(1,5,7,3),(0,2,6,4)]
        p=mesh(c,'Ash | bank '+str(j+1).zfill(2),v,faces,cloud,False)
        p.display_type='WIRE'
        born=int(rng.choice([2840,2841,2842,2843,2844,2845])) if j<9 else 2845
        hide_outside(p,born,S[-1])
        pos=CUE[born].slab((rng.uniform(-.41,.61),rng.choice([-1.,1.])*rng.uniform(.29,1.18),.094))
        direction=V((rng.uniform(-.071,.094),rng.uniform(-.032,.107),rng.uniform(-.141,-.062)))
        if j>=9:direction=V((.274,-.078,-.359))
        for f in [born,born+1,born+3,born+5,born+8]:
            t=f-born
            scale=(.064+(.241 if j>=9 else .17)*t)*rng.uniform(.89,1.16)
            key(p,f,pos+t*direction,r(y=t*4.76,z=j*31.3+t*3.56),(scale,.86*scale,scale*.781))
def breakout(sc):
    c=col(sc,'04   /   Breakaway • moving section')
    x=col(sc,'05   /   Spall • chips and draped conduit')
    z=col(sc,'06   /   Plaster dust')
    root=empty(c,'CTRL | Slab trajectory',None,.783)
    for f in S:
        q=CUE[f];key(root,f,q.origin,q.tilt)
    action_name(root,'Soffit | fracture, heave and descent')
    linear(root)
    for s in [-1,1]:
        o=empty(c,'Socket | '+('R' if s<0 else 'L'),root,.066)
        o.location=(-.318,-.593 if s<0 else .637,-.131)
    mats=palette(c)
    # The released section remains in shadow in the lens, even past the last overhead.
    for m in mats:
        t=m.node_tree
        base=t.nodes.get('Principled BSDF')
        tint=t.nodes.new('ShaderNodeMixRGB');tint.blend_type='MULTIPLY';tint.inputs[0].default_value=1.
        tint.inputs[2].default_value=(.201,.259,.231,1.)
        tint.location=(-207,393)
        t.links.new(base.inputs['Base Color'].links[0].from_socket,tint.inputs[1])
        t.links.new(tint.outputs[0],base.inputs['Base Color'])
        base.inputs['Specular IOR Level'].default_value=.062
    geo=fragment(c,root,mats)
    pieces(x,mats);smoke(z)
    print('SLAB',len(geo[0].data.vertices),'core vertices',len(x.objects),'falling pieces and banks',flush=True)
    return root,geo
def coat(sc,geo,handle):
    finish.calibrate(sc,geo,[(2841,SRC/'Rock2841.png',(194,69,659,254),[(2829,.63),(2840,.889),(2841,.938),(2843,.721),(2845,.284),(2848,.041)],1.)],handle,'Stone')

