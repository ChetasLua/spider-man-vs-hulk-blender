"""Independent modeled aisle, anchored multi-strand restraint and practical sparks."""
from pathlib import Path
import sys,bpy,math,numpy as np
from mathutils import Vector,Matrix
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE.parent/'Glance/sources'))
import gallery as g
from atelier import Batch,cable,solid,glow,substance,obj,U,I,C,R,seed,pi,cos,sin
def ramp(t,a,b):
    z=max(0.,min(1.,(t-a)/(b-a)));return z*z*(3.-2.*z)
def line(n,dia,points,col,mat):
    cv=bpy.data.curves.new(n,'CURVE');cv.dimensions='3D';cv.bevel_depth=dia;cv.bevel_resolution=1
    cv.resolution_u=2;cv.materials.append(mat);cv.use_fill_caps=True
    s=cv.splines.new('POLY');s.points.add(points-1)
    o=obj(n,cv,col);return o,s
def silk(stage,actors):
    lattice=g.col('D   /   Anchor lines',stage)
    mat=solid('Web • milk glass fibre',(.542,.663,.696),.39,.264)
    p=mat.node_tree.nodes.get('Principled BSDF')
    p.inputs['Emission Color'].default_value=(.424,.544,.578,1.)
    p.inputs['Emission Strength'].default_value=.084
    def point(f,a,k):
        return np.array(actors[a]['frames'][max(0,min(f-623,216))]['world'][k])
    def string(label,start,stop,width,source,target,sag):
        o,sp=line(label,width,8,lattice,mat)
        for f,v in [(start-1,True),(start,False),(stop,False),(stop+1,True)]:
            o.hide_render=v;o.keyframe_insert('hide_render',frame=f)
            o.hide_viewport=v;o.keyframe_insert('hide_viewport',frame=f)
        phase=U(0,pi)
        for f in list(range(start,stop,2))+[stop]:
            a=source(f);b=target(f)
            for j,v in enumerate(sp.points):
                t=j/7;w=a+(b-a)*t
                w=w+sin(t*pi)*sag*np.array([.48*sin(.21*f+phase+2*t),.4*cos(.14*f+3*t),-.81-.25*sin(f*.43+phase)])
                v.co=(*w,1.);v.radius=.48+.52*sin(t*pi)
                v.keyframe_insert('co',frame=f)
        return o
    for j,(start,side) in enumerate([(627,'.L'),(634,'.R'),(645,'.R'),(652,'.L'),(660,'.R'),(669,'.L'),(679,'.R'),(686,'.L'),(697,'.R'),(704,'.L')]):
        dest=np.array([(-1 if side=='.R' else 1)*1.765,point(start,0,'pelvis')[1]+U(.22,2.09),U(2.591,3.174)])
        for b in range(3):
            tip=dest+np.array([.011*b,.075*b,.041*(b-1)])
            string('Cast %02d • filament'%j,start,min(710,start+12),.0063 if b==0 else .0031,
                lambda f:point(f,0,'wrist'+side),lambda f:point(f,0,'wrist'+side)+(tip-point(f,0,'wrist'+side))*ramp(f,start-.25,start+3),.026+b*.012)
    for s in [-1,1]:
        a='.L' if s>0 else '.R'
        for i in range(11):
            part=['ankle','ankle','knee','knee','shoulder','shoulder','elbow','elbow','wrist','wrist','wrist'][i]+a
            z=.286+U(0.,.748) if i<4 else U(1.734,3.022)
            tgt=np.array([s*1.842,U(-22.12,-19.721),z]);head=np.array([s*.073,-.029,.05])
            for j in range(2):
                bump=np.array([.064*j,.022*j,.079*j])
                string('Drag %s • %s'%(a,part),690+i,839,.0068 if j==0 else .0038,
                       lambda f:point(f,1,part)+head+bump,
                       lambda f:tgt+2.6*bump,.028+.051*j)
        for i in range(6):
            a='.L' if s>0 else '.R';op='.L' if s<0 else '.R'
            d1=np.array([0.,-.135,-.311+.081*i]);d2=np.array([0.,-.139,-.251+.094*i])
            string('Restraint • chest',743+i,839,U(.004,.0086),
                 lambda f:point(f,1,'shoulder'+a)+d1,
                 lambda f:point(f,1,'elbow'+op)+d2,.027+.013*i)
    # Radiating fracture fans remain attached to each switchboard.
    for s in [-1,1]:
        for j in range(35):
            z=C([.416,1.092,2.629]);y=C([-20.424,-21.343,-22.623])
            x=s*1.769
            cable('Spent • impact web',[(x,y,z),(x-.096*s,y+U(-.188,.18),z+.062),(x,y+U(-1.,1.),z+U(-.678,.738))],U(.001,.004),mat,lattice)
def sparks(stage):
    explosion=g.col('E   /   Broken relay',stage)
    amber=glow('Spark • arc',(1.,.212,.027),24.);hot=glow('Spark • core',(1.,.671,.219),46.3)
    for i in range(98):
        f0=U(649,657);life=U(4.2,14.6)
        v=Vector((U(.02,.235),U(-.148,.209),U(-.15,.17)))
        loc=Vector((-1.706+U(-.013,.02),-12.387+U(-.173,.187),1.823+U(-.11,.18)))
        b=Batch('Spark • arc',explosion)
        b.pole((0,0,0),v*U(.179,.51),.0018,.004,C([amber,hot,hot]),4)
        o=b.finish()
        for t in [0.,life*.28,life*.63,life]:
            o.location=loc+t*v+Vector((0,0,-.0098*t*t))
            o.keyframe_insert('location',frame=f0+t)
        for t,k in [(-.11,0.),(.11,1.),(life*.61,.86),(life,.0001)]:
            o.scale=(k,)*3;o.keyframe_insert('scale',frame=f0+t)
def build(sc,stage,timing):
    seed.seed(192708)
    g.rooms=g.col('A   /   Electrical passage',stage);g.panels=g.col('B   /   Switchgear',stage);g.L=g.col('C   /   Practical lamps',stage)
    g.k=g.Kit();g.shell();g.banks();g.light()
    silk(stage,timing['actors']);sparks(stage)
    g.lamp((-1.321,-12.498,1.871),(.371,-13.116,1.470),384,(1.,.237,.04),.451,.677,
            [(623,0.),(647,0.),(651,.7),(653,1.),(655,.74),(658,.52),(664,.094),(671,0.)],tag='Arcing contact')
    g.lamp((.39,-10.824,3.084),(-.042,-10.625,1.845),105,(.427,.776,1.),2.144,.651)
    g.lamp((-1.531,-18.532,2.712),(-.124,-17.943,1.322),55,(.509,.714,.894),1.477,.634)
    g.lamp((1.381,-22.388,3.066),(.034,-22.921,1.529),126,(.778,.939,1.),1.041,.579)
    g.lamp((-1.224,-21.843,2.864),(.041,-22.947,1.357),51,(.574,.823,.926),1.467,.376)
    g.lamp((.19,-25.021,2.344),(.029,-22.946,1.89),18.4,(.586,.784,.857),1.541,1.438)
    g.lamp((1.694,-22.83,.833),(-.381,-21.37,.171),22,(.526,.771,.842),1.51,.741)
    g.lamp((-1.694,-20.681,1.027),(-.113,-20.694,.102),8.7,(.463,.728,.794),1.972,.372)
    # Fine floor displacement and thrown debris near the first impact.
    b=Batch('Scattered chips',stage)
    for j in range(99):
        z=U(.019,.099);x=U(-1.67,1.67);y=U(-23.3,-19.64)
        b.chip((x,y,.012),(z,z*.88,z*.408),C([g.k.dark,g.k.locker,g.k.steel]),(.07,.13,U(-3,3)),5)
    b.finish()
    sc.render.use_motion_blur=True;sc.render.motion_blur_shutter=.312
    sc.cycles.max_bounces=3;sc.cycles.samples=32;sc.cycles.adaptive_threshold=.027
    sc.view_settings.exposure=-.33
    sc.use_nodes=True;t=sc.node_tree;t.nodes.clear()
    a=t.nodes.new('CompositorNodeRLayers');a.location=(-400,80)
    b=t.nodes.new('CompositorNodeGlare');b.glare_type='FOG_GLOW';b.quality='HIGH';b.location=(-180,80)
    if b.inputs.get('Threshold'):b.inputs['Threshold'].default_value=1.286
    if b.inputs.get('Strength'):b.inputs['Strength'].default_value=.566
    c=t.nodes.new('CompositorNodeMixRGB');c.blend_type='ADD';c.inputs[0].default_value=1.;c.inputs[2].default_value=(.0032,.0061,.0075,1.);c.location=(110,80)
    out=t.nodes.new('CompositorNodeComposite');out.location=(340,80)
    t.links.new(a.outputs[0],b.inputs[0]);t.links.new(b.outputs[0],c.inputs[1]);t.links.new(c.outputs[0],out.inputs[0])

