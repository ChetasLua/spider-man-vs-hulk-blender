"""Shot 50 (and the first frames of 49): low sunlit city under haze, structured cloud, readable Hulk, broken ceiling."""
import bpy,random,math
from mathutils import Vector as V,Euler
from cc_kit import *
def apply(s,ctx):
    if ctx['take']!='Collision' or s.get('CC'):return {}
    now=s.frame_current;out={};col=group(s,'CC / Collision');rng=random.Random(50);u=rng.uniform
    names=lambda *k:[o for o in bpy.data.objects if any(x in ' '.join(o.name.split()) for x in k)]
    for o in names('Hudson / 0'):off(o,2390,2467)
    river=lambda y:-430-.27*y+260*math.sin(y/1500)
    B=[];air=(.50,.585,.59)
    for i in range(17000):
        y=1100*math.exp(rng.uniform(0,2.65));x=y*u(-.62,.62);w=u(18,46)*(1+y/5200);r=river(y)
        if r-.12*y-150<x<r+30:continue
        n=noise.noise(V((x*.0011,y*.0011,2)));hh=u(12,45)*(1+max(0,n)*1.8)*(2.2 if rng.random()<.03 else 1);g=rng.choice((.12,.3,.55,.9,1.25))
        if y>1900 and n<-.18:g*=.35;hh*=.4
        B.append((x,x+w,y,y+w*u(.7,1.5),-255,-255+hh,(g*1.16,g,g*.8)))
    fl=[([(-14000,700,-256),(14000,700,-256),(14000,17000,-256),(-14000,17000,-256)],(.05,.075,.075))]
    ys=[700*1.13**k for k in range(26)]
    for a,b in zip(ys,ys[1:]):fl.append(([(river(a)-.12*a-150,a,-255),(river(a)+10,a,-255),(river(b)+10,b,-255),(river(b)-.12*b-150,b,-255)],(.52,.62,.64)))
    town(col,'Low city 50',(2390,2467),B,(0,-6.5,1.2),air,4600,sun=(-.7,-.45,.55),seed=50,floor=fl)
    for c in bpy.data.cameras:c.clip_end=max(c.clip_end,30000)
    for key,k in {'Checks / Light through scuffed curls':.4,'Checks / Key • broken limestone':1.9,'Checks / Bronze on cheek':1.6,'Checks / Brow • single facing':1.2,'Checks / Enamel through lip':2.,'Checks / Right arm • blue return':2.2,'Checks / Loaded thigh return':.7,'Checks / Shutter on the floor':.5}.items():
        for o in names(key):
            if o.type=='LIGHT':gain(o,k,2390,2467)
    nt=s.world.node_tree;m=next((n for n in nt.nodes if n.label.startswith('Overcast')),None)
    if m:
        for f,x in((2342,.614),(2389,.614),(2390,.5),(2467,.5),(2468,.614)):m.inputs[0].default_value=x;m.inputs[0].keyframe_insert('default_value',frame=f)
        for fc in nt.animation_data.action.fcurves:
            if m.name in fc.data_path:
                for k in fc.keyframe_points:k.interpolation='CONSTANT'
    bg=next(n for n in nt.nodes if n.type=='BACKGROUND');src=bg.inputs[0].links[0].from_socket
    N=lambda k:nt.nodes.new('ShaderNode'+k)
    tc=N('TexCoord');sp=N('SeparateXYZ');mr=N('MapRange');mr.interpolation_type='SMOOTHSTEP';mr.inputs[1].default_value=-.08;mr.inputs[2].default_value=.42;lp=N('LightPath');q=N('Math');q.operation='MULTIPLY';q2=N('Math');q2.operation='MULTIPLY';mx=N('MixRGB');mx.blend_type='MULTIPLY';mx.inputs[2].default_value=(.60,.72,.74,1)
    nt.links.new(tc.outputs['Generated'],sp.inputs[0]);nt.links.new(sp.outputs[0],mr.inputs[0]);nt.links.new(mr.outputs[0],q.inputs[0]);nt.links.new(lp.outputs['Is Camera Ray'],q.inputs[1]);nt.links.new(q.outputs[0],q2.inputs[0]);nt.links.new(q2.outputs[0],mx.inputs[0]);nt.links.new(src,mx.inputs[1]);nt.links.new(mx.outputs[0],bg.inputs[0])
    for f,x in((2389,0),(2390,1),(2467,1),(2468,0)):q2.inputs[1].default_value=x;q2.inputs[1].keyframe_insert('default_value',frame=f)
    for fc in nt.animation_data.action.fcurves:
        if q2.name in fc.data_path:
            for k in fc.keyframe_points:k.interpolation='CONSTANT'
    s.frame_set(2392)
    for c in curves(s.camera.data,'lens'):
        for k in c.keyframe_points:
            if 2389.5<k.co.x<2402:
                t=max(0,min(1,(k.co.x-2392)/5));m_=1+.12*(1-t*t*(3-2*t));k.co.y*=m_;k.handle_left.y*=m_;k.handle_right.y*=m_
        c.update();out['lens']=len(c.keyframe_points)
    s.frame_set(2451);cam=s.camera;d=cam.data.dof;f0=d.aperture_fstop
    if not curves(cam.data,'dof.aperture_fstop'):d.aperture_fstop=f0*2.4
    else:
        from keyring import scale
        scale(cam.data,'dof.aperture_fstop',2.4)
    dark=[mat('Lintel',(.045,.048,.05),.92,3.,.5,.03),mat('Lintel break',(.12,.118,.11),.92,6.),mat('Lintel iron',(.014,.014,.015),.6,0)]
    L=Lens(s,2410);h=Heap('Broken lintel',dark)
    for i in range(20):
        x=-40+i*29;p=L.at(x,-15+u(-5,3)+.012*x,6.4+u(-.5,.6));h.slab(jag([V((-.34,-.2)),V((.36,-.22)),V((.34,.2)),V((-.35,.24))],2,.16,rng),Matrix.Translation(p)@Euler((1.57+u(-.2,.2),u(-.2,.2),u(-.2,.2))).to_matrix().to_4x4(),.5,rng,0,1,.5)
        for k in range(4 if i in(4,11,12,16) else 1):
            a=p+V((u(-.3,.3),u(-.2,.2),-.1));q=a
            for j in range(4):b=q+V((u(-.07,.07),u(-.05,.05),-u(.04,.17)*(1.2 if i in(4,11,12,16) else .7)));h.rod(q,b,.009,2);q=b
    h.done(col,(2390,2467))
    # 49: the burst opens so that the hall and the sparks read
    for ob,ks in(('Breach • burden of dust',.42),('Low • arcing glove',.7)):
        for o in names(ob):
            g=o.data.materials[0].node_tree
            for n in g.nodes:
                if n.bl_idname=='ShaderNodeVolumePrincipled':
                    for pin in('Density','Emission Strength'):
                        i=n.inputs[pin]
                        if i.is_linked:
                            q=g.nodes.new('ShaderNodeMath');q.operation='MULTIPLY';q.inputs[1].default_value=ks;g.links.new(i.links[0].from_socket,q.inputs[0]);g.links.new(q.outputs[0],i)
    s['CC']='collision';s.frame_set(now);return out
