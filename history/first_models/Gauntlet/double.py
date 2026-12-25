"""Independent S20 FK performance. Append the project's native actor; no shot animation imported."""
from forge import *
import random
import numpy as np

# Pelvis XYZ, pitch/lean/yaw, R and L wrist targets, R and L planted heel targets.
# These guides follow the 1120–1150 reverse-floor shot, not the separate S01 action.
POSTURES=[
 (1120,(.08,.13,.224),(12,-11,21),(-.254,.077,.172),(-.347,-.278,.851),(-.445,-.745,.144),(.326,-.314,.082)),
 (1123,(.059,.09,.276),(29,-16,38),(-.251,-.035,.132),(.266,-.328,.69),(-.442,-.485,.079),(.369,-.206,.079)),
 (1127,(.043,.079,.532),(27,-39,6),(-.332,-.141,.154),(.567,-.016,.861),(-.257,-.203,.08),(.411,-.138,.08)),
 (1130,(.003,.057,.643),(27,-16,9),(-.39,-.432,.796),(.429,.018,.631),(-.406,-.15,.08),(.35,-.098,.08)),
 (1134,(-.028,.022,.815),(12,-6,1),(-.34,-.383,1.155),(.415,.138,.992),(-.369,-.079,.08),(.334,-.052,.08)),
 (1137,(-.026,0,.87),(8,-12,-7),(-.211,-.529,1.434),(.322,-.058,1.163),(-.365,-.082,.08),(.334,-.048,.08)),
 (1139,(-.025,-.032,.878),(6,-10,-12),(-.149,-.596,1.382),(.357,-.104,1.161),(-.375,-.084,.08),(.341,-.066,.08)),
 (1141,(-.058,-.042,.876),(4,-5,4),(-.111,-.523,1.46),(.404,-.215,1.168),(-.372,-.111,.08),(.319,-.096,.08)),
 (1143,(-.079,-.071,.841),(1,-4,7),(.033,-.398,1.558),(.192,-.317,1.33),(-.367,-.137,.08),(.296,-.114,.08)),
 (1145,(-.083,-.08,.863),(-2,-4,16),(.046,-.361,1.612),(.144,-.365,1.56),(-.372,-.146,.08),(.219,-.098,.106)),
 (1146,(-.071,-.081,.878),(-2,-3,7),(-.126,-.305,1.522),(.167,-.346,1.59),(-.378,-.144,.08),(.221,-.092,.098)),
 (1147,(-.063,-.077,.879),(1,-1,-6),(-.323,-.304,1.408),(.188,-.301,1.429),(-.353,-.153,.08),(.219,-.079,.08)),
 (1148,(-.036,-.059,.879),(3,-3,-11),(-.507,-.19,1.275),(.357,-.237,1.158),(-.293,-.19,.089),(.219,-.076,.08)),
 (1150,(-.013,-.098,.872),(5,-3,-18),(-.563,-.273,1.197),(.375,-.18,.929),(-.288,-.284,.12),(.231,-.078,.08))]

def guides(frame):
    if frame<=POSTURES[0][0]:return [V(a) for a in POSTURES[0][1:]]
    if frame>=POSTURES[-1][0]:return [V(a) for a in POSTURES[-1][1:]]
    k=max(i for i,row in enumerate(POSTURES) if row[0]<=frame)
    a,b=POSTURES[k],POSTURES[k+1];t=(frame-a[0])/(b[0]-a[0])
    return [V(i).lerp(V(j),t) for i,j in zip(a[1:],b[1:])]

def solve(actor,f):
    rest=actor.data.bones
    D={}
    pelvis,spine,wr,wl,ar,al=guides(f)
    p,l,yaw=spine
    def anchor(name):
        b=rest[name];return D[b.parent.name]@b.head_local
    def transform(name,rot,pos=None):
        head=rest[name].head_local
        if pos is None:pos=anchor(name)
        D[name]=Matrix.Translation(pos)@rot.to_4x4()@Matrix.Translation(-head)
    def orient(name,direction):
        b=rest[name]
        rot=(b.tail_local-b.head_local).rotation_difference(direction).to_matrix()
        transform(name,rot)
    def two(A,B,target,pole):
        pos=anchor(A);v=target-pos
        r=rest[A].length;s=rest[B].length
        aim=v.normalized();d=min(max(v.length,abs(r-s)+.001),r+s-.001)
        centre=(d*d+r*r-s*s)/(2*d)
        ortho=unit(V(pole)-aim*V(pole).dot(aim))
        elbow=pos+aim*centre+ortho*sqrt(max(0.,r*r-centre*centre))
        orient(A,elbow-pos);orient(B,pos+aim*d-elbow)
    transform('Pelvis',R(x=.48*p,y=.4*l,z=.58*yaw),pelvis)
    transform('Spine',R(x=p,y=l,z=.85*yaw))
    transform('Chest',R(x=p*1.1,y=l,z=yaw))
    transform('Neck',R(x=9.+.68*p,y=.57*l,z=-3.+.6*yaw))
    transform('Head',R(x=14.+.31*p,y=.43*l,z=-5.+.39*yaw))
    for s,ws,foot in [(-1,wr,ar),(1,wl,al)]:
        side='.L' if s==1 else '.R'
        transform('Clavicle'+side,R(x=p,y=l,z=yaw))
        pole=(s*.77,.39,-.66 if f<1144 else -.122)
        two('UpperArm'+side,'Forearm'+side,ws,pole)
        v=anchor('Hand'+side)-anchor('Forearm'+side)
        if s<0 and 1137<=f<=1144:v=V((.104,-.847,.088))
        orient('Hand'+side,v)
        two('Thigh'+side,'Shin'+side,foot,(s*.577,-.84,.82 if f<1133 else .22))
        transform('Foot'+side,R(x=(17. if s<0 and f in [1149,1150] else 0.),z=s*(28. if f>1132 else 43.)))
    tip=D['Hand.R']@rest['Hand.R'].tail_local
    return D,tip

def append_actor(scene):
    source=HERE.parent/'Standoff'/'Standoff.blend'
    if not source.exists():raise FileNotFoundError('Place the companion Standoff.blend at '+str(HERE.parent/'Standoff'))
    with bpy.data.libraries.load(str(source),link=False) as (a,b):
        b.collections=[next(q for q in a.collections if q.endswith('/   Spider-Man'))]
    c=b.collections[0];c.name='07  /  Pickup • Spider-Man'
    scene.collection.children.link(c)
    arm=next(q for q in c.all_objects if q.type=='ARMATURE')
    arm.animation_data_clear();arm.name='S20 | Spider-Man • FK'
    arm.location=(.671,6.318,0.);arm.rotation_euler=(0,0,0);arm.scale=(1,1,1)
    arm['Source performance']='S20 • 1120 to 1150. Local FK from independent hand, heel and spine guide keys.'
    arm['Contact note']='Shot-specific floor take. Far-lane foot positions inferred from the reverse view.'
    for pb in arm.pose.bones:
        pb.rotation_mode='QUATERNION';pb.matrix_basis=Matrix.Identity(4)
    last={};tips={}
    for f in range(1120,1151):
        D,tip=solve(arm,f);tips[f]=arm.location+tip
        for name,delta in D.items():
            b=arm.data.bones[name];rt=b.matrix_local.copy()
            rel=D[b.parent.name].inverted_safe()@delta if b.parent else delta
            basis=rt.inverted_safe()@rel@rt
            q=basis.to_quaternion()
            if name in last and last[name].dot(q)<0:q.negate()
            last[name]=q.copy()
            pb=arm.pose.bones[name];pb.rotation_quaternion=q
            pb.keyframe_insert(data_path='rotation_quaternion',frame=f,group=name)
            if name=='Pelvis':
                pb.location=basis.to_translation()
                pb.keyframe_insert(data_path='location',frame=f,group=name)
    arm.animation_data.action.name='S20 • rise / cast / recoil'
    print('ACTOR',source.name,len(arm.pose.bones),'bones',len(c.all_objects),'parts',flush=True)
    return tips

def strand(start,end,f):
    reach={1138:.01,1139:.22,1140:.54,1141:.81}.get(f,1.)
    slack={1138:.04,1139:.36,1140:.784,1141:.978,1142:1.,1143:.761,1144:.135,1145:.02}.get(f,.004)
    axial=np.array(end)-np.array(start)
    pts=[];faces=[]
    N=79;m=4
    for j in [0,1,2]:
        u=np.linspace(0,reach,N)
        p=np.asarray(start)[None,:]+u[:,None]*axial
        f2=(1-u)*4*u
        p[:,0]+=slack*f2*(.537+.392*np.sin(3*pi*u+f*.431))
        p[:,2]+=slack*f2*(.089+.309*np.sin(4.9*pi*u-1.06))*np.sin(u*pi)
        if j:
            p[:,0]+=.0046*np.cos(36*u+1.72*j)*f2
            p[:,2]+=.0045*np.sin(43*u+2.94*j)*f2
        r=(.00104 if not j else .000333)*(.84+np.sin(38*u+.36)*.12+.73*np.exp(-u*5))
        for i in range(N):
            for k in range(m):
                a=TAU*k/m
                pts.append(p[i]+np.array([cos(a)*r[i],0.,sin(a)*r[i]]))
                if i<N-1:
                    v=i*m+j*N*m+k;w=i*m+j*N*m+(k+1)%m
                    faces.append((v,w,w+m,v+m))
    return np.array(pts),faces
def performer(scene,poses):
    tips=append_actor(scene)
    ma=material('S20 | Web • triple filament',(.352,.408,.387),.26,.433,glow=((.467,.613,.72),.053))
    c=col('08  /  Web • 13 sampled curves',scene.collection)
    table={f:(q,(u,v,w)) for f,q,u,v,w in poses}
    data=[]
    for f in range(1138,1151):
        k=max(q for q in table if q<=f)
        pos,rot=table[k]
        end=pos+R(*rot)@V((.004,0,.088))
        p,faces=strand(tips[f],end,f);data.append(p)
    me=bpy.data.meshes.new('S20 | Filament');me.from_pydata(data[0].tolist(),[],faces)
    me.materials.append(ma);me.update()
    ob=bpy.data.objects.new('S20 | Shot line',me);c.objects.link(ob)
    ob.shape_key_add(name='Basis')
    for j,p in enumerate(data[1:]):
        f=1139+j
        k=ob.shape_key_add(name='Cast %04d'%f,from_mix=False)
        k.data.foreach_set('co',p.astype('f').ravel())
        for t,v in [(f-1,0.),(f,1.),(f+1,0.)]:
            k.value=v;k.keyframe_insert(data_path='value',frame=t)
    for f,state in [(1138,True),(1139,False)]:
        ob.hide_render=state;ob.hide_viewport=state
        ob.keyframe_insert(data_path='hide_render',frame=f);ob.keyframe_insert(data_path='hide_viewport',frame=f)

