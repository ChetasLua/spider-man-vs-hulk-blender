"""S19A • Threshold — physical approach through the broken elevator.
Build-time module. Reuses the local, image-free Window actor. No links,
runtime scripts, image sources or changes to the camera or scanner readout.
"""
from pathlib import Path
from random import Random
from math import radians, sin, cos, pi, sqrt
import bpy
from mathutils import Vector, Matrix, Quaternion, Euler
import movement as m
from movement import V, R, Z, ease, beat, sat, suf

TITLE='R3   /   Threshold'
REV='Receiver 1.2'

# The set is a forced-perspective insert, narrower than one full-scale door.
# One constant scale for the entire actor; all stride articulation remains on FK.
SCALE=.367
ORIGIN=V(.779,-9.,.345)
# Floor stations on fallen masonry (m, not a function of the moving lens).
SUPPORT=[
 (.748,-9.727,.360),(.605,-9.248,.341),(.940,-8.515,.264),
 (.760,-8.057,.161),(1.041,-7.597,.079),(.815,-7.176,.012)]
# frame, lateral, depth, height, hip yaw, rib yaw, bow, side load, head yaw, chin
ROOT=[
 (1034,.622,-9.855,.783,  9,  0, 30,   4,  9,22),
 (1035,.633,-9.781,.789,  8, -2, 29,   3,  6,22),
 (1037,.669,-9.667,.777,  2, -6, 28,   4,  8,22),
 (1040,.713,-9.495,.748, -8,  2, 27,   1,  6,18),
 (1042,.709,-9.390,.753,-11, 11, 24,  -2,  4,13),
 (1045,.694,-9.226,.786, -6, 14, 23,  -5,  6,14),
 (1047,.699,-9.110,.808,  2,  7, 19,  -3,  5,12),
 (1050,.730,-8.937,.840, 10, -3, 13, -.4,  4, 5),
 (1051,.750,-8.873,.842, 11, -6, 13, 1.5,  4, 5),
 (1053,.805,-8.756,.799, 13,-10, 17, 4.1,  6, 9),
 (1055,.850,-8.636,.731,  8, -6, 22, 6.4,  8,17),
 (1056,.861,-8.567,.709,  3, -2, 23, 5.9, 10,19),
 (1058,.876,-8.441,.684, -3,  4, 20,   4,  9,13),
 (1061,.876,-8.235,.651, -9, 13, 18,-1.5,  8,11),
 (1063,.868,-8.093,.618, -6,  9, 19,-4.2,  6,10),
 (1066,.885,-7.893,.596,  3, -3, 21,  -2,  4,11),
 (1069,.928,-7.678,.513, 11,-12, 25,   3,  8,15),
 (1073,.966,-7.381,.451, -6,  9, 22, 1.5, 10,14),
 (1075,.939,-7.250,.464, -9, 16, 21,  -2,  6,13)]
# x, y, z, foot yaw and pitch. A repeated position is a real planted hold.
FEET={
 -1:[
 (1034,.748,-9.727,.407,14,  0),
 (1041,.748,-9.727,.407,14,  0),
 (1043,.759,-9.654,.461,16, 21),
 (1045,.764,-9.486,.529,16, 42),
 (1047,.793,-9.274,.593,10, 45),
 (1049,.862,-9.046,.624, 6, 38),
 (1051,.899,-8.822,.570, 2, 26),
 (1053,.923,-8.591,.431,11,  8),
 (1055,.940,-8.515,.311,13,  0),
 (1060,.940,-8.515,.311,13,  0),
 (1062,.947,-8.359,.387,12, 38),
 (1064,.969,-8.134,.411, 4, 47),
 (1066,1.034,-7.866,.318, 9, 17),
 (1069,1.041,-7.597,.126,14,  0),
 (1074,1.041,-7.597,.126,14,  0)],
 1:[
 (1034,.543,-10.064,.494,-19,38),
 (1035,.535,-9.953,.519,-16,35),
 (1037,.572,-9.687,.564,-13,21),
 (1039,.613,-9.442,.533,-14, 5),
 (1042,.605,-9.248,.388,-12, 0),
 (1047,.605,-9.248,.388,-12, 0),
 (1049,.618,-9.144,.444,-14,31),
 (1051,.643,-9.082,.487,-13,48),
 (1054,.673,-8.929,.491,-12,57),
 (1056,.687,-8.721,.469, -8,48),
 (1058,.704,-8.496,.420, -7,29),
 (1060,.744,-8.244,.335,-14, 8),
 (1062,.760,-8.057,.208,-13, 0),
 (1066,.760,-8.057,.208,-13, 0),
 (1069,.758,-7.836,.277, -9,37),
 (1072,.802,-7.425,.219,-11,24),
 (1074,.815,-7.176,.059,-13, 0)]}

def spline(f,rows):
    if f<=rows[0][0]:return rows[0][1:]
    if f>=rows[-1][0]:return rows[-1][1:]
    i=next(j for j in range(len(rows)-1) if rows[j][0]<=f<=rows[j+1][0])
    a,b,c,d=[rows[j] for j in (max(0,i-1),i,i+1,min(i+2,len(rows)-1))]
    dt=c[0]-b[0];t=(f-b[0])/dt
    # Saturate endpoint tangents as a foot makes or loses ground contact.
    def slope(lo,hi,df,off):
        if df==0 or (hi[off]-lo[off])*df<0:return 0.
        delta=(hi[off]-lo[off])*dt/(hi[0]-lo[0])
        return min(abs(delta),abs(df)*2.)*(1. if df>0 else -1.)
    out=[]
    for k in range(1,len(b)):
        df=c[k]-b[k]
        u=slope(a,c,df,k) if a[k]!=b[k] else 0.
        v=slope(b,d,df,k) if c[k]!=d[k] else 0.
        out.append(b[k]+df*t*t*(3.-2.*t)+u*t*(1-t)**2-v*t*t*(1-t))
    return out

def adopt(s):
    lib=(Path(__file__).resolve().parents[2]/'Fight_Native_R2_1232/studio/Remaster/Window.blend')
    assert lib.is_file(),('Window actor is required',str(lib))
    with bpy.data.libraries.load(str(lib),link=False) as (source,target):
        actors=[name for name in source.collections if name.strip().startswith('02') and 'Hulk' in name]
        if actors:
            target.collections=[sorted(actors,key=len)[0]]
        else:
            target.objects=[n for n in source.objects if n.startswith(('H  /  ','RIG • Hulk'))]
    if actors:
        col=target.collections[0]
    else:
        col=bpy.data.collections.new(TITLE+'   /   Actor')
        for o in target.objects:
            if o:col.objects.link(o)
    s.collection.children.link(col)
    col.name=TITLE+'   /   Hulk'
    ob=next(o for o in col.all_objects if o.type=='ARMATURE' and 'Hulk' in o.name)
    assert len(ob.pose.bones)==49 and not ob.parent
    assert sum(len(o.data.vertices) for o in col.all_objects if o.type=='MESH')>30000
    ob.animation_data_clear();ob.rotation_mode='QUATERNION'
    ob.matrix_world=Matrix.LocRotScale(ORIGIN,Quaternion(),V(SCALE,SCALE,SCALE))
    ob['Source performance']='19A  /  approach on the fallen lift diaphragm'
    ob['Contact note']='Five descending foot plants, articulated, then the lens falls away.'
    for p in ob.pose.bones:
        p.rotation_mode='QUATERNION'
        p.matrix_basis=Matrix.Identity(4)
    for mesh in col.all_objects:
        if mesh.type!='MESH':continue
        for mod in mesh.modifiers:
            if mod.type=='SUBSURF':mod.render_levels=0;mod.levels=0
        key=mesh.data.shape_keys
        if key and key.animation_data:
            # Let the expression rest on one source pose, not the old action's extrapolation.
            if key.animation_data.action:
                for curve in key.animation_data.action.fcurves:
                    if not curve.mute and curve.data_path.endswith('.value'):
                        try:
                            v=key.path_resolve(curve.data_path[:-6])
                            v.value=curve.evaluate(85.)
                        except (AttributeError,ValueError):pass
                key.animation_data.action=None
    for a in list(bpy.data.libraries):
        if not a.users_id:bpy.data.libraries.remove(a)
    bpy.context.view_layer.update()
    return ob,col

def pose(rig,f):
    p=rig.pose(f)
    x,y,z,yaw,ry,sl,bend,head,down=spline(f,ROOT)
    root=V(x,y,z)
    p.body(root,R(180+yaw,sl*.29,-bend*.46),R(180+ry,sl,bend),R(180+head,down,bend*.42))
    for sd in (-1,1):
        k=suf(sd)
        tx,ty,tz,spin,tip=spline(f,FEET[sd])
        foot=V(tx,ty,tz)
        p.ik(sd,True,foot,root+V(-sd*.207,.505,-.196),rebuild=True)
        p.rotate('Foot'+k,R(180-spin,tip,0))
    # Right forearm counters the driving knee. The left hand leaves the jamb
    # with a two-frame lag at the wrist; fingers close around the recoil.
    offset,reach,bob=spline(f,[
        (1034,-.44,.92,.1),(1037,-.69,.41,.4),(1041,-.95,.02,.94),
        (1045,-.45,0.,.53),(1049,.51,0.,.23),(1051,.86,0.,.05),
        (1055,.69,0.,.41),(1058,.12,0.,.56),(1062,-.92,0.,.92),
        (1065,-.64,0.,.29),(1070,.94,0.,.2),(1075,-.43,0.,.54)])
    for sd in (-1,1):
        k=suf(sd)
        sw=offset*sd;front=max(0.,sw)
        opening=reach if sd>0 else 0.
        sh=p.at('UpperArm'+k)
        target=sh+V(-sd*(.072+.031*bob-.079*front+.095*opening),
                    .082+.174*sw+.056*opening,
                    -.267+.157*front+.135*opening-.031*(1.-bob))
        pole=sh+V(-sd*.285,-.086-.083*front,-.187+opening*.152)
        p.ik(sd,False,target,pole,rebuild=True)
        p.wrist(sd,V(sd*(.139+.389*front),.14+.766*front,-1.+front*.68),
                V(-sd,.193,.12+.22*front))
        curl=.868-.417*opening-.066*bob
        p.fingers(sd,[curl*.87,curl,curl*1.04,curl*.92,curl*.97],3.5+opening*9.)
    return p

def animate(s,ob):
    track=m.Tracks(ob,1034,1075,set());rig=m.Rig(ob,track)
    assert not rig.bad,rig.bad
    log={};pos={};feet=[];metric=[]
    for f in range(1034,1076):
        p=pose(rig,f)
        p.write()
        pos[f]={b:p.at(b).copy() for b in ['Pelvis','Head','Foot.R','Foot.L','Hand.R','Hand.L']}
        for side,first,last in [(-1,1035,1041),(1,1042,1047),(-1,1055,1060),(1,1062,1066),(-1,1069,1073)]:
            if first<=f<=last:
                planted=V(*spline(f,FEET[side])[:3])
                feet.append((p.at('Foot'+suf(side))-planted).length*1000.)
    log['keys']=track.commit()
    ob.animation_data.action.name='S19A   /   Clear the sill'
    for f in (1035,1040,1047,1051,1056,1061,1063):
        s.frame_set(f);bpy.context.view_layer.update();ca=s.camera
        inv=ca.matrix_world.inverted()
        def pixel(v):
            x,y,z=inv@v;z=-z;d=480.*ca.data.lens/ca.data.sensor_width
            return [round(240+d*x/z,2),round(100.-d*y/z,2)]
        pp=pose(rig,f);obmat=ob.matrix_world;points={}
        for b,w in pos[f].items():
            real=(obmat@ob.pose.bones[b].matrix).translation
            metric.append((real-w).length*1000.);points[b]=pixel(real)
        points['Head.Top']=pixel(pp.end('Head'))
        log[f]=points
    log.update(max_plant_mm=round(max(feet),6),max_fk_mm=round(max(metric),6),plant_samples=len(feet))
    assert max(metric)<.5,('Threshold FK bake',max(metric))
    return log

def layer(s):
    col=bpy.data.collections.new(TITLE+'   /   Well')
    s.collection.children.link(col)
    return col

def lamp(col,name,xyz,target,energy,size,color,spread,height=None):
    ld=bpy.data.lights.new(TITLE+'  •  '+name,'AREA')
    ld.energy=energy;ld.color=color;ld.size=size
    ld.shape='RECTANGLE' if height else 'DISK'
    if height:ld.size_y=height
    ld.spread=radians(spread)
    ob=bpy.data.objects.new(ld.name,ld)
    col.objects.link(ob);ob.location=xyz
    ob.rotation_euler=(Vector(target)-Vector(xyz)).to_track_quat('-Z','Y').to_euler()
    return ob

def lighting(c,col):
    # The return comes through a fissure behind the actor. Isolate the barn-door
    # source from the thin metal in the jamb using Cycles light linking.
    catch=bpy.data.collections.new(TITLE+'   /   Edge receptors')
    for ob in col.all_objects:
        if ob.type=='MESH':catch.objects.link(ob)
    def kicker(*a):
        o=lamp(c,*a)
        if hasattr(o,'light_linking'):
            o.light_linking.receiver_collection=catch
        else:o.data.energy*=.36
        return o
    # Real glancing rakes. The beam from the corridor falls behind the
    # figure as he clears it; no highlights are baked into his materials.
    sky=(.663,.889,1.)
    kicker('Emergency light • crown',(.494,-9.91,1.474),(.736,-8.724,1.254),105.3,.115,sky,48,.211)
    # Short-spread eye-level crosslight picking out the temple and sideburns.
    rim=kicker('Nick on temple',(.517,-9.292,1.327),(.828,-8.658,1.235),
              7.3,.078,(.66,.918,1.),33,.086)
    rim.data.energy=0.;rim.data.keyframe_insert('energy',frame=1041)
    for f,v in [(1045,.74),(1047,2.28),(1051,5.48),(1056,9.3),(1062,11.)]:
        rim.data.energy=v;rim.data.keyframe_insert('energy',frame=f)
    lamp(c,'Day through cable well',(.529,-10.468,.817),(1.296,-9.784,.827),7.1,.331,(.419,.703,.874),51,.611)
    kicker('Kick on left shoulder',(.511,-9.555,1.281),(.772,-8.119,1.003),45.51,.102,(.912,1.,.933),37,.423)
    kicker('Last step • rim',(.455,-9.57,.616),(.88,-8.476,.475),15.7,.105,(.812,.879,.717),57,.112)
    lamp(c,'Glint off the fall',(.881,-10.228,1.676),(1.165,-10.126,.31),1.58,.138,sky,35,.37)
    lamp(c,'Weak return',(.959,-7.025,.477),(.798,-8.76,.877),.214,.999,(.458,.726,.759),64,1.17)
    # A narrow first hit as the actor comes out of the well.
    kicker('Service window',(.365,-9.334,1.376),(.577,-9.668,1.134),21.,.136,(1.,.943,.709),49,.209)
    kicker('Rift by boot',(.624,-9.61,.629),(.861,-9.004,.64),7.17,.112,(.76,.929,.74),37,.075)
    lamp(c,'Through the smoke',(3.083,-6.917,.864),(2.485,-7.229,.751),2.431,.166,(.269,.575,.798),57,.541)
    lamp(c,'Anodised lip return',(2.205,-6.913,1.035),(2.795,-7.256,1.01),.753,.054,(.32,.669,1.),51,1.616)
    lamp(c,'Foothold',(.074,-7.628,.146),(.943,-8.525,.236),.474,.178,(.794,.398,.203),58,.675)

def stone(name,rgb,shine=.42,metal=.0):
    mat=bpy.data.materials.new(TITLE+'   /   '+name);mat.use_nodes=True
    mat.diffuse_color=(*rgb,1.)
    p=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value=(*rgb,1.)
    p.inputs['Roughness'].default_value=shine;p.inputs['Metallic'].default_value=metal
    return mat

class Debris:
    def __init__(self,c):
        self.c=c
        self.verts=[];self.polys=[];self.ids=[]
        self.materials=[stone('Blade blue',(.089,.139,.147),.338,.74),
            stone('Splinter',(.275,.269,.224),.581,.161),
            stone('Carbonised reinforcement',(.044,.05,.046),.646),
            stone('Granite',(.147,.157,.152),.587),
            stone('Warped ribs',(.198,.242,.277),.291,.616),
            stone('Valve iron',(.061,.044,.033),.491,.632)]
        self.r=Random(9421)
    def surfaces(self,p,u,i):
        k=len(self.verts);self.verts.extend(p)
        for face in u:
            self.polys.append(tuple(k+x for x in face));self.ids.append(i)
    def bent(self,a,b,w,t,mat):
        p=Vector(a);q=Vector(b);r=(q-p).to_track_quat('Z','Y')
        corners=[v+r@V(w*i*.5,t*j*.5,0) for v in (p,q) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
        self.surfaces(corners,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)
    def rock(self,xyz,xs,ys,zs,mat,rot=None,top=False):
        r=self.r;nf=r.randint(5,9);p=[];u=[]
        for i in range(nf):
            t=2*pi*(i+r.uniform(-.222,.222))/nf
            rad=r.uniform(.9,1.1)
            for k in (-1,1):
                v=V(cos(t)*xs*rad*(1 if k==-1 else .783),
                    sin(t)*ys*rad*(1 if k==-1 else .853),k*zs*(1 if top else r.uniform(.642,1.)))
                p.append((v if rot is None else rot@v)+Vector(xyz))
            a=i*2;d=(a+2)%(nf*2);u.append((a,d,d+1,a+1))
        u.append(tuple(range(0,nf*2,2))[::-1]);u.append(tuple(range(1,nf*2,2)))
        self.surfaces(p,u,mat)
    def build(self):
        r=self.r;u=r.uniform
        for j,(x,y,h) in enumerate(SUPPORT):
            if not j==5:
                self.rock((x,y,h*.5-.006),.399,.381,h*.5+.006,r.choice([2,3,5]),top=True)
        for i in range(490):
            x=u(-.603,2.601);y=u(-10.326,-7.089)
            z=max([h for a,b,h in SUPPORT if ((a-x)/.321)**2+((b-y)/.29)**2<1.]+[.0])
            near=any(abs(a-x)<.115 and abs(b-y)<.207 for a,b,h in SUPPORT)
            g=.008+r.random()**3*(.014 if near else .145)
            self.rock((x,y,z+g*.154),g,g*u(.517,1.45),g*u(.231,.62),r.choice([0,1,2,2,2,3,3,5]),
                    Euler((u(-.344,.344),u(-.711,.711),u(-pi,pi))).to_quaternion())
        # Fractured rings run away in depth inside the lift. A right-of-centre
        # clearing is left for the actor's full animated swept volume.
        for j in range(7):
            x=.884-j*.037;y=-9.48-j*.299
            for k in range(-4,15):
                a=(k-4)*pi/13.;b=a+pi*u(.049,.083)
                p=(x+cos(a)*u(.52,.601),y+u(-.06,.06),.996+sin(a)*u(.634,.743))
                q=(x+cos(b)*u(.527,.615),y+u(-.065,.06),.996+sin(b)*u(.671,.746))
                self.bent(p,q,u(.007,.019),u(.013,.048),r.choice([0,2,0,4,5]))
            for k in range(12):
                a=u(-1.571,1.571)
                p=V(x+cos(a)*u(.486,.617),y,.971+sin(a)*u(.616,.738))
                self.bent(p,p+V(u(-.075,.076),u(-.411,-.157),u(-.103,.127)),
                      u(.005,.034),u(.005,.018),r.choice([0,2,3,4]))
        for i in range(29):
            y=u(-9.967,-9.311)
            self.bent((u(.366,.583),y,1.49+u(.085,.254)),(u(1.067,1.458),y+u(-.105,.271),u(1.391,1.781)),
                      u(.006,.023),u(.005,.035),r.choice([0,2,5]))
        # Strong narrow returns along the receding well.
        for x in [.664,.783,.903,1.174]:
            self.bent((x,-11.398,.225),(x+.013,-11.424,1.287),.031,.077,4)
        # Torn corner of the black anodised announcement frame at lens left.
        self.bent((.311,-9.437,.536),(.291,-9.441,1.382),.061,.101,5)
        self.bent((.417,-9.552,.593),(.372,-9.494,1.41),.029,.079,0)
        self.bent((2.612,-7.212,1.829),(2.959,-7.219,1.912),.068,.074,0)
        self.bent((2.327,-7.199,1.76),(2.49,-7.199,1.801),.026,.041,4)
        self.bent((2.463,-7.205,1.786),(2.55,-7.205,1.409),.013,.039,2)
        for g in range(7):
            h=.69+g*.14
            x=2.748-(h-1.004)*.211
            self.bent((x-.009,-7.179,h),(x+.013,-7.178,h+.002),.007,.009,4)
        for x in (1.946,2.283):
            self.bent((x,-7.608,.364),(x,-7.608,1.098),.012,.019,2)
        self.bent((1.929,-7.611,.629),(2.301,-7.611,.638),.012,.022,0)
        self.bent((1.911,-7.611,.962),(2.29,-7.611,.967),.012,.022,2)
        me=bpy.data.meshes.new(TITLE+'   /   Sill and bore, solid fragments')
        me.from_pydata(self.verts,[],self.polys);me.update()
        for material in self.materials:me.materials.append(material)
        me.polygons.foreach_set('material_index',self.ids)
        ob=bpy.data.objects.new(me.name,me);self.c.objects.link(ob)
        return len(self.verts)

def opening(s,c):
    changes=0
    for o in list(s.objects):
        if o.name.startswith('Severed lip'):
            # Keep the mouth jagged, move the original very thick falling liner
            # out of the live walk path and reduce the block-like square ends.
            d=max(0.,-9.34-o.location.y)
            old=.982-.137*d
            x=o.location.x-old
            o.location.x-=.131-.081*d
            if abs(x)>.126:o.location.x+=.052*(1 if x>0 else -1)
            if .19<o.location.x<.62 and .649<o.location.z<1.48 and d<.766:
                o.location.x=max(.263,o.location.x-.042)
                if o.location.z>1.171:o.location.z+=.125
                o.location.y-=.148
            if o.location.x<.343 and d<.75:
                o.location.x=.334+.081*sin(o.location.z*5.)
                o.location.y-=.191
                if .69<o.location.z<1.051:o.hide_render=True
            o.scale.x*=.714;o.scale.z*=.618
            if o.location.z<.50 and .44<o.location.x<1.05:o.location.z-=.168
            o.rotation_euler.z+=.111*sin(d*9.+o.location.z*11.)
            changes+=1
        elif o.name in ('Post','Anodized edge','Kink'):
            # Tip towards the demolished lift, not away from it.
            if o.name=='Post':
                o.rotation_euler.y=radians(-11.6);o.location.x=2.813
            elif o.name=='Anodized edge':
                o.rotation_euler.y=radians(-11.6);o.location.x=2.767
            else:
                o.rotation_euler.y=radians(14.);o.location.x=2.571
        elif o.type=='LIGHT' and 'Brass bleed' in o.name:
            o.data.energy*=.048
    # The wall unit is instanced from the debris file used by S17. Lay the
    # open struts of the damaged rack flat at the wall, keeping its cabinet.
    for hall in s.objects:
        src=hall.instance_collection
        if not src or 'Held at 975' not in src.name:continue
        for unit in list(src.all_objects):
            if 'fallen station' in unit.name:
                if unit.data.users>1:unit.data=unit.data.copy()
                for v in unit.data.vertices:
                    x,y,z=v.co
                    if y<-3.61:
                        v.co=(x-.47,-4.656+z-.048,.113-(y+4.633)*.155)
                    else:
                        v.co=(x+.16,y,.329*z)
                unit.data.update()
            if unit.name.startswith('Haze') and 'dust 0' in unit.name:
                unit.hide_render=False
                m=unit.data.materials[0]
                n=next((n for n in m.node_tree.nodes if n.type=='PRINCIPLED_VOLUME'),None)
                if n:
                    for key,factor in [('Density',.35),('Emission Strength',1.17)]:
                        a=n.inputs[key]
                        if a.is_linked:a.links[0].from_node.inputs[1].default_value*=factor
                    n.inputs['Color'].default_value=(.254,.354,.381,1.)
                    n.inputs['Emission Color'].default_value=(.204,.318,.407,1.)
            if unit.type=='LIGHT':
                for match,scale in [('honey sconce',.398),('brass counter',.463),
                       ('floor pool',.186),('through landing',.319),('south glint',.33)]:
                    if match in unit.name:unit.data.energy*=scale
    return changes

def ray_check(s):
    deps=bpy.context.evaluated_depsgraph_get()
    cam=s.camera;M=cam.matrix_world;f=480*cam.data.lens/cam.data.sensor_width
    log={}
    for x,y in ((20,20),(40,101),(71,102),(63,157),(82,141),(125,93),(218,122),
              (239,120),(253,73),(278,72),(279,92),(278,104),(277,132),(304,127),(321,118)):
        d=(M.to_quaternion()@V((x-240)/f,(100-y)/f,-1.)).normalized()
        hit,p,n,i,o,w=s.ray_cast(deps,M.translation+d*12.01,d,distance=7.)
        if hit:log[str(x)+':'+str(y)]=[o.name,[round(a,3) for a in p]]
    return log

# Visor: native extruded rails, not a surface behind the performer.
# Local units are the 960-unit housing convention in the Detect file.
PIX={'A':[14,17,17,31,17,17,17], 'B':[30,17,17,30,17,17,30],
     'C':[15,16,16,16,16,16,15], 'D':[30,17,17,17,17,17,30],
     'E':[31,16,16,30,16,16,31], 'F':[31,16,16,30,16,16,16],
     'G':[15,16,16,23,17,17,14], 'H':[17,17,17,31,17,17,17],
     'I':[14,4,4,4,4,4,14], 'J':[7,2,2,2,2,18,12],
     'K':[17,18,20,24,20,18,17], 'L':[16,16,16,16,16,16,31],
     'M':[17,27,21,21,17,17,17], 'N':[17,25,25,21,19,19,17],
     'O':[14,17,17,17,17,17,14], 'P':[30,17,17,30,16,16,16],
     'Q':[14,17,17,17,21,18,13], 'R':[30,17,17,30,20,18,17],
     'S':[15,16,16,14,1,1,30], 'T':[31,4,4,4,4,4,4],
     'U':[17,17,17,17,17,17,14], 'V':[17,17,17,17,17,10,4],
     'W':[17,17,17,21,21,21,10], 'X':[17,17,10,4,10,17,17],
     'Y':[17,17,10,4,4,4,4], 'Z':[31,1,2,4,8,16,31],
     '0':[14,17,19,21,25,17,14], '1':[4,12,4,4,4,4,14],
     '2':[14,17,1,2,4,8,31], '3':[30,1,1,14,1,1,30],
     '4':[2,6,10,18,31,2,2], '5':[31,16,16,30,1,1,30],
     '6':[14,16,16,30,17,17,14], '7':[31,1,2,4,8,8,8],
     '8':[14,17,17,14,17,17,14], '9':[14,17,17,15,1,1,14],
     '.':[0,0,0,0,0,4,4], ':':[0,4,4,0,4,4,0], '-':[0,0,0,31,0,0,0]}
class Instrument:
    def __init__(self,holder):
        self.parent=holder
        self.c=holder.users_collection[0]
        self.verts=[];self.polys=[];self.mats=[]
    def line(self,x1,y1,x2,y2,w,hue=0,z=.13):
        d=V(x2-x1,y1-y2,0)
        q=V(-d.y,d.x,0).normalized()*(w*.5)
        p=V(x1,-y1,z)
        b=len(self.verts)
        for dep in (-.006,.006):
            for v in (p-q,p+d-q,p+d+q,p+q):
                self.verts.append((v+dep*Z)*.001)
        for face in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
            self.polys.append([b+j for j in face]);self.mats.append(hue)
    def ink(self,x,y,string,height,width,hue=0):
        l=height/7;w=width/(len(string)*6-1)
        for i,c in enumerate(string):
            for j,row in enumerate(PIX.get(c,())):
                y0=y+(j+.5)*l
                l0=None
                for k,ch in enumerate(format(row,'05b')+'0'):
                    px=x+(6*i+k)*w
                    if ch=='1' and l0 is None:l0=px
                    if ch=='0' and l0 is not None:
                        self.line(l0,y0,px,y0,l*1.004,hue);l0=None
    def bake(self,name,f0,f1):
        name='Scanner   /   '+name
        me=bpy.data.meshes.new(name)
        me.from_pydata(self.verts,[],self.polys);me.update()
        for material in ['tracking','display','filament','marker']:
            me.materials.append(bpy.data.materials['Visor | '+material])
        me.polygons.foreach_set('material_index',self.mats)
        o=bpy.data.objects.new(name,me);self.c.objects.link(o)
        o.parent=self.parent
        o.visible_shadow=o.visible_diffuse=o.visible_glossy=o.visible_transmission=False
        timers(o,f0,f1)
        return o

def timers(o,f0,f1):
    o.animation_data_clear()
    for f,h in [(f0-1,True),(f0,False),(f1,False),(f1+1,True)]:
        o.hide_render=h;o.keyframe_insert(data_path='hide_render',frame=f)
        o.hide_viewport=h;o.keyframe_insert(data_path='hide_viewport',frame=f)

def instrument(s):
    track=bpy.data.objects['Detector   /   changing radius']
    for ob in list(s.objects):
        if ob.parent==track and ob.name.startswith(('VISOR | Life trace','VISOR | Lockout')):
            ob.animation_data_clear();ob.hide_viewport=True;ob.hide_render=True
        if ob.name.startswith('VISOR | Time left'):
            if ob.name.endswith('57'):
                ob.animation_data_clear();ob.hide_viewport=True;ob.hide_render=True
            elif ob.name.endswith('56'):timers(ob,1035,1054)
            elif ob.name.endswith('55'):timers(ob,1055,1074)
    track.animation_data_clear();track.rotation_euler=(0,0,0)
    rows=[(1042,288,90,.271),(1043,287,94,1.262),(1046,282,96,1.083),
          (1048,280,96,1.011),(1051,279,94.5,1.004),(1053,275,92,.961),
          (1056,262.5,85,.982),(1058,253,84,.931),(1060,239,79,1.),
          (1061,216,72,.971),(1062,200,62,.979),(1063,157,56,.71),
          (1064,105,44,.01)]
    for f in range(1042,1065):
        x,y,a=spline(f,rows)
        track.location=((x*2-355)*.001,(323-70-2*y)*.001,.000021)
        track.scale=(a,)*3
        track.keyframe_insert('location',frame=f);track.keyframe_insert('scale',frame=f)
    d=Instrument(track)
    for sd in (-1,1):
        for u in (-1,1):
            d.line(sd*67,0,sd*37,u*32,.671,0)
            d.line(sd*76,0,sd*69,u*7,.722,1)
            d.line(0,sd*65,u*5.2,sd*60,.759,0)
            d.line(sd*67,0,sd*63,u*4.27,.486,2,.145)
    d.bake('Seeker • four point hold',1043,1063)
    for name,f0,f1,text in [('Approach',1044,1053,'IDENTIFYING SUBJECT...'),('Positive',1054,1063,'SUBJECT IDENTIFIED')]:
        d=Instrument(track)
        d.ink(70,-70,text,4.31,len(text)*4.0,1)
        for y in (-59.,-53.):d.line(70,y,195,y,.51,0)
        for x in (70,195):d.line(x,-59,x,-53,.49,0)
        if f0<1050:
            d.ink(72,-45,'L  0.8022    T  0.9881    D  0.5571',2.18,90.,3)
            d.ink(72,-40,'S  0.0067    F  0.5445    R  0.0082',2.18,90.,3)
            d.ink(72,-35,'R  0.2753    H  0.9961    U  0.0093',2.18,90.,3)
        else:
            d.ink(72,-44,'IDENTITY CONFIRMED   -   EXTERNAL',2.39,78.,3)
        d.bake(name,f0,f1)
    d=Instrument(track);d.line(0,-56,121,-56,3.58,1)
    o=d.bake('Approach • confirmation',1044,1063)
    o.location.x=.072
    for f,v in ((1044,.018),(1047,.307),(1051,.68),(1054,1.),(1063,1.)):
        o.scale.x=v;o.keyframe_insert('scale',frame=f)
    return 'Segmented scanner • 04'

def apply(s,ctx):
    if ctx['take']!='Detect':return {}
    if TITLE in s:return {'stage':s[TITLE]}
    f=s.frame_current;s.frame_set(1051)
    before=ray_check(s)
    ob,col=adopt(s)
    logs=animate(s,ob)
    physical=layer(s)
    repairs=opening(s,physical)
    count=Debris(physical).build()
    lighting(physical,col)
    display=instrument(s)
    s.frame_set(1051);bpy.context.view_layer.update()
    after=ray_check(s)
    s[TITLE]=REV;s.frame_set(f);bpy.context.view_layer.update()
    return {'release':REV,'actor':ob.name,'bones':len(ob.pose.bones),'display':display,
       'cast_meshes':sum(o.type=='MESH' for o in col.all_objects),'support_vertices':count,
       'clearance':repairs,'animation':logs,'before':before,'after':after}

