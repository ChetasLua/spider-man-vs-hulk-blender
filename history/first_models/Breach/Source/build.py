"""S55 / Breach. Entirely constructed set, not an image plane. Blender 4.5.
Usage blender -b -t 6 -P Source/build.py -- [--preview 26] [--samples 10].
No textures: the distant city, weather, floor, coffer, fixtures and debris are native meshes or shaders.
"""
import bpy,sys,json,math,random,argparse,collections,time
from mathutils import Vector,Matrix,Euler,Quaternion
from pathlib import Path
from math import sin,cos,pi,atan2,sqrt,radians,exp
BASE=Path(__file__).resolve().parents[1]
PROJECT=BASE.parents[1]
ap=argparse.ArgumentParser()
ap.add_argument('--preview',type=int)
ap.add_argument('--samples',type=int,default=10)
ap.add_argument('--frame',type=int,default=2687)
ap.add_argument('--out',default='Review/Test.png')
ap.add_argument('--skip-save',action='store_true')
ap.add_argument('--no-air',action='store_true')
ap.add_argument('--no-debris',action='store_true')
ap.add_argument('--catch',type=Path)
args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.name='55   /   Breach'
s.frame_start=2667;s.frame_end=2701
r=s.render;r.engine='CYCLES';r.resolution_x=3840;r.resolution_y=1608;r.resolution_percentage=100
r.fps=24;r.fps_base=1.001;r.image_settings.file_format='PNG';r.image_settings.color_mode='RGB'
r.image_settings.color_depth='8';r.image_settings.compression=18
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.view_settings.exposure=-.14
cy=s.cycles;cy.samples=48;cy.preview_samples=12;cy.use_denoising=True;cy.max_bounces=5
cy.diffuse_bounces=2;cy.glossy_bounces=2;cy.volume_bounces=0
cy.use_adaptive_sampling=True;cy.adaptive_threshold=.025;cy.sample_clamp_indirect=4.
r.use_motion_blur=True;r.motion_blur_shutter=.34
s.world=bpy.data.worlds.new('Cold sky fill');s.world.use_nodes=True
world=s.world.node_tree.nodes.get('Background')
world.inputs['Color'].default_value=(.115,.145,.21,1);world.inputs['Strength'].default_value=.27
seed=random.Random(356273);U=seed.uniform;R=seed.random;I=seed.randint;C=seed.choice
def collect(n,parent=None):
    c=bpy.data.collections.new(n);(parent or s.collection).children.link(c);return c
setroot=collect('Breach')
ccam=collect('00   /   Gate')
celev=collect('01   /   The broken edge',setroot)
croof=collect('02   /   Wires and coffers',setroot)
cwall=collect('03   /   The west hall',setroot)
cdebris=collect('04   /   Debris',setroot)
cprops=collect('05   /   The fallen seat',setroot)
ccity=collect('06   /   The island',setroot)
cfx=collect('07   /   Aftershock',setroot)
clight=collect('08   /   Daylight',setroot)
def obj(name,data,col,loc=(0,0,0)):
    b=bpy.data.objects.new(name,data);col.objects.link(b);b.location=loc;return b
def ntmat(n):
    m=bpy.data.materials.new(n);m.use_nodes=True;t=m.node_tree;t.nodes.clear()
    op=t.nodes.new('ShaderNodeOutputMaterial');op.location=(680,100)
    return m,t,op
def node(t,kind,x,y,inputs=None):
    n=t.nodes.new('ShaderNode'+kind);n.location=(x,y)
    for k,v in (inputs or {}).items():
        if isinstance(v,bpy.types.NodeSocket):t.links.new(v,n.inputs[k])
        else:n.inputs[k].default_value=v
    return n
def rgba(col):
    if isinstance(col,(float,int)):return (col,col,col,1.)
    return (*col,1.)
def mult(col,f):return tuple(v*f for v in col)
def ramp(t,x,y,values,inp,interp='LINEAR'):
    n=node(t,'ValToRGB',x,y,{0:inp});rr=n.color_ramp;rr.interpolation=interp
    rr.elements.remove(rr.elements[1]);el=rr.elements[0];el.position=values[0][0];el.color=rgba(values[0][1])
    for a,v in values[1:]:rr.elements.new(a).color=rgba(v)
    return n.outputs[0]
def op(t,operation,x,y,a,b=0.):
    n=node(t,'Math',x,y,{0:a,1:b});n.operation=operation;return n.outputs[0]
def mix(t,mode,x,y,factor,a,b):
    n=node(t,'MixRGB',x,y,{0:factor,1:a,2:b});n.blend_type=mode;return n.outputs[0]
def tex(t,x,y,coord,scale,detail=4,rough=.66):
    n=node(t,'TexNoise',x,y,{'Vector':coord,'Scale':scale,'Detail':detail,'Roughness':rough})
    return n.outputs[0]
def finish(t,op,shader):t.links.new(shader.outputs[0],op.inputs[0])
def glow(n,color,strength=1.):
    m,t,out=ntmat(n);m.diffuse_color=rgba(color)
    finish(t,out,node(t,'Emission',350,100,{0:rgba(color),1:strength}));m.cycles.emission_sampling='NONE'
    return m
def solid(n,color,rough=.75,metal=.0):
    m,t,out=ntmat(n);m.diffuse_color=rgba(color)
    pr=node(t,'BsdfPrincipled',320,100,{'Base Color':rgba(color),'Roughness':rough,'Metallic':metal})
    finish(t,out,pr);return m
def substance(n,col,rough=.76,met=0,grain=1.,depth=.01,dirt=.65,tint=None):
    # The coordinates are true scene meters: mineral aggregate continues across neighboring shards.
    m,t,out=ntmat(n);m.diffuse_color=rgba(col)
    pos=node(t,'NewGeometry',-1220,190).outputs['Position']
    mottled=tex(t,-1020,380,pos,2.2*grain,6,.72)
    grit=tex(t,-1020,90,pos,35*grain,6,.75)
    fines=tex(t,-1020,-230,pos,185*grain,2,.67)
    gr_mix=mix(t,'MIX',-790,330,.48,mottled,grit)
    gr_mix=mix(t,'MIX',-570,290,.18,gr_mix,fines)
    color=ramp(t,-330,350,[(.31,mult(col,1.-dirt)),(.48,mult(col,.72)),(.56,tint or mult(col,1.25)),(.69,mult(col,1.+dirt*1.3))],gr_mix,'EASE')
    if depth>0:
        dents=node(t,'Bump',-550,-230,{'Height':grit,'Distance':depth,'Strength':.47})
        pores=node(t,'Bump',-320,-230,{'Height':fines,'Distance':depth*.16,'Strength':.41,'Normal':dents.outputs[0]})
    pr=node(t,'BsdfPrincipled',320,100,{'Base Color':color,'Metallic':met,'Roughness':rough})
    if depth>0:t.links.new(pores.outputs[0],pr.inputs['Normal'])
    finish(t,out,pr);return m
cencrete=substance('Chalk   /   quarried concrete',(.104,.144,.142),.84,depth=.022,dirt=.9)
rock=substance('Splinter   /   fresh',(.142,.177,.165),.84,depth=.035,dirt=.84,tint=(.199,.215,.202))
char=substance('Char   /   dust',(.029,.046,.046),.88,depth=.023,dirt=.9)
flute=substance('Pilaster   /   limestone',(.131,.191,.181),.61,grain=.64,depth=.005,dirt=.46)
tile=substance('Grout   /   cement',(.039,.061,.059),.87,depth=.016,dirt=.99,tint=(.07,.091,.08))
plaster=substance('Paint   /   flaked',(.196,.242,.211),.82,depth=.008)
dust=substance('Pulverized plaster',(.034,.047,.045),.9,grain=2.,depth=.003,dirt=.77)
black=substance('Spent   /   smoke stain',(.011,.021,.023),.74,grain=.62,depth=.005)
pipe=substance('Iron   /   corroded',(.109,.106,.092),.63,.57,2.,.005,.78,(.169,.107,.08))
iron=solid('Rebar   /   gunmetal',(.062,.069,.079),.57,.79)
flex=solid('Conduit   /   unlit rubber',(.01,.014,.016),.49)
board=substance('Office   /   fumed walnut',(.046,.032,.024),.44,.11,grain=1.7,depth=.002)
brass=substance('Office   /   brass oxidized',(.54,.392,.261),.34,.78,grain=1.1,depth=.003,dirt=.53)
leather=substance('Office   /   green hide',(.027,.059,.062),.51,.07,grain=2.4,depth=.0015)
shade=glow('Wall sconce   /   frosted core',(1.,.49,.19),1.2)
sconce=glow('Heated brass',(1.,.384,.15),.48)
class Batch:
    def __init__(self,n,col,bvl=0.,smooth=False):
        self.n=n;self.col=col;self.v=[];self.f=[];self.ma=[];self.idx=[];self.bvl=bvl;self.smooth=smooth
    def mesh(self,verts,faces,m):
        off=len(self.v);self.v.extend(verts)
        self.f.extend(tuple(k+off for k in face) for face in faces)
        if m not in self.ma:self.ma.append(m)
        self.idx.extend([self.ma.index(m)]*len(faces))
    def box(self,center,dims,m,rot=None):
        a,b,c=[v*.5 for v in dims]
        xyz=[(-a,-b,-c),(a,-b,-c),(a,b,-c),(-a,b,-c),(-a,-b,c),(a,-b,c),(a,b,c),(-a,b,c)]
        if rot is not None:
            M=Euler(rot).to_matrix() if isinstance(rot,(tuple,list)) else rot
            xyz=[M@Vector(v) for v in xyz]
        x,y,z=center
        self.mesh([(x+i,y+j,z+k) for i,j,k in xyz],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
    def rail(self,p,q,w,h,m,roll=0):
        p,q=Vector(p),Vector(q);v=q-p
        if v.length<.000001:return
        self.box((p+q)*.5,(w,h,v.length),m,v.to_track_quat('Z','Y').to_matrix()@Matrix.Rotation(roll,3,'Z'))
    def pole(self,p,q,r1,r2,m,segs=8):
        a=Vector(p);b=Vector(q);vec=b-a
        if vec.length<.000001:return
        rot=vec.to_track_quat('Z','Y')
        tangents=[rot@Vector((cos(2*pi*j/segs),sin(2*pi*j/segs),0)) for j in range(segs)]
        vs=[a+t*r1 for t in tangents]+[b+t*r2 for t in tangents]
        faces=[tuple(reversed(range(segs))),tuple(range(segs,2*segs))]
        for j in range(segs):
            k=(j+1)%segs;faces.append((j,k,k+segs,j+segs))
        self.mesh(vs,faces,m)
    def slab(self,pts,down,up,m):
        n=len(pts);lo=down if isinstance(down,(tuple,list)) else [down]*n
        high=up if isinstance(up,(tuple,list)) else [up]*n
        vs=[(x,y,z) for zseq in (lo,high) for (x,y),z in zip(pts,zseq)]
        fs=[tuple(reversed(range(n))),tuple(range(n,n*2))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
        self.mesh(vs,fs,m)
    def chip(self,loc,size,m,rot=None,n=6,sh=.28):
        x,y,z=size;t=U(-pi,pi);vs=[]
        corners=[]
        for i in range(n):
            a=t+(i+U(-.18,.18))*2*pi/n;w=U(.73,1.23)
            corners.append((cos(a)*x*.5*w,sin(a)*y*.5*w))
        for k in (-1,1):
            for u,v in corners:
                vs.append(Vector((u+U(-sh,sh)*x*.32,v+U(-sh,sh)*y*.32,z*(k*.5+U(-sh,sh)))))
        if rot:vs=[Euler(rot).to_matrix()@v for v in vs]
        vs=[v+Vector(loc) for v in vs]
        fs=[]
        for i in range(n):
            j=(i+1)%n
            fs.extend(((i,j,j+n),(i,j+n,i+n)))
        for i in range(1,n-1):fs.extend(((0,i+1,i),(n,n+i,n+i+1)))
        self.mesh(vs,fs,m)
    def finish(self,origin=None):
        if not self.v:return None
        me=bpy.data.meshes.new(self.n)
        if origin is not None:
            p=Vector(origin);self.v=[Vector(v)-p for v in self.v]
        me.from_pydata(self.v,[],self.f)
        for m in self.ma:me.materials.append(m)
        if len(self.ma)>1:me.polygons.foreach_set('material_index',self.idx)
        if self.smooth:me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
        me.update()
        ob=obj(self.n,me,self.col,origin if origin is not None else (0,0,0))
        if self.bvl:
            b=ob.modifiers.new('Roundovers','BEVEL');b.width=self.bvl;b.segments=2;b.limit_method='ANGLE'
            b.angle_limit=.36;b.harden_normals=True
            ob.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
        self.ob=ob;return ob
def cable(name,pts,rad,mat,co,smooth=True,tip=1.0):
    data=bpy.data.curves.new(name,'CURVE');data.dimensions='3D';data.bevel_resolution=2
    data.bevel_depth=rad;data.resolution_u=5;data.materials.append(mat);data.use_fill_caps=True
    spl=data.splines.new('BEZIER' if smooth else 'POLY')
    if smooth:
        spl.bezier_points.add(len(pts)-1)
        for v,p in zip(spl.bezier_points,pts):
            v.co=p;v.handle_left_type=v.handle_right_type='AUTO'
        spl.bezier_points[-1].radius=tip
    else:
        spl.points.add(len(pts)-1)
        for v,p in zip(spl.points,pts):v.co=(*p,1.)
        spl.points[-1].radius=tip
    return obj(name,data,co)
def light(n,typ,pt,watts,tint,siz,target=None):
    d=bpy.data.lights.new(n,typ);d.energy=watts;d.color=tint
    if typ=='AREA':
        d.shape='RECTANGLE';d.size=siz[0];d.size_y=siz[1]
    else:d.shadow_soft_size=siz
    b=obj(n,d,clight,pt)
    if target:b.rotation_euler=(Vector(target)-b.location).to_track_quat('-Z','Y').to_euler()
    return b
def key(b,k,f):b.keyframe_insert(data_path=k,frame=f)
cam=bpy.data.cameras.new('37 mm   /   fixed gate');cam.sensor_fit='HORIZONTAL';cam.sensor_width=36
cam.clip_start=.05;cam.clip_end=400.;cam.passepartout_alpha=1.
s.camera=o=obj('55   /   Absorb',cam,ccam,(0,-8.50,1.465));o.rotation_mode='QUATERNION'
cal=json.loads((PROJECT/'analysis/camera.json').read_text());origin=Euler((pi/2,0,0)).to_quaternion()
for f in range(2667,2702):
    c=cal[f-1];cam.lens=37*c['scale'];cam.shift_x=-c['x']/960;cam.shift_y=c['y']/960
    for k in ['lens','shift_x','shift_y']:key(cam,k,f)
    o.rotation_quaternion=origin@Quaternion((0,0,1),c['angle']);key(o,'rotation_quaternion',f)
for f,title in [(2667,'Approach'),(2676,'Interception'),(2687,'Contact'),(2701,'Hold')]:
    s.timeline_markers.new(title,frame=f)
# World conversion from active aperture longitudinal distance in meters.
F=480*37/36
def xyz(u,v,dist):
    return ((u-240)*dist/F,dist-8.5,1.465+(100.5-v)*dist/F)
def edge(y):return -3.90+.308*y
def born(x,y):return x>=edge(y)+.012

# Floor slab and damaged office tiles.
base=Batch('Cantilever   /   broken slab',celev,.007)
interval=[-4.+.16*i for i in range(67)]
border=[(edge(y)+U(-.062,.028),y) for y in reversed(interval)]
base.slab(border+[(13,-4.),(13,interval[-1])],-.402,-.034,cencrete)
base.box((7.45,11.20,-.208),(18.1,9.42,.39),cencrete)
base.finish()
tiles=Batch('Locally lifted paving',celev,.0018)
for i in range(25):
    y=-3.+.665*i
    for j in range(28):
        x=-5.25+j*.655+U(-.002,.002)
        if x+.33<edge(y)-.12:continue
        pts=[(x-.325,y-.329),(x+.325,y-.329),(x+.325,y+.329),(x-.325,y+.329)]
        def project(p):return p[0]-edge(p[1])-.003
        clipped=[]
        for h,p in enumerate(pts):
            q=pts[(h+1)%len(pts)];v=project(p);w=project(q)
            if v>=0:clipped.append(p)
            if v*w<0:
                t=v/(v-w);clipped.append((p[0]+(q[0]-p[0])*t,p[1]+(q[1]-p[1])*t))
        if len(clipped)<3:continue
        top=U(-.004,0.)
        if R()>.67:
            tiles.slab(clipped,-.04,top,tile)
            continue
        mid=Vector((sum(p[0] for p in clipped)/len(clipped),sum(p[1] for p in clipped)/len(clipped)))
        mid.x+=U(-.023,.025);mid.y+=U(-.04,.049)
        for h,p in enumerate(clipped):
            if x<edge(y)+.38 and R()<.39:continue
            q=clipped[(h+1)%len(clipped)]
            vv=[Vector(p),Vector(q),mid];ctr=sum(vv,Vector((0,0)))/3.
            tris=[tuple(ctr+(t-ctr)*U(.97,.997)) for t in vv]
            tilt=U(.003,.039) if x<edge(y)+.6 or y>2.4 else U(.0,.0022)
            tiles.slab(tris,-.032,[top,top,top+tilt],tile)
tiles.finish()
# Receive very fine fracture lines along the glazing break.
cracks=Batch('Radial fractures',celev)
for i in range(40):
    y=U(-2.25,4.);x=edge(y)+U(.09,2.5);a=U(-1.3,1.3);rad=U(.001,.005)
    for k in range(I(3,7)):
        b=U(.041,.26);u=x+b*cos(a);v=y+b*sin(a)
        cracks.rail((x,y,.0003),(u,v,.0003),rad,.00076,black)
        a+=U(-.88,.88);x,y=u,v;rad*=.87
cracks.finish()
face=Batch('Fascia   /   fractured edges',celev)
for i in range(256):
    y=U(-3.6,6.2)
    face.chip((edge(y),y,U(-.3,-.091)),(U(.08,.21),U(.06,.38),U(.025,.106)),C([tile,cencrete,char,rock]),(U(-.23,.23),U(.06,.92),U(-1.,1.)),I(4,7))
face.finish()
# Corridor has two registers of inset paneling, a recessed transom, a warm lit inner room, a fractured shelving unit.
wall=Batch('The corridor   /   shell',cwall,.016)
wall.box((5.5,15.8,2.0),(19.5,.3,4.5),black)
wall.box((9.52,8.1,2.03),(.26,16.,4.4),black)
wall.box((-2.31,10.26,2.07),(.29,10.,4.3),cencrete)
wall.box((5.25,11.82,1.96),(6.55,.28,4.1),black)
wall.box((5.97,6.89,3.02),(15.88,.33,.37),cencrete)
wall.box((6.58,7.74,1.47),(6.15,.25,3.14),black)
wall.box((3.896,11.57,3.39),(12.41,10.9,.34),black)
wall.finish()
molding=Batch('Trim   /   friezes and battens',cwall,.006)
for y,start,end in [(7.47,3.39,9.5),(11.56,2.06,8.47),(15.51,-3.5,7.1)]:
    for z,dep,h,m in [(.08,.22,.17,board),(.26,.12,.026,brass),(.92,.12,.009,brass),(.94,.14,.041,board),(2.88,.16,.065,black),(2.93,.20,.04,cencrete),(3.12,.22,.16,cencrete)]:
        molding.box(((start+end)*.5,y,z),(end-start,dep,h),m)
    for j in range(int((end-start)/.88)):
        x=start+.88*j
        for u,z,p,h in [(.03,1.56,.033,2.53),(.81,1.56,.032,2.53),(.42,2.81,.815,.034),(.42,.31,.815,.033)]:
            molding.box((x+u,y,z),(p,.078,h),board)
        molding.box((x+.42,y+.028,1.58),(.709,.065,2.39),black)
molding.finish()
for i,(x,y,z) in enumerate([(1.24,14.2,1.52),(3.33,11.25,1.62),(.51,11.67,1.53)]):
    a=Batch('Art deco torch   /   %02d'%i,cwall,.003)
    a.pole((x,y,z-.356),(x,y,z-.14),.012,.049,brass,12)
    a.pole((x,y,z-.165),(x,y,z+.12),.022,.056,shade if i!=2 else sconce,8)
    for k in (-.147,.118):
        v=.023 if k<0 else .058
        a.pole((x,y,z+k-.012),(x,y,z+k+.012),v,v,brass,12)
    a.finish()
    light('Filament   /   %02d'%i,'POINT',(x,y-.22,z+.16),16. if i!=2 else 6.,(1.,.57,.24),.35)
light('Service light   /   amber','AREA',(3.8,11.21,2.75),16.,(1.,.45,.2),(.54,.33),(.4,13.7,2.84))
# Fallen shelving, tilted as one assembly. Heavy rails, thin brass reveals, books, exposed hinges.
shelves=Batch('Collapsed shelving',cwall,.005)
rot=Euler((-.19,.56,-.32)).to_matrix();anchor=Vector((-.88,6.40,1.63))
def shelf(pt,dims,m):
    shelves.box(anchor+rot@Vector(pt),dims,m,rot)
shelf((0,.226,0),(1.58,.074,2.85),board)
for x in (-.763,0,.763):shelf((x,0,0),(.062,.52,2.91),board)
for x in (-.733,.02,.733):shelf((x,-.267,0),(.011,.018,2.87),brass)
for j in range(8):
    z=-1.42+j*.406
    shelf((0,0,z),(1.589,.51,.052),board);shelf((0,-.27,z),(1.59,.019,.017),pipe)
    if j>5:continue
    for i in range(11):
        if R()<.80:continue
        h=U(.15,.325);shelf((-.665+i*.13,.033,z+.031+h*.5),(.085,.222,h),C([black,leather,pipe,cencrete]))
shelves.finish()
# Fluted piers. Each vertical return is modeled; the lower section has delaminated ribs and projecting bars.
def pier(idx,x,y,w):
    stone=Batch('Pilaster %02d   /   shaft'%idx,cwall,.005)
    broken=Batch('Pilaster %02d   /   spalled ribs'%idx,cwall)
    y0=y-w*.5
    stone.box((x,y,1.83),(w-.032,w-.029,3.66),cencrete)
    for j in range(11):
        off=(j-5)*(w-.065)/10;start=U(.18,.53)
        if idx==1 and j<9:start+=U(.0,.78)
        end=3.574-U(.01,.04)
        for pt,dim in [((x+off,y0-.012,(end+start)/2.),(.050,.075,end-start)),((x-.5*w-.011,y+off,(end+start)/2.),(.074,.05,end-start))]:
            stone.box(pt,dim,flute)
        if idx==1:
            z=.18
            while z<start:
                dz=U(.029,.18)
                broken.chip((x+off,y0-.009,z),(.079,.12,dz),C([flute,char,cencrete,rock]),(U(-.26,.26),U(-.5,.43),U(-.36,.53)),I(4,7))
                z+=dz*.84
            if j%3==0:
                a=(x+off,y0-.048,start+.034);b=(x+off+.009,y0-.11,start*.65);c=(x+off-.027,y0-.087,.16)
                cable('Uncovered steel', [a,b,c],.0085,pipe,cwall)
    for z,margin,height,m in [(.09,.111,.18,char),(.185,.074,.036,flute),(.224,.044,.043,cencrete),(3.579,.052,.073,flute),(3.658,.127,.074,flute)]:
        stone.box((x,y,z),(w+margin,w+margin,height),m)
    stone.finish();broken.finish()
pier(1,3.316,6.11,.84)
pier(2,6.43,5.95,.92)
pier(3,9.3,6.,.95)
# Exposed column to the left: rough profile, cross-section torn out, strata of steel showing through.
jamb=Batch('Blown out   /   jamb',celev)
jamb.box((-1.93,5.07,1.92),(.49,.56,3.91),cencrete)
for i in range(442):
    z=U(.02,3.77);x=U(-2.23,-1.70)+.066*sin(z*5);y=U(4.715,5.21)
    jamb.chip((x,y,z),(U(.047,.23),U(.1,.38),U(.072,.256)),C([cencrete,rock,char,cencrete]),(U(-.56,.56),U(-.59,.56),U(-1.,1.)),I(4,8))
jamb.finish()
for i in range(8):
    x=U(-2.33,-1.91);y=U(4.59,4.79);z=U(0.,2.2)
    cable('Jamb   /   bent reinforcement',[(x,y,z),(x+U(-.18,.19),y-.063,z+.47),(x+U(-.09,.16),y,3.72)],U(.006,.012),pipe,celev)
# Exposed ceiling. Recesses above a run of shallow masks.
roof=Batch('Coffers   /   depth grid',croof,.007)
roof.box((3.57,8.17,3.961),(11.6,10.62,.345),char)
for i in range(10):
    y=3.41+i*.892
    roof.box((3.925,y,3.54),(12.33,.113,.21),cencrete)
    roof.box((3.925,y,3.436),(12.33,.166,.056),flute)
for i in range(13):
    x=-2.037+i*1.009
    roof.box((x,7.66,3.54),(.127,8.55,.215),cencrete)
    roof.box((x,7.66,3.43),(.175,8.55,.05),flute)
    for j in range(9):
        if i<5 and R()<.28:continue
        roof.box((x+.503,3.85+j*.892,3.63),(.923,.832,.088),cencrete)
roof.box((3.92,6.32,3.014),(12.21,.26,.243),cencrete)
roof.box((3.92,6.20,2.87),(12.28,.16,.064),flute)
roof.finish()
cap=Batch('Torn   /   lintel',croof)
for i in range(330):
    x=U(-2.22,2.86);y=U(3.24,5.18);z=3.50+U(-.14,.16)
    cap.chip((x,y,z),(U(.028,.37),U(.09,.32),U(.034,.226)),C([rock,cencrete,plaster,char]),(U(-.47,.47),U(-.42,.42),U(-.75,.75)),I(4,7))
cap.finish()
# Looped service wires and individual snapped ends. Bend them by hand in Edit Mode.
for k in range(54):
    a=U(-2.475,.44);b=min(a+U(.34,1.54),.86);d=U(1.79,2.925)
    v=U(.48,.984);start=3.872+U(-.053,.05)
    mid=(a+b)*.5+U(-.18,.18)
    points=[(a,d,start),(a+.066,d+U(-.05,.12),start-v*.53),(mid,d-.07,start-v),(b-.07,d-.11,start-v*.56),(b,d-.115,start+.12)]
    cable('Hanging conduit   /   %02d'%k,points,U(.0041,.010),C([flex,flex,pipe,iron]),croof)
for k in range(23):
    x=U(-2.455,-2.12) if k<14 else U(-1.75,.84);y=U(2.16,3.33);z=U(2.89,3.22)
    if k in (0,4,6,12): z=U(2.755,2.865)
    d=U(-.041,.046);u=U(-.113,.074)
    pts=[(0,0,0),(d,.018,(z-3.953)*.45),(u,.078,(z-3.953)*.86),(u+d*.48,.21,z-3.953)]
    cab=cable('Moving ends   /   %02d'%k,pts,U(.004,.009),C([flex,flex,iron]),croof,tip=U(.32,1.))
    cab.location=(x,y,3.953)
    ph=U(-2,2)
    for f in range(2665,2706,4):
        cab.rotation_euler.y=.089*sin((f-2667)*.132+ph)
        cab.rotation_euler.x=.03*cos((f-2667)*.175+ph);key(cab,'rotation_euler',f)

# A raked wedge of debris from the stairwell to the broken office. No hidden holdouts.
def ridge(x,y):
    # Reference y=126 at Z~.68, Y~6.3.
    return (.524*exp(-((y-5.56)/1.45)**2-((x+.37)/2.21)**2) +
            .208*exp(-((y-3.66)/1.03)**2-((x-1.61)/2.)**2) +
            .21*exp(-((y-4.76)/1.44)**2-((x-2.1)/1.45)**2))
def behind_edge(x,y):return x>edge(min(y,5.7))+.02
if not args.no_debris:
    boulders=Batch('Fall   /   structural rubble',cdebris)
    ceramics=Batch('Fall   /   bricks, lintels and trim',cdebris,.003)
    for j in range(4450):
        x=U(-2.96,5.94);y=U(1.52,7.63)
        if not behind_edge(x,y):continue
        h=ridge(x,y);jitter=R()
        if h<.034 and R()<.6:continue
        length=U(.13,.534)*(.39+min(h*2,1.)*.66)
        d=length*U(.27,.96);v=length*U(.163,.456)
        z=(h*jitter)+v*.19
        tilt=(U(-.78,.78),U(-.79,.79),U(-pi,pi))
        if R()<.055:
            ceramics.box((x,y,z),(length*1.32,d*.67,v*.57),C([cencrete,plaster,board,pipe,rock]),tilt)
        else:
            boulders.chip((x,y,z),(length,d,v),C([cencrete,rock,char,char,rock,cencrete,tile,black]),tilt,I(4,8),.38)
    boulders.finish()
    # Silhouette accents.
    for x,y,z,wx,wy,h,rot in [(-.42,5.67,.74,1.34,.96,.126,(.17,-.08,.067)),(.65,5.28,.59,1.05,.7,.185,(-.16,.37,-.16)),(-1.31,3.81,.35,1.12,.87,.115,(.05,-.26,-.37)),(1.49,4.23,.38,1.54,.22,.103,(-.24,.58,.25)),(.156,3.45,.471,.78,.28,.135,(.23,-.07,-.25))]:
        ceramics.box((x,y,z),(wx,wy,h),rock,rot)
    ceramics.finish()
    for j in range(32):
        x=U(-2.07,2.3);y=U(2.9,5.6);z=ridge(x,y)
        p=(x+U(-.36,.36),y+U(-.2,.4),z+U(.05,.4))
        q=(p[0]+U(-.53,.42),p[1]-.173,p[2]+U(-.23,.25))
        cable('Spalled steel',[(x,y,z-.21),p,q],U(.004,.013),C([iron,pipe,flex]),cdebris,False)
    for j in range(4):
        b=Batch(['Fragments   /   masonry','Fragments   /   scree','Fragments   /   gravel','Fragments   /   grit'][j],cdebris)
        for i in range((1460,2340,4600,7300)[j]):
            x=U(-4.9,5.3);y=U(-2.86,5.5)
            if not behind_edge(x,y):continue
            stage=abs(x)<3.4 and -1.81<y<1.5
            fall=sin(x*4.+sin(y*2.1))*cos(y*5.2+sin(x*2.92))
            if R()>.68+fall*.52 or stage and R()>(.19,.56,.85,.988)[j]:continue
            scale=U(1.,2.7)*(.073,.031,.018,.0052)[j]*(1.33 if x-edge(y)<.686 or y< -1.32 else 1.)
            if stage:scale*=.368
            a=scale*U(.54,1.13);h=scale*U(.14,.59)
            spin=(U(-.4,.4),U(-.66,.66),U(-pi,pi))
            material=C([char,char,cencrete,black,plaster,rock,dust,tile,tile])
            b.chip((x,y,ridge(x,y)+h*.19),[scale,a,h],material,spin,I(3,6),.32)
        b.finish()
    # Powder on the floor. Tiny animated splinters and detritus kept separate.
    specks=Batch('Silts and dusting',cdebris)
    for i in range(1530):
        x=U(-4.82,4.35);y=U(-2.95,3.95)
        if not behind_edge(x,y):continue
        if sin(x*4.52+y*2)+cos(x*4.22-y*2.03)<-.4:continue
        a=U(.018,.222)
        specks.chip((x,y,.0011),(a,a*U(.36,1.4),U(.0011,.0032)),C([dust,char,tile,cencrete]),(0,0,U(-pi,pi)),I(4,9))
    specks.finish()
# Loose paving at the short end of the projecting slab: angular shards with exposed coal-black beds.
    busted=Batch('Broken paving   /   lip',cdebris)
    for k in range(277):
        y=U(-1.39,1.91);x=edge(y)+U(.037,.835)
        if x> -3.08:continue
        a=U(.036,.28)*(1. if k<127 else .33);h=a*U(.047,.315)
        busted.chip((x,y,.001+h*.21),(a,a*U(.37,1.37),h),C([char,black,rock,char,cencrete,tile]),(U(-.14,.14),U(-.14,.14),U(0.,pi)),I(4,7),.16)
    busted.finish()
    # Fine-grained broken screed over the main pile lends scale to the broad fractures.
    bed=Batch('Spall dust   /   aggregate',cdebris)
    for i in range(6420):
        x=U(-2.3,3.5);y=U(1.68,6.26)
        if not behind_edge(x,y):continue
        a=U(.012,.113);z=ridge(x,y)*U(.54,1.07)
        bed.chip((x,y,z+U(.002,.029)),(a,a*U(.4,1.03),a*U(.24,.6)),C([rock,char,cencrete,black,plaster,char,dust]),(U(-.8,.8),U(-.8,.8),U(0.,pi)),I(3,5),.31)
    bed.finish()
# Upholstered desk chair tipped on its back in the lower right corner; nailheads and lathed rails.
chair=Batch('Chair   /   broken mahogany runners',cprops,.0045)
nails=Batch('Chair   /   brass tacks',cprops)
# Projective marks on a reference rectangle become physical corners at two different depths.
q0=Vector(xyz(390,157,7.74));q1=Vector(xyz(455,177,7.49))
q2=Vector(xyz(414,212,6.44));q3=Vector(xyz(359,203,6.77))
for a,b in [(q0,q3),(q1,q2),(q3,q2)]:
    chair.rail(a,b,.068,.106,board)
    chair.rail(a+Vector((0,-.023,.035)),b+Vector((0,-.023,.035)),.013,.014,brass)
for j in range(3):
    t=.74+j*.07
    chair.rail(q0.lerp(q1,t),q3.lerp(q2,t),.026,.054,board)
for j in range(16):
    def routed(t):
        v=q0.lerp(q1,t);v.z+=.15*(t-.46)**2-.022;v.x+=.022*sin(t*pi);return v
    t0=(j-1)/14.;t1=j/14.
    a,b=routed(t0),routed(t1)
    chair.rail(a,b,.08,.136,board)
    for dz in (.05,.069):
        off=Vector((0,-.036,dz))
        chair.rail(a+off,b+off,.012,.011,brass)
    for j2 in range(3):
        p=a.lerp(b,j2/3.)+Vector((0,-.050,.029))
        nails.pole(p,p+Vector((0,-.008,.006)),.008,.007,brass,8)
chair.finish();nails.finish()
damask=Batch('Chair   /   hide',cprops,.002)
a,b,c,d=(q0.lerp(q1,.068),q0.lerp(q1,.687),q3.lerp(q2,.687),q3.lerp(q2,.068))
damask.mesh([a,b,c,d],[tuple(range(4))],leather)
ho=damask.finish();m=ho.modifiers.new('Backing','SOLIDIFY');m.thickness=.022
spokes=Batch('Casters   /   chrome',cprops,.002)
q=Vector(xyz(438,150,11.01))
for j in range(5):
    angle=pi*2*j/5+.4
    qp=q+Vector((cos(angle)*.312,.04*sin(angle),sin(angle)*.247))
    spokes.pole(q,qp,.019,.008,iron,8)
    spokes.pole(qp,qp+Vector((0,.048,0)),.034,.034,flex,8)
spokes.pole(q,q+Vector((.023,.51,-.254)),.036,.03,iron,12);spokes.finish()
# Weather: a depth-sorted miniature of the far island. No photographic panorama or actor plates.
# A horizon is below the vanishing point of the hall. The colors are linear AgX values, not a copied image.
def sky_material():
    m,t,out=ntmat('Low cloud   /   haze')
    coord=node(t,'TexCoord',-1120,160).outputs['Generated']
    sep=node(t,'SeparateXYZ',-880,453,{0:coord})
    vec=node(t,'VectorMath',-893,-40);vec.operation='MULTIPLY';t.links.new(coord,vec.inputs[0]);vec.inputs[1].default_value=(5.26,1.,22.)
    noise=tex(t,-656,-96,vec.outputs[0],1.14,7,.57)
    var=op(t,'MULTIPLY',-450,-67,op(t,'SUBTRACT',-650,-370,noise,.5),.089)
    alt=op(t,'ADD',-232,158,sep.outputs[2],var)
    hue=ramp(t,60,366,[(.0,(.68,1.19,1.41)),(.42,(.72,1.06,1.26)),(.443,(1.88,1.91,1.26)),(.458,(1.66,1.872,1.29)),(.482,(.655,1.24,1.269)),(.546,(1.31,1.77,1.394)),(.611,(.30,.697,.771)),(.69,(.33,.706,.786)),(.816,(.307,.543,.67)),(1.,(.267,.523,.683))],alt,'EASE')
    detail=tex(t,-425,-613,vec.outputs[0],7.34,6,.73)
    detail=op(t,'MULTIPLY',-199,-501,detail,.467)
    hue=mix(t,'MULTIPLY',90,-93,1.,hue,op(t,'ADD',-55,-526,detail,.748))
    strip=ramp(t,-202,-261,[(.1,(.584,1.,1.17)),(.425,(.721,1.17,1.12)),(.44,(.325,.793,1.07)),(.4465,(.389,.935,1.26)),(.448,(.604,.993,1.15))],sep.outputs[2])
    shore=op(t,'LESS_THAN',94,-209,sep.outputs[2],.4484)
    hue=mix(t,'MIX',344,225,shore,hue,strip)
    finish(t,out,node(t,'Emission',547,122,{0:hue,1:.96}))
    m.cycles.emission_sampling='NONE';return m
weather=Batch('Weather   /   offshore',ccity)
# Span 600 vertical screen units, centered at 84.
weather.box((0,126.5,1.465+(100.5-84.)*135/F),(252,.11,600.*135./F),sky_material())
sky=weather.finish();sky.visible_shadow=False;sky.visible_diffuse=False
def town_mat():
    m,t,out=ntmat('City   /   gridded windows')
    pos=node(t,'NewGeometry',-1400,117)
    separate=node(t,'SeparateXYZ',-1160,470,{0:pos.outputs[0]})
    i=op(t,'ADD',-960,490,separate.outputs[0],separate.outputs[1])
    def bands(x,y,v,f,width):
        frac=op(t,'FRACT',x+190,y,op(t,'MULTIPLY',x,y,v,f))
        return op(t,'LESS_THAN',x+390,y,frac,width)
    on=op(t,'MULTIPLY',-330,354,bands(-870,560,i,9.7,.69),bands(-870,400,separate.outputs[2],7.31,.74))
    normal=node(t,'SeparateXYZ',-1170,-50,{0:pos.outputs['True Normal']})
    intensity=op(t,'MULTIPLY',-661,-100,normal.outputs[0],.12)
    texa=tex(t,-902,117,pos.outputs[0],5.2,3,.75)
    # Stable noise per city facade via vertex color, procedural illuminated floors.
    tint=node(t,'VertexColor',-549,-344);tint.layer_name='Masonry'
    var=op(t,'ADD',-324,-60,op(t,'MULTIPLY',-514,62,texa,.61),intensity)
    a=op(t,'ADD',-143,-63,var,.88)
    amplitude=op(t,'SUBTRACT',47,-22,a,op(t,'MULTIPLY',-127,337,on,.469))
    wall=mix(t,'MULTIPLY',219,219,1.,tint.outputs['Color'],op(t,'MULTIPLY',.4,-260,amplitude,.55))
    finish(t,out,node(t,'Emission',466,165,{0:wall,1:1.}))
    m.cycles.emission_sampling='NONE';return m
def town():
    m=town_mat()
    for district,(a,b,low,high,step,depth,contrast) in enumerate([(116,132,125,132,1.095,106,.114),(124,153,132,144,1.63,84,.172),(137,187,139,159,2.71,63,.284),(149,213,150,179,3.48,49,.35),(176,232,168,196,5.18,41,.36)]):
        blocks=Batch('Island   /   %02d'%district,ccity)
        colors=[]
        for row in range(4):
            xx=-90
            while xx<224.:
                span=step*U(.55,1.47);dist=depth+row*3.22+U(-1.7,1.7)
                top=U(low,high)+step*(2.4-row)
                if R()<.058:top-=step*U(1.,4.)
                bot=max(b+22.,top+8)
                v0=xyz(xx,top,dist);v1=xyz(xx,bot,dist);w=span*dist/F
                variants=[(1.217,1.56,1.658),(1.393,1.59,1.55),(1.144,1.408,1.67),(.74,1.32,1.61),(1.54,1.59,1.49),(1.427,1.346,1.19)]
                tone=tuple(q*(1.-contrast*1.64)+p*(contrast*1.64) for q,p in zip((.873,1.221,1.183),C(variants)))
                if R()<.084:tone=tuple(v*.62 for v in tone)
                if R()<.045:tone=(.14,.542,.92)
                color=mult(tone,U(.73-contrast,1.14+contrast))
                start=len(blocks.v)
                blocks.box((v0[0],v0[1],.5*(v0[2]+v1[2])),(w,w*U(.6,1.38),v0[2]-v1[2]),m)
                if R()<.29:
                    blocks.pole((v0[0],v0[1],v0[2]),(v0[0],v0[1],v0[2]+w*U(.32,1.316)),w*.020,w*.012,m,5)
                if R()<.47:
                    blocks.box((v0[0],v0[1],v0[2]+w*.17),(w*.63,w*.48,w*.36),m)
                colors.extend([rgba(color)]*(len(blocks.v)-start));xx+=span*U(.98,1.37)
        b=blocks.finish();t=b.data.color_attributes.new(name='Masonry',type='FLOAT_COLOR',domain='POINT')
        t.data.foreach_set('color',[q for c in colors for q in c])
        b.visible_diffuse=False;b.visible_shadow=False
town()

# Additional slender Deco high rises punctuate the dense, distant shoreline.
def spires():
    dark=glow('Tower   /   ocean glass',(.25,.497,.726),.918)
    tower=glow('Tower   /   sandstone',(.909,.93,.789),.919)
    bronze=glow('Tower   /   pale copper',(.69,.691,.562),.924)
    ice=glow('Tower   /   pale cap',(.92,1.12,1.106),1.02)
    for i,(u,v,w) in enumerate([(7,149,3.),(39,143,5.),(59,157,4.8),(79,144,3.),(81,157,3.52),(116,151,4.12),(125,154,7.),(150,143,4.8)]):
        b=Batch('Towers   /   %d'%i,ccity)
        dist=36.+.27*i;p=Vector(xyz(u,v,dist));w=w*dist/F;h=w*12
        tint=dark if i in [1,4,6] else C([tower,bronze])
        b.box(p-Vector((0,0,h*.5)),(w,w,h),tint)
        for j in range(7):
            off=w*(-.47+.156*j)
            b.box(p+Vector((off,-w*.501,-h*.5)),(w*.065,w*.035,h),ice)
        for j in range(18):b.box(p+Vector((0,-w*.512,-w*.473*j)),(w,w*.016,w*.042),bronze)
        b.box(p+Vector((0,0,w*.19)),(w*.7,w*.73,w*.442),tint)
        b.box(p+Vector((0,0,w*.54)),(w*.435,w*.479,w*.269),ice)
        b.pole(p,p+Vector((0,0,w*1.45)),w*.027,w*.008,ice,7)
        ax=b.finish();ax.visible_shadow=False;ax.visible_diffuse=False
spires()
# The suspended grit separates near field from the distant wall. These have individual ballistic trajectories.
def drift():
    for i in range(119):
        far=i>72
        d=U(9.68,13.) if far else U(6.6,10.2)
        px,py=U(-50.,470.),U(-54.,172.)
        if 95<px<298 and py>24 and not far:continue
        if i in (0,1,2):
            px,py,d=[(14.,107.,9.6),(49.,123.,11.),(387,89.,10.48)][i]
        center=Vector(xyz(px,py,d));a=U(.002,.012) if i>9 else U(.028,.131)
        piece=Batch('Tumbling detritus   /   %03d'%i,cfx)
        piece.chip((0.,0.,0.),(a,a*U(.37,1.23),a*.33),C([char,cencrete,rock,plaster]),None,5)
        chip=piece.finish()
        ang=Euler((U(0,pi),U(0,pi),U(0,pi)));rate=Vector((U(-3.,3.),U(-6.,6.),U(-4.,4.)))
        vel=Vector((U(-1.8,.71),U(-.42,.3),U(-.55,.7)));gravity=U(.61,2.6)
        for f in (2665,2671,2676,2681,2687,2693,2699,2704):
            t=(f-2687)*1001./24000
            chip.location=center+vel*t-Vector((0,0,t*t*gravity*.5));key(chip,'location',f)
            chip.rotation_euler=Vector(ang)+rate*t;key(chip,'rotation_euler',f)
drift()
light('Left   /   broad daylight','AREA',(-5.15,1.66,4.65),627.,(.926,.973,.858),(4.47,3.8),(-1.,-.12,.52))
light('Left   /   reflected sky','AREA',(-5.6,-2.96,2.15),236.,(.644,.914,1.),(3.7,3.21),(-.83,1.86,.81))
light('Rake   /   warm edge','AREA',(-4.51,3.76,2.86),448.,(.989,.948,.802),(1.76,1.32),(-1.63,-.27,1.53))
light('Glazing   /   return','AREA',(-3.9,-.99,.03),73.,(.385,.775,.906),(1.5,2.),(.05,3.6,1.12))
light('Front   /   eye bounce','AREA',(-.49,-4.28,1.78),47.,(.419,.754,.942),(4.26,1.3),(.48,.3,1.78))
if not args.no_air:
    # Surface-free volume of fine plaster. The actor lane is clear up to y=.3 m.
    fogmat,t,out=ntmat('Air   /   plaster in suspension')
    a=node(t,'TexCoord',-703,120).outputs['Generated']
    noise=tex(t,-468,216,a,3.75,4,.68)
    dens=op(t,'MULTIPLY',-220,184,noise,.078)
    scatter=node(t,'VolumeScatter',98,12,{'Color':(.358,.675,.762,1),'Density':dens,'Anisotropy':.19})
    t.links.new(scatter.outputs[0],out.inputs['Volume'])
    fog=Batch('Air   /   fractured plaster',cfx)
    fog.box((2.9,5.89,1.81),(13.52,11.16,3.62),fogmat)
    gas=fog.finish();gas.display_type='WIRE';gas.hide_select=True
    # A thin, depth-varying sheet of falling plaster illuminated by the broken window.
    # This is a volume in front of the players, not a grade on the final image.
    mixmat,t,out=ntmat('Air   /   trailing dust')
    vec=node(t,'TexCoord',-1182,141).outputs['Generated']
    axis=node(t,'SeparateXYZ',-978,435,{0:vec})
    falloff=ramp(t,-749,446,[(0.,1.),(.135,.71),(.305,.279),(.56,.108),(.783,.151),(1.,.036)],axis.outputs['Z'],'EASE')
    cross=ramp(t,-699,181,[(0.,.42),(.38,.8),(.52,.92),(.671,.59),(.767,.14),(1.,.005)],axis.outputs['X'],'EASE')
    noise=tex(t,-672,-62,vec,3.48,6,.62)
    dens=op(t,'MULTIPLY',-458,361,falloff,cross)
    dens=op(t,'MULTIPLY',-281,201,noise,dens)
    dens=op(t,'MULTIPLY',-62,54,dens,.35)
    value=op(t,'MULTIPLY',117,-241,dens,.195)
    fogshader=node(t,'VolumePrincipled',290,119,{'Color':(.384,.611,.66,1),'Density':dens,'Anisotropy':.32,'Emission Strength':value,'Emission Color':(.325,.559,.712,1)})
    t.links.new(fogshader.outputs[0],out.inputs['Volume'])
    mist=Batch('Air   /   near haze',cfx)
    mist.box((0.,-2.02,1.976),(9.62,3.747,4.15),mixmat)
    mist_obj=mist.finish();mist_obj.display_type='WIRE';mist_obj.hide_select=True
if args.catch:
    path=args.catch.resolve();source='01   /   Interception'
    with bpy.data.libraries.load(str(path),link=True,relative=False) as (a,b):
        assert source in a.collections,a.collections
        b.collections=[source]
    for c in b.collections:
        s.collection.children.link(c)
        c.library.filepath=bpy.path.relpath(str(path),start=str(BASE))
# Small halation on the hot practicals and electrical discharge.
s.use_nodes=True
g=s.node_tree;g.nodes.clear()
raw=g.nodes.new('CompositorNodeRLayers');raw.location=(-340,40)
glare=g.nodes.new('CompositorNodeGlare');glare.glare_type='FOG_GLOW';glare.quality='HIGH';glare.location=(-70,40)
for k,v in [('Threshold',2.25),('Strength',1.14),('Size',.49),('Smoothness',.57)]:
    if k in glare.inputs:glare.inputs[k].default_value=v
fin=g.nodes.new('CompositorNodeComposite');fin.location=(300,40)
g.links.new(raw.outputs['Image'],glare.inputs['Image']);g.links.new(glare.outputs['Image'],fin.inputs['Image'])
s.frame_set(args.frame);bpy.context.view_layer.update()
s['About']='Rebuilt physical hall • geometry, procedural stone, cables and skyline only. No photographs or movie planes.'
s['Registration']='S55 : 2667 – 2701 / 37 mm / 36 mm / 3840 x 1608 / 24000 : 1001'
for scn in bpy.data.screens:
    for a in scn.areas:
        if a.type!='VIEW_3D':continue
        v=a.spaces.active;v.overlay.show_overlays=False;v.region_3d.view_perspective='CAMERA'
        v.shading.type='SOLID';v.shading.color_type='MATERIAL';v.shading.light='STUDIO';v.shading.show_cavity=True
        v.shading.cavity_type='WORLD';v.clip_end=440.
s.render.filepath='//Review/Breach-'
bpy.context.preferences.filepaths.save_version=0
setstats={'meshes':len(bpy.data.meshes),'vertices':sum(len(me.vertices) for me in bpy.data.meshes),'curves':len(bpy.data.curves),'materials':len(bpy.data.materials),'lights':len(bpy.data.lights),'images':[i.name for i in bpy.data.images if i.source=='FILE']}
print('SET',setstats,flush=True)
if not args.skip_save:
    name='Assembly' if args.catch else 'Breach'
    (BASE/'Review'/(name+'-audit.json')).write_text(json.dumps(setstats,indent=2))
    bpy.ops.wm.save_as_mainfile(filepath=str(BASE/(name+'.blend')),compress=True,relative_remap=False)
if args.preview:
    r.resolution_percentage=args.preview;cy.samples=args.samples
    r.filepath=str(BASE/args.out)
    bpy.ops.render.render(write_still=True)

