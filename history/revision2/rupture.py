"""Rupture / native miniature city, receiving hands and collapse dust.
Blender 4.5.9. Apply after anatomy, movement and tracks. Native imagery only:
no textures from disk, camera geometry, raster references, or screen surfaces.
The two city miniatures are conventional street plans with fixed parapets.
"""
from math import radians, pi, cos, sin, floor, sqrt, exp
from random import Random
import bpy
import numpy as np
from mathutils import Vector as V, Matrix, Quaternion, Euler
import atrium as A
import anatomy_spider as S
import movement as M
import metro
import tracks

VERSION='Rupture 2.4'
TAG='_rupture_21'
O=V((0.,0.,0.));X,Y,Z=A.X,A.Y,A.Z
R=Random(87421)
U=R.uniform
C=R.choice
I=R.randint
clamp=A.clamp
norm=S.label


def sample(p):
    return [round(float(u),5) for u in p]


def label(name):
    return 'R3  •  '+name


def query(sc,number):
    return next((o for o in sc.objects if o.instance_type=='COLLECTION' and o.instance_collection and
                 norm(o.name).startswith(str(number)+' / ')),None)


def camera(sc,j):
    return next((o for o in sc.objects if o.type=='CAMERA' and norm(o.name).startswith(str(j)+' / ')),None)


def at(sc,f):
    sc.frame_set(f)
    bpy.context.view_layer.update()


def linear(data,paths):
    ad=data.animation_data
    if not ad or not ad.action:return
    for fc in ad.action.fcurves:
        if fc.data_path not in paths:continue
        for pt in fc.keyframe_points:
            pt.interpolation='LINEAR'
        fc.update()


def turn_on(ob,start,end):
    for f,off in [(start-1,True),(start,False),(end+1,True)]:
        ob.hide_render=off;ob.hide_viewport=off
        for k in ('hide_render','hide_viewport'):
            ob.keyframe_insert(data_path=k,frame=f)
    A.constant(ob)
    return ob


def shape(o,*rows):
    for f,p,a in rows:
        o.location=V(p);o.scale=a if isinstance(a,(list,tuple,V)) else (a,a,a)
        o.keyframe_insert(data_path='location',frame=f)
        o.keyframe_insert(data_path='scale',frame=f)
    linear(o,('scale','location'))


def tone(m,c,caption):
    if not m or not m.use_nodes:return
    g=m.node_tree
    bs=next((n for n in g.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not bs:return
    link=bs.inputs['Base Color']
    if link.is_linked:
        old=link.links[0].from_socket
        u=S.Nodes(g)
        v=u.mix(1.,old,(*c,1.),caption,'MULTIPLY')
        u.put(bs,'Base Color',v)
        v.node.location=bs.location+V((-178.,608.))
    else:
        a=link.default_value
        link.default_value=tuple(x*y for x,y in zip(c,a[:3]))+(1.,)
    return bs


def city_skin(title,base,j,k):
    """Substitute a varied recessed mullion and blind pattern in the shared metro
    shader. Coordinates are object-space metres on each physical block. A skyline in
    the distance is slightly less contrasty; roof faces have no window pattern."""
    m=metro.shader(title,base)
    g=m.node_tree
    u=S.Nodes(g)
    geo=next(n for n in g.nodes if n.bl_idname=='ShaderNodeNewGeometry')
    # Use the same XYZ frame across every building of one city.
    co=u.node('TexCoord','True local metres').outputs['Object']
    for edge in list(geo.outputs['Position'].links):g.links.new(co,edge.to_socket)
    sep=u.node('SeparateXYZ','Building axes')
    u.put(sep,0,co)
    x,y,z=sep.outputs[0],sep.outputs[1],sep.outputs[2]
    pitch=(3.12+.18*(k%4))*(1. if j==38 else .91)
    width=(1.48+.27*(k%5))*(1. if j==38 else 1.09)
    bay=u.mul(u.add(x,y),1./width)
    storey=u.mul(z,1./pitch)
    def frac(a):
        return u.scalar('FRACT',a)
    def window(a,left,right):
        return u.mul(u.scalar('GREATER_THAN',a,left),u.scalar('LESS_THAN',a,right))
    gx=frac(bay)
    gz=frac(storey)
    broad=u.mul(window(gx,.056,.892),window(gz,.103,.815))
    strip=u.mul(window(gx,.119,.921),window(gz,.196,.886))
    normal=u.node('SeparateXYZ','Elevation versus roof')
    u.put(normal,0,geo.outputs['Normal'])
    vertical=u.scalar('LESS_THAN',u.scalar('ABSOLUTE',normal.outputs[2]),.614)
    pane=u.mul(vertical,broad if k%2==0 else strip)
    riser=u.mul(u.mul(vertical,window(gx,.51,.56)),window(gz,.109,.872))
    cells=u.node('CombineXYZ','Tenancy')
    for idx,p in enumerate((x,y,z)):
        step=(1./width,1./width,1./pitch)[idx]
        u.put(cells,idx,u.scalar('FLOOR',u.mul(p,step)))
    seed=u.node('TexWhiteNoise','Independent window tenants')
    seed.noise_dimensions='3D';u.put(seed,'Vector',cells.outputs[0])
    decision=seed.outputs['Value']
    v=u.noise(co,.058,2.47,'Moving sky on different aspects')
    var=u.smooth(v,.317,.63,.61,1.38,'City groups')
    pane_c=u.mix(u.smooth(decision,.488,.717),(.018,.043,.069,1.),(.227,.342,.426,1.),'Reflected cloud')
    lit=u.scalar('GREATER_THAN',decision,.944 if j==38 else .922)
    glass=u.mix(lit,pane_c,(.807,.763,.636,1.),'Lit office')
    facade=u.mix(pane,(*base,1.),glass,'Fenestration')
    facade=u.mix(riser,facade,(.187,.199,.207,1.),'Aluminium edge')
    street=u.mix(1.,facade,var,'Passing cloud','MULTIPLY')
    bs=next(n for n in g.nodes if n.type=='BSDF_PRINCIPLED')
    if j==38:
        nt=u.node('VectorTransform','Sunward elevation')
        nt.vector_type='NORMAL';nt.convert_from='WORLD';nt.convert_to='OBJECT'
        u.put(nt,0,geo.outputs['Normal'])
        nrm=u.node('SeparateXYZ','Orientation');u.put(nrm,0,nt.outputs[0])
        edge=u.scalar('ABSOLUTE',nrm.outputs[0])
        level=u.smooth(edge,.23,.657,.823,1.82,'West light')
        bands=u.smooth(u.scalar('SINE',u.mul(bay,.849)),-.732,.84,.627,1.44,'Glass ribbons')
        street=u.mix(1.,street,u.mul(level,bands),'Sun strip','MULTIPLY')
    u.put(bs,'Base Color',street)
    u.put(bs,'Metallic',u.mul(pane,.384))
    u.put(bs,'Roughness',u.smooth(pane,.01,.89,.703,.344,'Dry mortar to glazing'))
    # Small entablature and sill relief. No projected displacement.
    bump=u.node('Bump','Recessed offices')
    u.put(bump,'Height',u.sub(1.,pane))
    u.put(bump,'Distance',.069 if j==38 else .046)
    u.put(bump,'Strength',.239)
    u.put(bs,'Normal',bump.outputs[0])
    u.put(bs,'Emission Color',street)
    # Daylit venetians, brighter in upper sky breaks.
    ambient=u.smooth(v,.261,.732,.296 if j==38 else .073,.837 if j==38 else .283,'Window bounce')
    u.put(bs,'Emission Strength',u.add(ambient,u.mul(u.mul(lit,pane),.586)))
    mix=next(n for n in g.nodes if n.type=='MIX_SHADER')
    mist=mix.inputs[0].links[0].from_node
    if mist.type=='MAP_RANGE':
        for i,a in enumerate((237.,851.,.007,.441) if j==38 else (455.,2491.,.015,.832),1):
            mist.inputs[i].default_value=a
    haze=next(n for n in g.nodes if n.type=='EMISSION')
    haze.inputs['Color'].default_value=(.59,.66,.722,1.) if j==38 else (.154,.254,.376,1.)
    haze.inputs['Strength'].default_value=.883 if j==38 else .72
    S.wipe_disconnected(g)
    u.finish(next(n for n in g.nodes if n.type=='OUTPUT_MATERIAL'))
    return m


def street_skin(title,col,kind='leaf',shade=1.):
    m=metro.shader(title,col,kind)
    g=m.node_tree
    for n in g.nodes:
        if n.type=='MAP_RANGE':
            for i,v in enumerate((114.,764.,.046,.448),1):n.inputs[i].default_value=v
        if n.type=='EMISSION':
            n.inputs['Color'].default_value=(.116,.181,.258,1.)
            n.inputs['Strength'].default_value=.595*shade
    return m


class Block(metro.Streets):
    """Indexed solids in the street coordinate system, grouped by trade."""
    def emit(self,title,basis,origin,report):
        if not self.v:return
        me=bpy.data.meshes.new(label(title))
        me.from_pydata(self.v,[],self.f)
        for m in self.mats:me.materials.append(m)
        me.polygons.foreach_set('material_index',np.asarray(self.c,dtype='i'))
        me.update()
        ob=bpy.data.objects.new(me.name,me)
        self.parent.objects.link(ob)
        ob.location=origin
        ob.rotation_mode='QUATERNION';ob.rotation_quaternion=basis.to_quaternion()
        report['district_vertices']+=len(me.vertices)
        report['district_faces']+=len(me.polygons)
        self.v=[];self.f=[];self.c=[]
        return ob

    def spire(self,x,y,h,r,rise,m,sides=7):
        n=len(self.v)
        for k in range(sides):
            q=2.*pi*k/sides
            self.v.append((x+r*cos(q),y+r*sin(q),h))
        self.v.append((x,y,h+rise))
        for k in range(sides):
            self.f.append((n+k,n+(k+1)%sides,n+sides))
        self.c.extend([m]*sides)

    def tank(self,x,y,h,rise,r,m):
        n=len(self.v)
        for z in (h,h+rise):
            for k in range(9):
                q=2.*pi*k/9.
                self.v.append((x+r*cos(q),y+r*sin(q),z))
        for k in range(9):
            a,b=n+k,n+(k+1)%9
            self.f.append((a,b,b+9,a+9));self.c.append(m)
        self.spire(x,y,h+rise,r*1.031,r*.721,11,9)


def crown(b,x,y,z,w,d,k,detail):
    # Mechanical penthouses, fencing and maintenance access.
    b.box(x,y,z,w+.31,d+.29,.431,9)
    if detail<1:return
    b.box(x,y,z+.185,w-.44,d-.61,.146,10)
    for e in (-1.,1.):
        b.box(x+e*(w*.5-.077),y,z+.497,.206,d,.719,8)
        b.box(x,y+e*(d*.5-.065),z+.391,w-.23,.199,.605,8)
    a=U(-.204,.192)*w
    c=U(.142,.331)*d
    gap=U(1.32,3.27)
    b.box(x+a,y+c,z+gap*.5,.39*w,.248*d,gap,k)
    b.box(x+a,y+c,z+gap,.39*w+.21,.248*d+.38,.183,9)
    if detail<2:return
    for j in range(I(2,6)):
        sx,sy=x+U(-.391,.389)*w,y+U(-.384,.0)*d
        h=U(.479,1.73)
        b.box(sx,sy,z+h*.5,w*U(.116,.194),d*U(.078,.141),h,C((9,9,11)))
        if j%2==1:b.box(sx,sy,z+h,.87,.871,.248,12)
    if R.random()<.15:
        r=U(.775,1.541)
        u=x-.28*w
        for dx in (-.4,.4):
            b.box(u+dx*r,y,z+.719,.121,.127,1.6,12)
        b.tank(u,y,z+1.337,2.61,r,13)
    if R.random()<.206:
        b.box(x+a,y+c,z+gap+1.78,.123,.131,4.29,11)
        for v in (1.74,2.61,3.22):b.box(x+a,y+c,z+gap+v,1.46,.067,.054,11)


def highrise(b,x,y,w,d,h,ground,k,detail):
    z=h+ground
    typ=I(0,8)
    if h>82. and (typ<=3 or h>137.):
        bottom=h*U(.521,.852)
        b.box(x,y,ground+bottom*.5,w,d,bottom,k)
        b.box(x,y,ground+bottom,w+.46,d+.354,1.11,8)
        h-=bottom
        w*=U(.572,.86);d*=U(.677,.902)
        b.box(x,y,z-h*.5,w,d,h,k)
        if h>33. and typ==3:
            b.box(x,y,z+2.39,w*.782,d*.844,4.82,k)
            b.box(x,y,z+5.76,w*.551,d*.546,2.26,9)
            b.spire(x,y,z+6.762,min(w,d)*.206,8.128,8)
            b.box(x,y,z+13.,.23,.227,11.7,8)
            return
    else:
        b.box(x,y,ground+h*.5,w,d,h,k)
    if detail>1:
        # Real pilasters over the visible elevation and offset ledges.
        if typ in (1,2,3,5,6):
            steps=(3 if typ==1 else 5)
            for i in range(steps+1):
                bx=x+(i/steps-.5)*(w-.26)
                b.box(bx,y-d*.5,z-h*.5,.252,.441,h+.28,8 if k not in (0,1) else 11)
        if typ in (0,3,6,8):
            for u in (.173,.43,.702,.953):
                b.box(x,y,z-h*u,w+.361,d+.274,.526,9 if typ==6 else 8)
    crown(b,x,y,z,w,d,k,detail)


def park(parent,origin,basis,ground,rep):
    """A real, asymmetric patch of tree canopies alongside the avenue."""
    colors=[(.019,.046,.032),(.033,.061,.04),(.069,.073,.04),(.163,.079,.04),
            (.269,.109,.043),(.19,.191,.061),(.128,.037,.016)]
    leaves=[street_skin('Fall • '+str(i),c,shade=.54) for i,c in enumerate(colors)]
    b=Block(parent,leaves)
    gen=np.random.default_rng(2029)
    u=(1.+sqrt(5.))*.5
    lobes=np.array([(-1,u,0),(1,u,0),(-1,-u,0),(1,-u,0),(0,-1,u),(0,1,u),(0,-1,-u),
                    (0,1,-u),(u,0,-1),(u,0,1),(-u,0,-1),(-u,0,1)],'f')/sqrt(1.+u*u)
    tri=np.array([(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),
                  (11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),
                  (3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)],'i')
    pos=[]
    for _ in range(2671):
        x=U(-251.,-126.);y=U(249.,521.)
        path=x+192.+11.*sin(y*.061)
        if abs(path)<1.79 or abs(y-342.+18.*sin(x*.031))<1.47:continue
        if ((x+182.)/26.)**2+((y-393.)/36.)**2<1.:continue
        pos.append((x,y,ground+U(2.11,5.316)))
    pos=np.asarray(pos,'f')
    for idx in range(2):
        rand=gen.uniform(1.36,3.151,(len(pos),1,1))
        centers=pos+gen.normal(0.,.711,pos.shape)
        xyz=centers[:,None,:]+lobes[None,:,:]*rand*gen.uniform(.717,1.282,(len(pos),12,1))
        faces=tri[None,:,:]+np.arange(len(pos))[:,None,None]*12+len(b.v)
        k=2.281+1.38*np.sin(centers[:,1]*.061)+1.23*np.cos(centers[:,0]*.128)
        choices=np.clip(k+gen.normal(0.,1.119,len(pos)),0.,6.9).astype('i')
        b.v.extend(xyz.reshape(-1,3).tolist())
        b.f.extend(faces.reshape(-1,3).tolist())
        b.c.extend(np.repeat(choices,20).tolist())
    b.emit('West park • loam, linden and maple',basis,origin,rep)
    rep['tree_crowns']=int(len(pos)*2)


def district(sc,parent,j,rep):
    close=j==38
    view=A.Survey(sc,1912 if close else 2161)
    old=[]
    for o in parent.objects:
        if o.type=='MESH' and norm(o.name).startswith('hudson / '):
            o.hide_render=True;o.hide_viewport=True
            old.append(o.name)
    rep['retired_miniatures']=old
    cam=camera(sc,j)
    if cam:cam.data.clip_end=max(cam.data.clip_end,1760. if close else 3961.)
    origin=V((view.origin.x,view.origin.y,0.))
    forward=view.R@(-Z)
    forward.z=0.;forward.normalize()
    # A city grid in real horizontal space, slightly askew to the surveying axis.
    forward=Quaternion(Z,radians(2.477 if close else 3.7))@forward
    basis=Matrix((forward.cross(Z),forward,Z)).transposed()
    rep['boulevard']={'forward':sample(forward),'origin':sample(origin)}
    ground=-326. if close else -128.
    wall=[(.398,.381,.335),(.231,.269,.291),(.373,.391,.39),(.546,.53,.469),
          (.257,.223,.194),(.368,.29,.254),(.156,.184,.207),(.159,.233,.284)]
    facades=[city_skin(str(j)+' • office '+str(i+1),c,j,i) for i,c in enumerate(wall)]
    surf=[(.414,.427,.432),(.322,.322,.297),(.098,.121,.133),(.289,.301,.317),
          (.041,.052,.061),(.167,.119,.087),(.242,.261,.286),(.049,.059,.064),
          (.309,.304,.292),(.212,.137,.067),(.087,.092,.051),(.033,.061,.084)]
    dims=[street_skin('Stone • '+str(i),c,'lake' if i==19 else 'leaf',.849)
          for i,c in enumerate(surf,8)]
    mats=facades+dims
    # For the remote city, maintain the blue aerial perspective of the same physical
    # ground plane. Near detail remains opaque even when the camera points downward.
    if not close:
        for m in dims:
            for n in m.node_tree.nodes:
                if n.type=='MAP_RANGE':
                    for k,v in enumerate((671.,2670.,.03,.796),1):n.inputs[k].default_value=v
                if n.type=='EMISSION':
                    n.inputs['Color'].default_value=(.153,.248,.36,1.)
                    n.inputs['Strength'].default_value=.716
    b=Block(parent,mats)
    streets=Block(parent,mats)
    rows,step,span=(26,41.4,45.4) if close else (43,61.,72.)
    road=6.3 if close else 10.67
    far=rows*step
    streets.box(0.,far*.5,ground-.63,far*1.932,far+95.,1.26,15)
    count=0;cars=0
    for row in range(2,rows+1):
        y=row*step
        half=min(20,int(y*(.684 if close else .361)/span)+3)
        for i in range(-half,half+1):
            x=i*span
            if not close and i>2+half*.31:continue
            if close and -262.<x<-112. and 231.<y<538.:
                streets.box(x,y,ground+.19,span+.12,step+.12,.39,18)
                continue
            # Avenue, granite curbs and the break between blocks.
            sidewalk=road+U(-.731,1.239)
            W=span-sidewalk
            D=step-road
            streets.box(x,y,ground+.114,W,D,.331,16)
            if close or y<1840.:
                streets.box(x-.5*span,y,ground+.092,.127,step-2.,.064,16)
                for _ in range(I(1,6)):
                    u=C((-1,1))
                    streets.box(x-.5*span+1.131*u,y+U(-.427,.423)*step,ground+.642,
                                1.497,3.641,1.241,C((9,12,13,14,16,17)))
                    cars+=1
            # Subdivide into narrow and wide lots. In the distance merge some plots.
            nx=2 if R.random()>.186 else 3
            ny=1 if R.random()<.285 else 2
            if not close and y>2161.:
                ny=1 if R.random()<.721 else 2
            for a in range(nx):
                for c in range(ny):
                    w=(W-1.816)/nx;d=(D-1.956)/ny
                    xx=x+w*(a+.5-nx*.5)+U(-.518,.518)
                    yy=y+d*(c+.5-ny*.5)+U(-.432,.462)
                    w*=U(.767,.974);d*=U(.671,.986)
                    h=U(29.,157.) if close else U(23.,81.)
                    if R.random()<(.248 if close else .117):
                        h+=U(21.,101.) if close else U(17.,71.)
                    if close:
                        h*=.72+.26*cos(i*.719-row*.433)**2
                        if -227.<xx<-47. and yy<259.:h*=.756
                        if 337.<yy<616. and -.229*yy<xx<.29*yy:h*=1.184
                    else:
                        h*=.558+.359*cos(i*.471+.512*row)**2
                        if i in (-2,-3) and 1014.<y<1647.:h+=U(12.,39.)
                        if y<745.:h*=.607
                        h=h*.743+42. if y>2112. else h*.962
                    h=min(h,248. if close else 103.)
                    if h<=5.:continue
                    detail=(2 if 151.<y<718. else 1) if close else (2 if y<1331. else 1 if y<2024. else 0)
                    highrise(b,xx,yy,w,d,h,ground,C((0,0,1,2,2,3,3,4,5,6,7)),detail)
                    count+=1
            if len(b.v)>78000:
                b.emit('Downtown • terraces through row '+str(row),basis,origin,rep)
    if close:
        streets.box(-181.,393.,ground+.337,56.,63.,.29,19)
        park(parent,origin,basis,ground,rep)
    else:
        # A few stepped art-deco crowns at the nearer end of the avenue.
        for x,y,h,w in [(-215.,1335.,129.,24.),(-197.,1452.,118.,18.),(-155.,1141.,114.,20.),
                        (-72.,1192.,138.,25.),(-49.,1041.,129.,26.),(-34.,1117.,94.,24.)]:
            h*=.683
            lower=h*.624
            b.box(x,y,ground+lower*.5,w*1.46,w*1.14,lower,1)
            s=ground+lower
            for k in range(5):
                v=w*(.471+.127*(4-k))
                height=(h-lower)*(.345 if k<2 else .107)
                b.box(x,y,s+height*.5,v,v,height,3 if k in (0,2) else 2)
                for sign in (-1,1):
                    b.box(x+sign*.391*v,y-.512*v,s+height*.5,v*.037,v*.051,height,8)
                b.box(x,y,s+height,v+.55,v+.55,.791,9)
                s+=height
            b.spire(x,y,s,w*.204,7.61,8)
            b.box(x,y,s+8.37,.31,.315,19.,9)
        # Seven terraces of towers and row housing on the distant upland.
        for strip in range(7):
            y=2677.+strip*103.
            base=-91.+strip*10.6
            x=-.407*y
            while x<.20*y:
                width=U(12.,32.)
                roof=base+U(6.,23.7)+5.61*sin(x*.013)
                h=roof-ground
                b.box(x,y+U(-26.,26.),ground+.5*h,width+2.,73.,h,C((1,2,5,6,7)))
                x+=width
                count+=1
    b.emit('Downtown • skyline and lift plant',basis,origin,rep)
    streets.emit('Criss-cross • traffic and stone curbs',basis,origin,rep)
    rep.update(highrises=count,street_traffic=cars,street_m=ground)


def sky(sc,rep):
    # Rebalance the existing physical cloud layers, not the environment placement.
    world=sc.world
    if not world or not world.use_nodes:return
    changed=[]
    for n in world.node_tree.nodes:
        if n.type=='VECT_MATH' and n.operation=='MULTIPLY' and not n.inputs[1].is_linked:
            vv=n.inputs[1].default_value
            if vv[2]>8. and vv[0]>1.9:
                n.inputs[1].default_value=(1.524,1.61,6.994)
                changed.append(n.name)
        if n.type=='TEX_NOISE':
            n.inputs['Detail'].default_value=5.387
            n.inputs['Roughness'].default_value=.584
        if n.type=='MIX_RGB' and n.blend_type=='MIX' and not n.inputs[0].is_linked:
            n.inputs[0].default_value=.214
        if n.type=='MIX_RGB' and n.blend_type=='MULTIPLY' and not n.inputs[0].is_linked:
            n.inputs[0].default_value=.746
        if n.type=='VALTORGB':
            stops=n.color_ramp.elements
            if len(stops)==7:
                for e in stops:
                    old=e.color
                    e.color=tuple(v*.77+.105 for v in old[:3])+(1.,)
            if len(stops)==9:
                for e in stops:
                    r,g,b,_=e.color
                    e.color=(.718*r,.794*g,.841*b,1.)
    rep['weather_controls']=changed


# ----- Climbing unit: load and counter-load in the same metric space -----

def bind_landmark(p,bone,v):
    base=p.r.rest[bone].translation
    return p.at(bone)+p.rot(bone)@(V(v)-base)*p.r.scale


def claw(h,sd,goal,distal,normal,weight,effort,pole,target_y):
    """Press knuckles into the fractured lip without pushing an entire palm
    through the surface. Use the measured rest lengths of all 3 finger joints."""
    suffix=M.suf(sd)
    hand='Hand'+suffix
    curls=(.293+.159*effort,.325+.171*effort,.374+.167*effort,
           .418+.137*effort,.412+.141*effort)
    # Full-load pose first; inverse the achievability displacement at the ledge.
    prior={b:h.local(b).copy() for b in (('UpperArm'+suffix,'Forearm'+suffix,hand)+
        tuple(k for k in h.r.rest if k.startswith(('Thumb.','Index.','Middle.','Ring.','Little.')) and
              k.endswith(suffix)))}
    def solve(pos):
        h.ik(sd,False,pos,pole,rebuild=True)
        h.wrist(sd,V(distal),V(normal))
        h.fingers(sd,curls,4.8-2.1*effort)
    solve(goal)
    keys=[k for k in prior if k.startswith(('Index.','Middle.','Ring.','Little.'))]
    # The support surface is outside the undamaged white stone, near y=-.10.
    if keys:
        gap=target_y-max(h.end(k).y for k in keys)
        goal+=Y*clamp(gap,-.076,.091)
        solve(goal)
    if weight<1.:
        after={b:h.local(b).copy() for b in prior}
        for b in after:h.setq(b,prior[b].slerp(after[b],M.sat(weight)))
    return h.at(hand),max(h.end(k).y for k in keys) if keys else None


def weight_on_wall(f,h,j,rep):
    # The right-hand ledge stays fixed. The left scapula and the pelvis sink
    # independently, in force response to the carrier and to a tearing sill.
    if j==38:
        rider=M.ease(f,1901,1908)
        recoil=M.beat(f,1903,1907,1907,1914)
        h.move(V((-.011,-.015,-.009-.038*recoil)))
        q=h.rot('Head')
        h.rotate('Head',q@M.R(-6.*rider,7.4+8.6*rider,4.-7.*rider))
        # Carry the elbow past the camera-right edge, like a hand clinging to
        # the building beyond the aperture, not fingers reaching for the lens.
        h.ik(1,False,V((-1.029,-.181,2.527)),V((-1.387,-.765,2.244)),.9,rebuild=True)
        h.wrist(1,V((-.861,.392,.304)),V((-.149,-.985,.073)),.871)
        h.fingers(1,(.217,.334,.382,.428,.514),3.762,.846)
        return 1.
    release=M.ease(f,2108,2115)
    load=1.-release
    if load<.00001:return 0.
    effort=M.rail(f,[(2028,.469),(2036,.733),(2041,.353),(2046,.871),
                     (2051,.614),(2057,.947),(2066,.678),(2072,.858),(2080,.987),
                     (2088,.66),(2098,.851),(2104,.731),(2109,1.),(2116,.0)])[0]
    slip=M.beat(f,2099,2107,2110,2116)
    shove=M.beat(f,2047,2056,2058,2064)
    hanging=1. if j==43 else .272
    pull=-.067-.067*effort-.039*slip
    shift=V((.054*sin(.219*f),-.063-.108*effort,pull))*hanging
    h.move(shift*load)
    h.rotate('Pelvis',h.rot('Pelvis')@M.R(-3.6*hanging,2.37*effort,3.1*slip),load)
    h.rotate('Spine',h.rot('Spine')@M.R(2.8,6.7*hanging+2.7*effort,1.75*effort),load)
    h.rotate('Chest',h.rot('Chest')@M.R(-.94,2.6*hanging-.76*shove,-3.37*effort),load)
    head_turn=M.rail(f,[(2028,-9.,-1.),(2035,-12.,-5.),(2042,-2.,9.),
                      (2048,-5.,4.),(2053,-7.,-8.),(2057,-14.,-21.),
                      (2061,-10.,-8.),(2066,-6.,-2.),(2074,-7.,-9.),
                      (2090,1.,2.),(2100,-8.,-11.),(2110,-15.,-15.),(2116,0.,0.)])
    h.rotate('Head',h.rot('Head')@M.R(head_turn[0],head_turn[1],3.6*shove),load)
    # The heavy arm carries the view on 42; the fist stays attached to the ashlar
    # through 43 until the last failing block, then hands open on the old ballistic path.
    z=1.984 if j==42 else 1.986
    near,y0=claw(h,-1,V((.79,-.236,z-.034*slip)),(.943,.168,.281),(.029,-1.,.17),
                 load,effort,V((1.195,-.831,1.584-.143*effort)),-.132)
    far,y1=claw(h,1,V((-.666,-.218,2.321)),(-.363,.171,.916),(-.091,-.98,.153),
                load,effort,V((-1.217,-.65,1.774-.162*effort)),-.124)
    if f in (2028,2058,2072,2100,2106):
        rep.setdefault('knuckles',[]).append([f,sample(near),sample(far),round(y0,4) if y0 is not None else None,round(y1,4) if y1 is not None else None])
    for sd in (-1,1):
        lead=sd<0
        suffix=M.suf(sd)
        heel=V((.747,-.368,.802)) if lead else V((-.236,-.261,.393))
        # A boot tears free as the hip drops. The other shoe stays on the lip.
        lose=.42*M.beat(f,2075,2084,2086,2098) if not lead else .0
        heel+=V((-.124,-.467,-.262))*lose
        pole=h.at('Thigh'+suffix)+V((.931 if lead else -.746,1.213,.536 if lead else -.053))
        h.ik(sd,True,heel,pole,load*.923,rebuild=True,keep_tip=True)
        axis=h.end('Foot'+suffix)-h.at('Foot'+suffix)
        tangent=V((.074 if lead else -.123,.643-.274*lose,-.787-.192*lose))
        h.rotate('Foot'+suffix,M.align(axis,tangent)@h.rot('Foot'+suffix),load*.77)
    return load


def seating(f,j,s,h,c,prior,load):
    spring=M.ease(f,1899,1907)
    hold=load*spring
    if hold<.0001:return
    # Lower leg goes around the deltoid; neither boot is hovering outside the back.
    b=M.beat(f,2050,2057,2059,2066)
    if j==38:
        s.move(V((.061,-.037,-.032))*hold)
        s.rotate('Head',s.rot('Head')@M.R(7.,-6.,-4.7),hold)
    else:
        follow=M.limit(h.at('Chest')-prior,.134)
        s.move((follow*.719+V((.014,.026+.054*b,.025+.057*b)))*hold)
        s.rotate('Spine',s.rot('Spine')@M.R(2.1,1.97,-1.26),hold)
        s.rotate('Head',s.rot('Head')@M.R(3.62,-4.39+7.*b,-7.1*b),hold)
    for sd in (-1,1):
        n=M.suf(sd)
        front=sd<0
        knee=s.at('Thigh'+n)+V((.478 if front else -.471,-.027,.347 if front else .231))
        heel=bind_landmark(h,'Spine',(.348 if front else -.276,.318,1.721 if front else 1.799))
        if j==42 and front:
            heel+=V((.039,-.083,-.094))*(1.-M.ease(f,2038,2044))
        s.ik(sd,True,heel,knee,.894*hold,rebuild=True,keep_tip=True)
        toe=s.end('Foot'+n)-s.at('Foot'+n)
        tgt=V((.129 if front else -.123,.892,-.217 if front else -.617))
        s.rotate('Foot'+n,M.align(toe,tgt)@s.rot('Foot'+n),.827*hold)
    # Pressure pad on the far shoulder. Use the opposing hand as the support.
    palm=bind_landmark(h,'Chest',(-.202,.244,2.285))
    wrist=palm+V((-.014,-.083,.098))
    elbow=s.at('UpperArm.L')+V((-.316,.057,-.256))
    if j==38:
        # Opening lunge; seat the wrist only once it reaches the shoulder.
        wrist+=V((-.286,.138,.046))*(1.-M.ease(f,1910,1921))
    s.ik(1,False,wrist,elbow,(.807 if j!=38 else .69)*hold,rebuild=True)
    s.wrist(1,V((.018,.747,-.629)),V((-.119,-.541,.847)),.931*hold)
    s.fingers(1,(.311,.377,.463,.527,.426),4.217,.893*hold)
    # The heavy glove must follow Hand.R; turning a socket alone would detach it.
    q=c.q
    if j==38:
        wrist=s.at('Hand.R')
        eye=c.uv(wrist)
        u,v=M.rail(f,[(1901,316.,109.),(1905,303.,188.),(1909,277.,172.),
                      (1912,291.,178.),(1917,301.,216.),(1923,318.,219.)])
        if eye is not None:
            wrist+=M.limit(c.back(u-eye.x,v-eye.y,eye.z),.157)*.818
        s.ik(-1,False,wrist,s.at('Forearm.R')+q@V((-.034,.066,.061)),hold,rebuild=True)
        d=M.unit(q@V((.971,-.217,-.315)))
        dorsal=M.unit(q@V((.114,.663,.712)))
        s.wrist(-1,d,dorsal,.786*hold)
    elif j==42:
        wrist=s.at('Hand.R')
        p=bind_landmark(h,'Chest',(.329,.268,2.216))
        wrist=wrist.lerp(p+q@V((-.154,.051,.071)),.258*(1.-b))
        pole=s.at('Forearm.R')+q@V((-.063,-.062,.042))
        s.ik(-1,False,wrist,pole,.851*hold,rebuild=True)
        s.wrist(-1,q@V((.882,-.351-.171*b,-.344)),q@V((.142,.527,.839)),.727*hold)
    else:
        p=bind_landmark(h,'Chest',(.185,.258,2.312))
        wrist=p+V((.061,-.109,.098))
        pole=s.at('UpperArm.R')+V((.43,-.21,-.239))
        s.ik(-1,False,wrist,pole,hold*.867,rebuild=True)
        s.wrist(-1,V((-.178,.718,-.738)),V((.412,-.563,.318)),.864*hold)
    s.fingers(-1,(.919,.938,.949,.968,.764),3.772,hold*.779)


def carrier(h):
    return {'hand':h.end('Hand.R'),'back':bind_landmark(h,'Chest',(0.,.277,2.224)),
            'spine':bind_landmark(h,'Chest',(.456,.128,1.958)),
            'ankle':h.at('Foot.R'),'hip':h.at('Pelvis')}


def web_load(stages,book,rep,j,anchors):
    seq=('spine','back','spine') if j==38 else ('hand','back','ankle','hip','spine','spine','ankle')
    scale=2 if j==38 else 3
    first=min(book);last=max(book)
    count=0
    for ob in stages[j].objects:
        if ob.type!='CURVE' or not norm(ob.name).startswith('tension / '):continue
        cr=ob.data
        try:
            band=int(ob.name.rsplit('–',1)[1].split('.')[0].strip())
            key=seq[band//scale]
        except (IndexError,ValueError):continue
        if len(cr.splines)!=1:continue
        spline=cr.splines[0]
        if spline.type!='POLY':continue
        bank=M.Tracks(cr,first,last,set())
        if not bank.ok:continue
        points=spline.points
        paths=[p.path_from_id('co') for p in points]
        offset=O
        if band in anchors:
            tail=bank.read(paths[-1],1912,points[-1].co)
            offset=anchors[band]-V(tail[:3])
        # Tracks.commit guards holes with original values. Write every frame,
        # including the interleaved ones absent from the authored POLY splines.
        for f in range(first,last+1):
            start,end=book[f]
            drift=end[key]-start[key]
            if key=='hip':drift=drift*.851
            elif key=='hand':drift=drift*.739
            for ix,p in enumerate(points):
                t=ix/max(1,len(points)-1)
                data=bank.read(paths[ix],f,p.co)
                d=drift*(1.-t)+Z*(.0017*sin(3.*pi*t+.577*f+float(band))*sin(pi*t))
                pt=V(data[:3])+d+t*offset
                bank.push(paths[ix],f,(*pt,data[3]),p.co)
        cr.bevel_depth*=.84 if j!=38 else .837
        count+=bank.commit()
    rep['filament_parameters']+=count


def performance(sc,ctx,stages,rep):
    cuts={q.frame for q in sc.timeline_markers if q.camera}
    banks={}
    first,last=ctx['start'],ctx['end']
    def bank(o):
        if o not in banks:banks[o]=M.Tracks(o,first,last,cuts)
        return banks[o]
    cast=M.find_cast(sc,bank,rep)
    if 0 not in cast or 1 not in cast:
        rep['warnings'].append('No independent pair of FK armatures; old actor tracks retained.')
        return
    for j,(lo,hi) in ({38:(1895,1923)} if first==1895 else {42:(2028,2066),43:(2067,2123)}).items():
        cam=camera(sc,j)
        book={};anchors={}
        if cam is None:
            rep['warnings'].append('No taking camera for '+str(j));continue
        for f in range(lo,hi+1):
            c=M.Camera(cam,bank(cam),bank(cam.data),f)
            sp,hu=cast[0].pose(f),cast[1].pose(f)
            prior=hu.at('Chest')
            start=carrier(hu)
            load=weight_on_wall(f,hu,j,rep)
            seating(f,j,sp,hu,c,prior,load)
            book[f]=(start,carrier(hu))
            if c.usable:
                if j==38:
                    c.write(l=c.l*.983)
                    c.d.push('shift_x',f,(c.sx-.027,),(cam.data.shift_x,))
                    cam.data.dof.aperture_fstop=3.144
                    if f==1912:
                        # Fixed physical rigging marks on the two opposing wings;
                        # measured once at the catch, not tied to the moving lens.
                        for band,(u,v,z) in enumerate(((1086,-81,2.16),(1091,-53,2.183),
                            (1134,-88,2.821),(1123,-40,2.832),(-139,532,1.869),(-141,576,1.891))):
                            vx=(u-480.+960.*(c.sx-.027))*c.width/(960.*c.l)
                            vy=(200.5-v+960.*c.sy)*c.width/(960.*c.l)
                            anchors[band]=c.p+c.q@V((vx*z,vy*z,-z))
                    a,b=c.uv(hu.skull()),c.uv(sp.skull())
                    if a is not None and b is not None:
                        d=clamp(.717*a.z+.283*b.z-.048,2.03,3.04)
                        c.d.push('dof.focus_distance',f,(d,),(cam.data.dof.focus_distance,))
                elif j==42:
                    # Keep both figures nearly in the same depth envelope. A little
                    # breathing room over the cowl during the loaded recoil.
                    cam.data.dof.use_dof=True;cam.data.dof.aperture_fstop=7.1
                    c.write(l=c.l*.979)
                    a,b=c.uv(hu.skull()),c.uv(sp.skull())
                    if a is not None and b is not None:
                        d=clamp(.651*a.z+.349*b.z-.067,2.45,4.41)
                        c.d.push('dof.focus_distance',f,(d,),(cam.data.dof.focus_distance,))
                else:
                    c.write(l=c.l*1.021)
            if f in (1895,1906,1912,1922,2028,2035,2043,2058,2071,2088,2100,2115):
                def p(q):
                    uv=c.uv(q)
                    return sample(uv) if uv is not None else None
                rep['checks'].append(dict(frame=f,camera=cam.name,skull=p(hu.skull()),cowl=p(sp.skull()),
                    claw=p(hu.at('Hand.R')),gx=p(sp.at('Hand.R')),hip=p(hu.at('Pelvis')),
                    step=p(hu.at('Foot.R')),load=round(load,4)))
            for actor in (hu,sp):
                if actor.dirty:actor.write()
        web_load(stages,book,rep,j,anchors)
    rep['key_parameters']=sum(t.commit() for t in banks.values())


# ----- Weathered contact skin and progressive shell failure -----

def stone_catalog():
    for key,hi,rough,metal,lo in [
        ('Coal','2d343a',.88,.018,'0a0b0c'),('Granite','726c60',.692,.065,'343539'),
        ('Quartz','a7a296',.647,.117,'70726c'),('Brick','684c40',.747,.032,'42382f'),
        ('Cloth','171c20',.839,.033,'070b0f'),('Bent metal','63666a',.284,.742,'28282a'),
        ('Bar','3a3133',.414,.612,'18191a'),('Ash','565c64',.688,.076,'24282a'),
        ('Cool grit','797f89',.721,.121,'3d403e')]:
        A.mat(label(key),hi,rough,metal,lo,(19.,13.,21.))
    A.mat(label('Spark'),'a8d3de',.221,.37,em=.146)
    A.mat(label('Glue'),'9d997e',.496,.255,em=.078)
    A.mat(label('Void'),'12191f',.551,.128)


def rock(b,p,d,m,rot=None,n=6):
    c=V(p)
    x,y,z=d
    base=[]
    start=U(-pi,pi)
    for k in range(n):
        t=start+2.*pi*(k+U(-.134,.134))/n
        base.append((cos(t)*x*U(.33,.618),sin(t)*z*U(.347,.673)))
    R0=Matrix.Identity(3) if rot is None else Euler(rot).to_matrix()
    ring=[c+R0@V((a+U(-.14,.12)*x,y*(.5*h+U(-.142,.142)),r+U(-.106,.12)*z))
          for h in (-1,1) for a,r in base]
    j=b.push(ring)
    for k in range(n):
        u=j+k;v=j+(k+1)%n
        b.poly((u,v+n,v),m)
        b.poly((u,u+n,v+n),m)
    for k in range(1,n-1):
        b.poly((j,j+k,j+k+1),m)
        b.poly((j+n,j+n+k+1,j+n+k),m)


def debris_tint():
    return label(C(('Granite','Ash','Coal','Quartz','Ash','Coal','Granite','Cool grit','Brick')))


def breakline(b,start,tip,width,k=9,branch=True):
    """Fine raised lips and deep interfacial fractures over broken stone."""
    a,c=V(start),V(tip)
    old=a
    d=clamp((c-a).length*.058,.005,.047)
    for i in range(1,k+1):
        t=i/k
        p=a.lerp(c,t)+V((U(-d,d),U(-d*.31,d*.19),U(-d,d)))*sin(pi*t)
        w=width*(1.-.611*t)
        b.rod(old,p,w,label('Void'),5,w*.717)
        if i%3:
            b.rod(old-Z*w,p-Z*w,w*.31,label('Quartz'),4,w*.23)
        if branch and i in (3,k-2):
            q=p+V((U(-.216,.201),.004,U(-.116,.163)))
            breakline(b,p,q,w*.526,5,False)
        old=p


def ledges(parent,j,rep):
    # The two retaining bites line up with the finger anchors and are attached
    # to the wall, not the actor. Low chips in the sun catch a fine rim.
    b=A.Batch(parent,'R3 • crushed limestone lip '+str(j),bevel=.00083)
    veins=A.Batch(parent,'R3 • stress cracks • '+str(j))
    k=A.Batch(parent,'R3 • buckled ashlar and tabs '+str(j))
    for i,(x,z,w) in enumerate(((.947,2.025,.412),(-.708,2.463,.251),(.761,.621,.451),(-.364,.048,.374))):
        p=V((x,-.119,z))
        k.box(p+V((0.,.041,-.044)),(w,.071,.058),label('Coal'))
        k.box(p+V((.0,.014,.011)),(w*.862,.029,.011),label('Void'))
        for a in range(I(41,64)):
            u=U(-.522,.537)
            d=U(.006,.037) if a>5 else U(.021,.051)
            y=-.011-.023*abs(u)
            q=p+V((w*u,y,U(-.101,-.017)+.02*sin(u*29.)))
            rock(b,q,(1.313*d,d*.691,d*.943),debris_tint(),(U(-.28,.22),U(-.42,.69),U(-.31,.45)),5)
        for a in range(I(7,11)):
            phi=a*2.*pi/9.+U(-.372,.424)
            c=p+V((w*cos(phi)*.392,-.009,.043*sin(phi)))
            t=U(.097,.437)
            q=c+V((cos(phi)*t,.004,sin(phi)*t))
            breakline(veins,c,q,U(.0027,.0071))
    b.finish();veins.finish()
    # Narrow sheared edges on the sill, with a continuous shadow gasket.
    for bay in (-2,-1,0,1):
        x=2.716*bay
        for sign in (-1,1):
            k.box((x+.663*sign,-.103,1.74),(.018,.054,3.347),label('Bar'))
            for z in (.732,1.68,2.573):
                k.rod((x+.675*sign,-.117,z),(x+.675*sign,-.137,z),.014,label('Bent metal'),7)
        if j==43 and bay in (-1,0,1):
            for a in range(5):
                k.box((x+.45,-.101,3.182+a*.041),(.113,.011,.009),label('Coal'))
    k.finish()
    if j!=43:return
    wall=A.Batch(parent,'R3 • torn facing plants and intermediate floors')
    ties=A.Batch(parent,'R3 • lattice of fractured reinforcement')
    # An oblique staggered shell in front of the old flat black break. Its jigsaw
    # silhouette is genuine chipped stone, with interleaved rusty wire and clips.
    for i in range(8):
        z=-3.052+i*.878
        length=U(.273,1.116)
        if i in (0,1,6,7):length=U(1.214,1.776)
        for side in (-1,1):
            L=length if side<0 else U(.138,.458)
            x=5.436+side*(1.397-L*.5)
            wall.box((x,.078,z),(L,.327,.862),label('Granite' if side<0 else 'Ash'),
                     (.015*side,U(-.011,.013),.012))
            edge=x-side*L*.5
            for a in range(24):
                y=U(-.095,.172)
                p=V((edge+U(-.072,.085),y,z+U(-.418,.426)))
                r=U(.052,.284)
                rock(wall,p,(r*1.084,r*.892,r),debris_tint(),(U(-.4,.41),U(-.623,.679),U(-.43,.44)),5)
            for k0 in range(4):
                p=V((edge+side*.081,.003,z-.396+k0*.226))
                q=p+V((-side*U(.173,.496),-.08,U(-.176,-.016)))
                t=q+V((-side*U(.024,.283),-.061,U(-.174,-.014)))
                ties.rod(p,q,.011,label('Bar'),6)
                ties.rod(q,t,.010,label('Bar'),6,.008)
            if side<0:
                a=V((edge,-.121,z+U(-.22,.18)))
                breakline(ties,a,a+V((-U(.351,.894),-.005,U(.21,.58))),.013,8)
    p=wall.finish();q=ties.finish()
    rep['tear_contour_faces']=len(p.data.polygons)+len(q.data.polygons)


def cloud_material(name,color,density,glow,fade,freq,start,finish):
    A.volume(name,color,glow,density,fall=fade)
    tree=A.MAT[name].node_tree
    u=S.Nodes(tree)
    fog=tree.nodes['Dust in suspension']
    fog.inputs['Color'].default_value=A.rgb(color)
    fog.inputs['Anisotropy'].default_value=.309
    co=tree.nodes['Beam domain'].outputs['Generated']
    n=u.node('TexNoise','Rolling ash • through-depth')
    n.noise_dimensions='4D'
    u.put(n,'Vector',co);u.put(n,'Scale',freq)
    u.put(n,'Detail',4.368);u.put(n,'Roughness',.737)
    for f,w in ((start,.0),(finish,.993)):
        n.inputs['W'].default_value=w
        n.inputs['W'].keyframe_insert(data_path='default_value',frame=f)
    mass=u.smooth(n.outputs['Fac'],.391,.615,.008,2.62,'Shredded edge')
    scale=u.mul(tree.nodes['Photometric rolloff'].outputs[0],mass)
    for pin in ['Emission Strength · local','Density · local']:
        u.put(tree.nodes[pin],0,scale)
    u.finish(tree.nodes['Volume only'])
    return name


def secondary_dust(parent,j,rep):
    """Real volumetric domains and separately animated groups of ballistic grit.
    New dust expands with gravity and wind, not a tracking camera."""
    near=j==43
    start,stop=(2067,2123) if near else (2124,2187)
    palette=[('Ash','59524f'),('Smoke','403f41'),('Slate','39444f')]
    materials=[cloud_material(label('Billow '+str(j)+' • '+k),t,
                   (1.91 if near else .209)*U(.783,1.126),.031 if near else .0097,
                   1.642 if near else 1.214,3.718 if near else 5.293,start,stop) for k,t in palette]
    if near:
        # A discrete veil above the climbers breaks loose at the end of the pull.
        fog=A.mist(parent,A.ALL,materials[2],(3.,-2.07,2.061),(2.21,1.74,2.271))
        shape(fog,(2078,(3.067,-1.1,4.871),.009),(2083,(2.614,-1.658,2.7),.821),
              (2086,(2.502,-2.07,1.521),1.3),(2089,(2.264,-2.261,-.86),1.161),
              (2095,(2.,-2.457,-4.73),.641))
        turn_on(fog,2078,2095)
        rep['additional_clouds']+=1
    else:
        # Keep a clear low-pressure pocket around the falling bodies.
        edited=set()
        for ob in list(parent.objects):
            nm=norm(ob.name)
            if ob.type!='MESH':continue
            if nm.startswith(('southern edge / ','return / ','missing floors / ')):
                ob.delta_location.y+=2.531
            if nm.startswith('plume / '):
                ob.delta_scale=(.88,.784,.779)
                ob.delta_location=V((.63,1.913,1.839))
                for m in ob.data.materials:
                    if not m or not m.use_nodes or m.name in edited:continue
                    edited.add(m.name)
                    for n in m.node_tree.nodes:
                        if n.bl_idname!='ShaderNodeVolumePrincipled':continue
                        pin=n.inputs['Density']
                        if pin.is_linked:
                            src=pin.links[0].from_node
                            if src.type=='MATH' and not src.inputs[1].is_linked:
                                src.inputs[1].default_value*=.548
            if nm.startswith('dust stream / '):
                ob.delta_scale=(.92,.746,.925)
                ob.delta_location=V((0.,.823,.36))
                for idx,m in enumerate(list(ob.data.materials)):
                    if m:ob.data.materials[idx]=A.MAT[label('Coal' if idx%3 else 'Ash')]
        rep['lightened_plumes']=len(edited)
        # Broken cement hangs above the trajectory, blowing outward from the
        # exposed upper floors. Different release times keep the edge irregular.
        soot=cloud_material(label('Ash 44 • wind shear'),'44474a',.716,.028,1.64,5.79,start,stop)
        for i,(x,y,z) in enumerate(((9.3,1.1,4.4),(6.,.38,2.1),(15.,2.28,4.9),
                                (17.,2.7,1.2),(10.,.951,7.69),(12.,-.45,3.19))):
            fog=A.mist(parent,A.ALL,soot,(x,y,z),(4.2,3.39,4.63))
            f=2118+5*i
            shape(fog,(f,(x,y,z),.083),(f+12,(x+.52,y-.62,z-.49),.749),
                  (f+27,(x+1.17,y-1.24,z-1.71),1.286),(f+57,(x+2.04,y-1.962,z-4.66),1.456),
                  (f+75,(x+3.07,y-2.613,z-9.17),1.413))
            turn_on(fog,f,stop)
            rep['additional_clouds']+=1
    # Existing heavy plume handles the core. A thin band of unstable dust breaks
    # the outside edge into many individually moving, three-dimensional lobes.
    count=9 if near else 8
    for i in range(count):
        if near:
            f=(2077+I(0,26)) if i<6 else 2103+i-6
            base=V((U(4.566,5.79),U(-.322,-.13),U(-1.428,2.541)))
            radius=V((U(.45,1.34),U(.483,1.087),U(.916,2.336)))
            vel=V((U(-.33,.28),U(-.632,-.327),U(-2.26,-1.14)))
        else:
            f=(2110+int(6.68*i))
            base=V((U(1.17,17.61),U(-1.761,.23),U(2.21,9.74)))
            if i%3==0:base.z=U(-1.773,3.706)
            radius=V((U(2.147,5.846),U(1.712,3.58),U(3.592,7.113)))
            vel=V((U(-.76,1.2),U(-1.917,-.786),U(-4.541,-2.667)))
        fog=A.mist(parent,A.ALL,C(materials),base,tuple(radius))
        marks=[]
        for x in (-3,0,4,10,18,31,47,67,92):
            t=max(0.,x/24.)
            scale=clamp((.096+.972*sqrt(t)+.186*t) if x>=0 else .011,.008,2.26)
            v=base+vel*t-Z*(.956*t*t)+Y*(.16*t*t)
            marks.append((f+x,v,(scale*.949,scale,scale*(1.046+.057*t))))
        shape(fog,*marks)
        turn_on(fog,f-3,stop)
    rep['additional_clouds']+=count
    # Keep the hanging actors legible in the side view. The first stones strike
    # around the elbow before the crevice opens; the main actor wipe is still there.
    if near:
        kept=0
        for ob in list(parent.objects):
            nm=norm(ob.name)
            if ob.type!='MESH' or not nm.startswith('rupture / '):continue
            try:
                onset=int(nm.split(' / ',1)[1].split()[0])
                k=int(nm.split(' . ')[1])
            except Exception:continue
            if not 2075<onset<2110 or k<14:continue
            factor=.669 if k%3 else .807
            ob.scale*=factor
            if k%2==1:ob.delta_location.x+=.673
            kept+=1
        rep['reduced_stones']=kept
    groups=9 if near else 14
    for i in range(groups):
        b=A.Batch(parent,'R3 • fines carried by eddy '+str(j)+' / '+str(i))
        if near:
            f=2078+I(-2,31)
            a=V((U(3.923,6.096),U(-.844,-.225),U(.233,4.097)))
            w=V((U(-.897,.736),U(-.879,-.371),U(-6.31,-2.214)))
            size=.033;bounds=V((.917,.328,1.439))
        else:
            f=2117+I(-5,55)
            a=V((U(1.31,17.),U(-2.261,-.162),U(-2.118,14.318)))
            w=V((U(-2.718,1.976),U(-2.718,-1.376),U(-11.31,-6.116)))
            size=.098;bounds=V((4.269,2.677,5.216))
        for n in range(I(46,98)):
            r=size*(.097+.756*R.random()**2.724)
            p=V((U(-1.,1.)*bounds.x,U(-1.,1.)*bounds.y,U(-1.,1.)*bounds.z))
            material=debris_tint() if n%18 else label('Spark')
            rock(b,p,(r,r*.749,r*.77),material,(R.random()*pi,R.random()*pi,R.random()*pi),4)
        item=b.finish()
        phase=V((U(-.34,.47),U(-.389,.332),U(-.511,.372)))
        for k in range(-3,83,6):
            t=k/24.
            item.location=a+w*t-Z*(3.968*t*t)
            item.rotation_euler=tuple(phase*t)
            item.scale=(max(.12,.631+t*.892),)*3
            for path in ('location','rotation_euler','scale'):
                item.keyframe_insert(data_path=path,frame=f+k)
        linear(item,('location','rotation_euler','scale'))
        turn_on(item,f-3,stop)
        rep['additional_grit']+=len(b.v)//8


# ----- Photographic response on real materials and lights -----

def weather_cast(sc,j,rep):
    used=[]
    for m in list(bpy.data.materials):
        if not m.use_nodes:continue
        name=norm(m.name)
        if name.startswith('h2 / skin • live tissue'):
            bs=tone(m,(.854,.914,.891),'Thin wet skin')
            if not bs:continue
            g=m.node_tree
            u=S.Nodes(g)
            co=u.attr('H2 / rest m')
            grain=u.noise(co,378.,3.872,'Wind-dried grains')
            cells=u.noise(co,48.,4.37,'Wet bed')
            beads=u.smooth(u.add(grain,u.mul(cells,.816)),.741,1.13,.044,.497,'Different rates of drying')
            u.put(bs,'Coat Weight',beads)
            u.put(bs,'Coat Roughness',u.smooth(cells,.243,.642,.341,.139,'Glints'))
            u.put(bs,'Coat IOR',1.487)
            p=bs.inputs['Normal']
            if p.is_linked:
                wet=u.node('Bump','Surface water')
                u.put(wet,'Height',grain)
                u.put(wet,'Distance',.000729)
                u.put(wet,'Strength',.48)
                u.put(wet,'Normal',p.links[0].from_socket)
                u.put(bs,'Coat Normal',wet.outputs[0])
            u.finish(next(k for k in g.nodes if k.type=='OUTPUT_MATERIAL'))
            used.append(m.name)
        elif name.startswith(('h2 / lock','h2 / root')):
            bs=tone(m,(1.29,1.37,1.481),'Open shade')
            if bs:
                bs.inputs['Specular IOR Level'].default_value=.161
                bs.inputs['Sheen Weight'].default_value=.089
        elif name.startswith('h2 / face'):
            tone(m,(1.074,1.039,.94),'Copper reflected light')
        elif name.startswith('ashlar / '):
            tone(m,(.759,.762,.796),'High elevation soot')
        elif name.startswith('thermal glazing'):
            bs=tone(m,(1.117,1.181,1.17),'Storm glass')
            if bs:bs.inputs['Roughness'].default_value=.259
        elif name.startswith('occupied / '):
            for n in m.node_tree.nodes:
                if n.type=='EMISSION':
                    n.inputs['Strength'].default_value*=.242
        elif name.startswith('threads / cloud reflection'):
            for n in m.node_tree.nodes:
                if n.type=='EMISSION':n.inputs['Strength'].default_value*=.681 if j==42 else .719
    rep['weathered_tissue']=used
    # Rebalance the actual daylight on the old set, not the exposure or compositor.
    factors={'cold cut / kicker':.712,'on the cornice / window return':.846,
             'sunlit grit / flare':.761,'silver / broken panels':.744,
             'outdoor bounce':.876,'sunlight / from west':.849 if j==42 else 1.151}
    for ob in sc.objects:
        if ob.type!='LIGHT':continue
        key=norm(ob.name)
        if key in factors:ob.data.energy*=factors[key]
        if j==42 and ob.data.type in ('AREA','SUN') and key in set(factors)|{'camera right / pale bounce','west return / shoulder'} and not ob.data.animation_data:
            w=ob.data.energy
            for f,scale in ((2028,1.),(2066,1.),(2067,.217),(2107,.217),(2123,.381),(2124,1.)):
                ob.data.energy=w*scale
                ob.data.keyframe_insert(data_path='energy',frame=f)
            linear(ob.data,('energy',))


def unit_lights(sc,col,stages,rep):
    def key(n,p,q,w,c,size,j):
        grid={38:(1895,1923),42:(2028,2066),43:(2067,2123),44:(2124,2187)}
        l=A.lamp(col,A.ALL,n,p,q,w,c,size)
        if j!=38:turn_on(l,*grid[j])
        return l
    if 38 in stages:
        key('West • hot patch',(-2.639,-3.412,5.363),(.067,-1.039,2.312),
            186.,(1.,.927,.801),(.814,1.476),38)
        key('Cloud • blue edge',(.029,-4.871,3.377),(.162,-1.131,2.273),
            149.,(.63,.897,1.),(.326,2.763),38)
        key('Rivet • bracelet',(.476,-2.766,2.622),(.373,-1.459,2.33),
            53.1,(.714,.873,1.),(.617,.294),38)
        A.volume(label('Avenue • suspended air'),'7099aa',.00074,.00127,fall=2.17)
        v=A.Survey(sc,1912)
        q=v.origin+v.ray(.144,.493)*123.
        A.mist(stages[38],A.ALL,label('Avenue • suspended air'),q,(97.,116.,81.))
    else:
        for j in (42,43):
            key('Torn limestone • cold shoulder '+str(j),(-1.982,-3.158,3.667),
                (.429,-.776,2.181),97. if j==42 else 29.,(.751,.946,1.),(.246,1.733),j)
            key('North • hot tendons '+str(j),(1.845,-.946,4.119),
                (.83,-.48,1.993),131. if j==42 else 26.,(1.,.917,.762),(.591,1.793),j)
            key('West • air bounce '+str(j),(-.347,-3.928,1.268),
                (.071,-1.135,2.109),51.3 if j==42 else 9.3,(.517,.731,.892),(2.776,.918),j)
            key('Release • wet shirt '+str(j),(2.061,-2.991,2.327),
                (.403,-1.621,1.631),31. if j==42 else 7.1,(.53,.739,.944),(.323,.662),j)
        key('Southern edge • cloud break',(21.84,-11.2,20.43),(9.,-.31,1.139),
            2942.,(.816,.896,1.),(13.83,7.113),44)
        key('Sill • scattered sun',(-2.673,-12.577,4.575),(2.231,-1.213,3.917),
            871.,(1.,.886,.727),(8.731,3.087),44)
        for j in (42,43):
            name=label('Wind over stone '+str(j))
            A.volume(name,'65859a',.0038 if j==42 else .0015,.0052 if j==42 else .0029,fall=1.613)
            A.mist(stages[j],A.ALL,name,(.644,-.753,2.263),(5.134,4.29,4.551))
    rep['lights_added']=sum(o.type=='LIGHT' for o in col.objects)


def apply(scene,ctx):
    take=str(ctx.get('take',''))
    rep=dict(take=take,version=VERSION,warnings=[],actors=[],preserved=[],checks=[],
             filament_parameters=0,district_vertices=0,district_faces=0,additional_clouds=0,
             additional_grit=0,units='Metres; marks in active 960 x 401, depth in m')
    if take not in ('Arrival','Collapse'):return dict(rep,skip='Other unit')
    if scene.get(TAG):return dict(rep,skip='Already installed')
    a,b,js=(1895,1923,(38,)) if take=='Arrival' else (2028,2187,(42,43,44))
    if (ctx.get('start'),ctx.get('end'))!=(a,b):return dict(rep,skip='Not the original cut')
    if scene.frame_start>a or scene.frame_end<b:return dict(rep,skip='Partial action range')
    stages={}
    for j in js:
        inst=query(scene,j)
        if inst is None or camera(scene,j) is None:
            rep['warnings'].append('Missing original camera or stage '+str(j))
            return dict(rep,skip='No independent climb location')
        if inst.instance_collection.library:
            return dict(rep,skip='Make set local before applying')
        stages[j]=inst.instance_collection
    frame,sub=scene.frame_current,scene.frame_subframe
    R.seed(373965 if take=='Arrival' else 41382)
    try:
        rep['camera_actions']=tracks.apply(scene,ctx)
        rep['sets']=[stages[j].name for j in js]
        light=A.make_collection(scene,'R3  /  Cloud break and rim')
        performance(scene,ctx,stages,rep)
        sky(scene,rep)
        weather_cast(scene,js[0],rep)
        stone_catalog()
        if take=='Collapse':
            for j in (42,43):ledges(stages[j],j,rep)
            for j in (43,44):secondary_dust(stages[j],j,rep)
        district(scene,stages[js[-1]],js[-1],rep)
        unit_lights(scene,light,stages,rep)
        rep['set_meshes']=sum(o.type=='MESH' for c in stages.values() for o in c.objects)
        scene[TAG]=VERSION
        print('RUPTURE',rep,flush=True)
        return rep
    finally:
        scene.frame_set(frame,subframe=sub)
        bpy.context.view_layer.update()
