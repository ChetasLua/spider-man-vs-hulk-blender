"""Chest, emblem, acting and geared arm follow the visible shoulder line and cartridge."""
from stage import *
import attach
# Reference collar x/y, depth behind cranium, pitch, image roll and yaw; screen-left arm extends to the GX mount.
TORSO=[
 (2702,455,351,.194,25.,-13.,12.),(2704,478,332,.183,24.,-12.,9.),
 (2706,534,269,.163,23.,-17.,7.),(2707,576,229,.158,15.,-19.,3.),
 (2709,616,191,.157,11.,-13.,3.),(2711,596,201,.161,11.,-12.,6.),
 (2713,560,262,.164,19.,-10.,9.),(2715,534,338,.167,29.,-10.,7.),
 (2716,546,346,.174,33.,-8.,8.),(2718,572,307,.19,31.,-9.,6.),
 (2719,579,289,.202,26.,-9.,5.),(2720,584,290,.189,27.,-9.,5.),
 (2722,588,342,.181,31.,-9.,7.),(2723,584,371,.182,33.,-8.,5.),
 (2725,599,406,.167,18.,-9.,6.),(2727,582,402,.158,16.,-8.,5.),
 (2729,549,382,.151,13.,-8.,6.),(2731,519,375,.156,12.,-7.,6.),
 (2734,521,397,.158,8.,-7.,6.),(2737,541,386,.151,8.,-7.,6.),
 (2740,550,383,.149,9.,-6.,5.),(2743,552,397,.151,10.,-5.,5.),(2746,552,402,.151,11.,-3.,6.)]
LEFT=[
 (2702,778,556,1.42,919,695,1.397),(2705,843,391,1.369,966,541,1.267),
 (2707,885,250,1.238,1072,313,1.14),(2709,921,248,1.219,1133,267,1.137),
 (2712,894,328,1.246,1068,396,1.168),(2715,928,391,1.285,1128,451,1.208),
 (2718,919,367,1.263,1118,475,1.256),(2722,903,437,1.227,1086,513,1.148),
 (2726,893,476,1.164,1079,562,1.019),(2729,941,409,1.142,1149,550,1.026),
 (2731,960,427,1.119,1149,589,1.301),(2737,953,483,1.133,1105,642,1.354),
 (2740,925,514,1.142,1012,693,1.183),(2746,882,577,1.212,961,808,1.247)]
GEAR_KEYS=[
 (2702,.928,.154,.041,.764),(2705,.917,.241,.046,.937),(2709,.863,.163,.054,.913),
 (2712,.919,.234,.043,.685),(2716,.983,.137,.031,.427),(2719,.948,.132,.022,.911),
 (2722,.921,.162,.037,1.),(2724,.899,.099,.048,.851),(2727,.922,.121,.036,.984),
 (2732,.904,.084,.039,.952),(2737,.937,.091,.027,.863),(2742,.946,.071,.033,.849),
 (2746,.921,.061,.035,.647)]
def acting(sc):
    with bpy.data.libraries.load(str(D.parent/'Standoff'/'Standoff.blend'),link=False) as (a,b):
        b.collections=[next(n for n in a.collections if '/   Spider-Man' in n)]
    model=b.collections[0];sc.collection.children.link(model)
    model.name='03   /   Spider-Man • pull and recover'
    rig=next(o for o in model.all_objects if o.type=='ARMATURE')
    rig.animation_data_clear();rig.location=O;rig.rotation_euler=(0.,0.,0.);rig.scale=(1.,)*3
    rig.name='RIG | Shoulder line';rig['Independent take']='S56 • 2702–2746'
    for o in list(model.all_objects):
        if o.type!='MESH':continue
        if any(t in o.name for t in ('Mask','Eyes','Glove.R','Glove web.R','Web shooters')):
            bpy.data.objects.remove(o,do_unlink=True)
            continue
        # Only the head form is replaced, with the fitted Mask optical rig.
        if 'Seamless' in o.name:
            # The costume changes to deep blue below the deltoid, without the distant double's red forearm bands.
            m=o.data
            w=np.empty(3*len(m.vertices),dtype='f');m.vertices.foreach_get('co',w)
            xyz=w.reshape(-1,3);u=np.abs(xyz[:,0])
            if m.attributes.get('tone'):
                t=np.empty(len(xyz),dtype='f')
                m.attributes['tone'].data.foreach_get('value',t)
                t=np.where((u>.316)&(xyz[:,2]>.862),.0,t)
                t=np.where((u<.261)&(u>.159)&(xyz[:,2]>1.32),1.,t)
                m.attributes['tone'].data.foreach_set('value',np.asarray(t,dtype='f'))
            print('TORSO',o.name,len(o.data.vertices),[m.type for m in o.modifiers],flush=True)
    prev={};rest=rig.data.bones
    for pb in rig.pose.bones:
        pb.matrix_basis=Matrix.Identity(4);pb.rotation_mode='QUATERNION'
    def axis(name):return unit(rest[name].tail_local-rest[name].head_local)
    hand=axis('Hand.R');back=unit(Y.cross(hand))
    bearing=Matrix((hand,back.cross(hand),back)).transposed()
    for f in T:
        c=VIEW[f];poses={}
        def apply(name,p,R):
            poses[name]=Matrix.Translation(p)@R.to_4x4()@Matrix.Translation(-rest[name].head_local)
        def aim(name,x,y,roll=0.):
            direct=unit(y-x);a=axis(name).rotation_difference(direct).to_matrix()
            apply(name,x,Quaternion(direct,deg(roll)).to_matrix()@a)
        def point(name):
            return poses[rest[name].parent.name]@rest[name].head_local
        x,y,d,a,b,gam=interp(TORSO,f)
        frame=c.rot@r(a,b,gam)
        y+=interp([(2702,33.),(2706,37.),(2709,47.),(2713,34.),(2716,29.),(2719,33.),(2723,37.),(2728,34.),(2735,37.),(2740,39.),(2746,32.)],f)[0]
        neck=c.p(x,y,c.d+d)
        pelvis=neck+frame@(rest['Pelvis'].head_local-rest['Neck'].head_local)
        base=c.head+c.turn@V((.0,.024,-.058))
        apply('Pelvis',pelvis,frame)
        for j in ('Spine','Chest'):apply(j,point(j),frame)
        aim('Neck',neck,base)
        apply('Head',base,c.turn)
        for j in ['Clavicle.L','Clavicle.R']:apply(j,point(j),frame)
        shoulder=point('UpperArm.R')
        aim('UpperArm.R',shoulder,c.elbow,12.)
        aim('Forearm.R',c.elbow,c.wrist,-9.)
        apply('Hand.R',c.wrist,c.bearing@bearing.inverted_safe())
        x,y,d,u,v,z=interp(LEFT,f)
        shoulder=point('UpperArm.L');elbow=c.p(x,y,d);wrist=c.p(u,v,z)
        aim('UpperArm.L',shoulder,elbow,-21.)
        aim('Forearm.L',elbow,wrist,-16.)
        aim('Hand.L',wrist,wrist+c.rot@V((.142,.029,-.014)))
        for name,M in poses.items():
            b=rest[name];bind=b.matrix_local
            rel=(poses[b.parent.name].inverted_safe()@M) if b.parent else M
            local=bind.inverted_safe()@rel@bind
            pb=rig.pose.bones[name];q=local.to_quaternion()
            if name in prev and q.dot(prev[name])<0.:q.negate()
            prev[name]=q.copy();pb.rotation_quaternion=q;pb.location=local.to_translation()
            pb.keyframe_insert(data_path='rotation_quaternion',frame=f,group=name)
            pb.keyframe_insert(data_path='location',frame=f,group=name)
        for finger in ('Thumb','Index','Middle','Ring','Little'):
            for j in range(3):
                name=finger+'.0'+str(j+1)+'.R'
                m=rest[name].matrix_local.to_3x3()
                drv=Matrix.Rotation(deg([49.,67.,51.][j]),3,V((0.,-1.,0.)))
                pb=rig.pose.bones[name];pb.rotation_quaternion=(m.inverted_safe()@drv@m).to_quaternion()
    action_name(rig,'Body | Webbed wrist • resisted haul');linear(rig)
    # Matrix constraint binds to the same animated hand socket, avoiding a second motion track.
    mount,control,module=attach.standoff(rig,side='R',scene=sc,link=False)
    mount.users_collection[0].name='04   /   GX • live wrist coupling'
    attach.release_action(control)
    for f,d,j,s,ch in GEAR_KEYS:
        for k,v in zip(('deploy','jaw','grip','charge','panel'),(d,j,s,ch,1.)):
            control[k]=float(v);control.keyframe_insert(data_path='["'+k+'"]',frame=f)
    action_name(control,'GX | restraint • S56')
    print("PERFORMANCE",len(rig.pose.bones),[o.name for o in model.all_objects],flush=True)
    return rig,model
def register(sc,model,control):
    objects=[o for o in model.all_objects if any(a in o.name for a in ('Seamless','Crest','Suit •'))]
    finish.calibrate(sc,objects,[
        (2709,SRC/'chest2709.png',(264,138,960,470),[(2702,.19),(2705,.25),(2707,.58),(2709,.847),(2711,.62),(2715,.0),(2746,.0)],.989),
        (2737,SRC/'chest2737.png',(196,291,960,470),[(2702,.291),(2706,.0),(2714,.0),(2717,.247),(2721,.23),(2726,.377),(2732,.613),(2737,.84),(2743,.674),(2746,.45)],.977)
    ],control,'Shoulder')
