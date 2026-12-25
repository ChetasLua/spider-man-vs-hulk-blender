"""Adapt the local physical Giant and Standoff meshes. Both performances are new native keys."""
from cue import *
import forge as g
import tendon
# Lid, lips, chin, brow, lower row, gaze down/up and side. Keys refer to the supplied frame numbers.
FACE=[
(2747,.017,.272,.096,.697,.015,3.,-2.),(2750,.068,.167,.073,.888,.014,3.,-2.4),
(2754,.157,.235,.12,.742,.019,3.7,-2.8),(2759,.228,.458,.284,.836,.027,4.7,-3.),
(2761,.267,.495,.296,.909,.028,5.,-3.1),(2763,.382,.304,.176,.672,.039,5.,-3.3),
(2766,.194,.513,.368,.694,.031,5.3,-4.2),(2770,.217,.619,.52,.569,.013,5.1,-4.4),
(2775,.115,.731,.569,.64,.009,5.6,-4.7),(2778,.118,.683,.417,.701,.006,5.6,-4.9),
(2779,.112,.718,.491,.732,.007,5.7,-3.6),(2784,.129,.596,.378,.852,.013,5.,-1.7),
(2787,.089,.215,.204,.784,.029,4.6,-1.1),(2790,.157,.328,.314,.861,.035,4.3,-1.3),
(2793,.225,.469,.458,.931,.009,4.1,-1.9),(2796,.379,.254,.262,.879,.023,4.5,-1.6),
(2797,.654,.185,.254,.815,.037,4.5,-1.8),(2798,.969,.114,.079,.736,.055,3.8,-2.),
(2800,1.,.223,.276,.713,.046,2.,-2.),(2802,.768,.268,.356,.633,.039,3.,-3.),
(2805,.41,.292,.413,.674,.031,4.,-3.7)]
def libraries(path,queries,dest):
    with bpy.data.libraries.load(str(path),link=False) as (a,b):
        b.collections=[next(n for n in a.collections if phrase in n) for phrase in queries]
    for c in b.collections:dest.children.link(c)
    return b.collections
def giant(scene):
    top=col(scene,'01   /   Hulk   •   reaction')
    rig,parts=libraries(ROOT.parent/'Giant'/'Giant.blend',['RIG','Relightable mesh instances'],top)
    actors=list(parts.all_objects)
    for o in rig.all_objects:o.animation_data_clear()
    def handle(prefix):return next(o for o in rig.all_objects if o.name.startswith(prefix))
    base=handle('00 | Base')
    face=handle('01 | Performance')
    throat=handle('02 | Posture')
    jaw=handle('03 | Mandible')
    upper=handle('04 | Maxilla')
    gaze=[o for o in rig.all_objects if o.name.startswith('Gaze')]
    holder=empty(top,'Giant | Centre of brow',None,.243)
    for a in [base,face,throat,jaw,upper]:
        a.location=O;a.rotation_euler=(.0,)*3;a.scale=(1.,)*3
    base.parent=holder;throat.parent=holder
    face_mesh=next(o for o in actors if 'Face   ' in o.name)
    names=[k.name for k in list(face_mesh.data.shape_keys.key_blocks)[1:]]
    for o in actors:
        if not o.data.shape_keys:continue
        data=o.data.shape_keys;data.animation_data_clear()
        for k in list(data.key_blocks)[1:]:
            if k.name not in names:continue
            j=names.index(k.name)
            for f,lips_eye,lip,chin,brow,drop,cast,drift in FACE:
                k.value=(lips_eye,min(1.,lips_eye*1.073),lip,chin,brow)[j]
                k.keyframe_insert(data_path='value',frame=f)
        action_name(data,'Hulk | '+o.name+' • surge')
    for f in ALL:
        c=C[f];point,rot=c.hulk()
        bias=interp([(2747,.176),(2778,.177),(2779,.162),(2805,.163)],f)[0]
        key(holder,f,point,c.rot,bias)
        key(base,f,O,r(z=-6.2)@c.rot.inverted_safe()@rot,1.)
        if c.A:
            tr=V((-.143,.086,-.042));turn=r(x=-4.7,y=-1.3,z=2.1)
            size=(1.163,1.086,1.168)
        else:
            xx,tilt,sway=interp([(2779,-.37,-4.,3.1),(2784,-.439,-4.7,1.9),(2787,-.521,-6.7,-3.),
                (2791,-.409,3.,-2.1),(2796,-.365,5.,-1.4),(2800,-.205,8.,4.),(2805,-.19,9.,7.)],f)
            tr=V((xx,.067,-.185));turn=r(x=-3.,y=tilt,z=sway)
            size=(1.132,1.169,1.213)
        key(throat,f,tr,turn,size)
    for f,lid,lip,chin,brow,drop,cast,drift in FACE:
        key(jaw,f,(0.,drop*1.13,-drop))
        key(upper,f,(0.,drop*.085,-drop*.186))
        for j,o in enumerate(gaze):key(o,f,None,r(x=cast,z=drift+(1.4 if j else -1.4)))
    action_name(holder,'Hulk | Facing • active shoulder')
    action_name(throat,'Hulk | Shoulder response')
    action_name(base,'Hulk | Recoil • cranium')
    for o in (holder,throat,base):linear(o)
    # Waist continuation and slack arm in the wide view.
    wide_body(top)
    print('HULK',len(actors),len(names),'expression channels',flush=True)
    return actors

def wide_body(top):
    frames=[2779,2781,2783,2785,2786,2787,2788,2789,2791,2794,2796,2799,2801,2803,2805]
    params=[(2779,596,318,2.584,604,438,2.513),(2783,596,302,2.522,611,405,2.417),
      (2785,629,330,2.483,653,434,2.371),(2787,671,354,2.473,681,482,2.361),
      (2789,683,378,2.447,666,492,2.335),(2796,651,386,2.521,627,502,2.394),
      (2800,605,363,2.633,600,512,2.446),(2805,569,342,2.679,628,484,2.483)]
    waists=[];arms=[];palms=[];digits=[[],[],[],[],[]];bands=[[] for j in range(7)]
    for f in frames:
        c=C[f];p,m=c.hulk()
        x,y,d,u,v,z=interp(params,f)
        shoulder=p+c.rot@V((.313,.256,-.225))
        elbow=c.p(x,y,d);w=c.p(u,v,z)
        arr=[p+c.rot@V((.215,.236,-.189)),shoulder,shoulder.lerp(elbow,.537),elbow,elbow.lerp(w,.321),elbow.lerp(w,.785),w]
        arms.append(tendon.limb(arr,[.082,.159,.142,.108,.125,.089,.067],[.094,.167,.146,.108,.131,.096,.076],-(c.rot@Y),56,39,.97))
        palms.append(tendon.limb([w+(c.rot@Z)*.071,w,w-c.rot@V((.01,.014,.082)),w-c.rot@V((.017,.028,.139))],
            [.049,.072,.083,.033],[.051,.087,.086,.067],-(c.rot@Y),23,27,.87))
        for j in range(5):
            p0=w+c.rot@V(((j-1.5)*.039,-.017,-.095))
            tip=p0+c.rot@V((-.031,-.103,-.102))+V((.035*(j/4.),0,.006*j))
            if j==4:p0=w+c.rot@V((-.052,-.026,-.048));tip=p0+c.rot@V((-.031,-.081,-.093))
            digits[j].append(tendon.limb([p0,p0+c.rot@V((-.014,-.038,-.107)),tip,tip+c.rot@V((.022,-.034,.029))],[.024,.025,.021,.009],[.026,.029,.023,.008],-(c.rot@Y),20,16,.42))
        mid=p+c.rot@V((-.147,.235,-.34))
        down=unit(c.rot@V((-.097,-.023,-1.)))
        waist=tendon.limb([mid+down*t for t in (.0,.11,.21,.348,.43,.622,.803,.913,.963)],
            [.158,.219,.257,.237,.211,.191,.174,.169,.12],[.218,.402,.476,.447,.39,.332,.293,.297,.221],
            -(c.rot@Y),58,72,1.43)
        waists.append(waist)
        for j in range(7):
            t=np.linspace(-.81,.784,36)+j*.037
            q=mid+down*(.21+j*.055)
            line=np.asarray([q+c.rot@V((.426*np.sin(a),-.277*np.cos(a),-.099*np.sin(a)+.012*np.cos(2.*a+2*j))) for a in t])
            bands[j].append(tendon.line(line,.0014+.00029*math.sin(j*7.),5))
    web=g.material('Pressure | old web fibres',(.299,.344,.304),.11,.478)
    for name,states,m in [('Waist',waists,tendon.SKIN),('Left arm',arms,tendon.SKIN),('Left palm',palms,tendon.SKIN)]+[('Finger.L  '+str(i+1),v,tendon.SKIN) for i,v in enumerate(digits)]+[('Torn strand  '+str(i+1),v,web) for i,v in enumerate(bands)]:
        a,b=states[0].shape[:2];o=mesh(top,'Hulk  |  '+name,states[0],rings(a,b),m)
        if m!=web:tendon.attr(o,states[0])
        samples(o,frames,states);hide_outside(o,2779,2805)

def dress(model,rig):
    # The enclosed fingers are concealed only while inside the mechanical sleeve.
    # The original FK fingers remain underneath and release normally after the flash.
    seen=set()
    for o in list(model.all_objects):
        if o==rig or o.type!='MESH':continue
        if any(t in o.name for t in ('Seamless','Suit •')):
            weights=np.zeros(len(o.data.vertices),dtype='f')
            excluded=[]
            groups={q.index:q.name for q in o.vertex_groups}
            for v in o.data.vertices:
                score=0.;arm=0.
                for index in v.groups:
                    name=groups.get(index.group,'')
                    if name.endswith('.R') and name.split('.')[0] in ['Hand','Thumb','Index','Middle','Ring','Little']:
                        score+=index.weight
                    if name in ['Forearm.R','UpperArm.R']:arm+=index.weight
                if score>.498:excluded.append(v.index)
                if arm>0 and v.co.y<.031:
                    weights[v.index]=min(1.,arm*1.22)*min(1.,max((.03-v.co.y)/.031,0.))
            if excluded:
                group=o.vertex_groups.new(name='GX | Enclosed digits')
                group.add(excluded,1.,'REPLACE')
                mask=o.modifiers.new('Under cuff until release','MASK');mask.vertex_group=group.name;mask.invert_vertex_group=True
                for f,v in [(2779,True),(2798,True),(2799,False),(2805,False)]:
                    mask.show_render=v;mask.show_viewport=v;mask.keyframe_insert(data_path='show_render',frame=f);mask.keyframe_insert(data_path='show_viewport',frame=f)
            if 'Seamless' in o.name:
                att=o.data.attributes.new('Arm facing','FLOAT','POINT');att.data.foreach_set('value',weights)
        for slot in o.material_slots:
            ma=slot.material
            if ma is None or ma in seen or not ma.node_tree:continue
            seen.add(ma)
            nodes=ma.node_tree.nodes;wire=ma.node_tree.links.new
            output=next(n for n in nodes if n.type=='OUTPUT_MATERIAL')
            src=output.inputs['Surface'].links[0].from_socket
            x,y=output.location
            shade=nodes.new('ShaderNodeMixShader');shade.location=(x+179,y)
            bs=nodes.new('ShaderNodeBsdfDiffuse');bs.location=(x-108,y-402)
            bs.inputs['Color'].default_value=(.012,.009,.013,1.)
            shade.inputs[0].default_value=.624 if 'Eyes' not in o.name else .753
            wire(src,shade.inputs[1]);wire(bs.outputs[0],shade.inputs[2])
            end=shade.outputs[0]
            if 'Seamless' in o.name:
                attr=nodes.new('ShaderNodeAttribute');attr.attribute_name='Arm facing';attr.location=(x+49,y-829)
                side=nodes.new('ShaderNodeMixShader');side.location=(x+478,y)
                m=nodes.new('ShaderNodeBsdfPrincipled');m.location=(x+45,y-544)
                m.inputs['Base Color'].default_value=(.016,.107,.154,1.);m.inputs['Roughness'].default_value=.531
                wire(attr.outputs['Fac'],side.inputs[0]);wire(end,side.inputs[1]);wire(m.outputs[0],side.inputs[2])
                end=side.outputs[0]
            output.location=(x+738,y);wire(end,output.inputs['Surface'])

def wearer(scene):
    parent=col(scene,'04   /   Spider-Man   •   snapback')
    model,=libraries(ROOT.parent/'Standoff'/'Standoff.blend',['/   Spider-Man'],parent)
    model.name='Body   /   FK reprise'
    rig=next(o for o in model.all_objects if o.type=='ARMATURE')
    rig.animation_data_clear();rig.location=O;rig.rotation_euler=(0.,0.,0.);rig.scale=(1.,)*3
    rig.name='S58  |  Spider-Man • physical'
    rig['Source performance']='Shot 58 • 2779–2805  |  brace, twist, release'
    dress(model,rig)
    for o in list(model.all_objects):
        if o!=rig:hide_outside(o,2799 if any(t in o.name for t in ['Web shooters','Glove.R','Glove web.R']) else 2779,2805)
    for pb in rig.pose.bones:
        pb.matrix_basis=Matrix.Identity(4);pb.rotation_mode='QUATERNION'
    rest=rig.data.bones
    prev={}
    def restdir(name):return unit(rest[name].tail_local-rest[name].head_local)
    axis=restdir('Hand.R');dorsal=unit((-Y).cross(axis))*-1.
    glove_basis=Matrix((axis,dorsal.cross(axis),dorsal)).transposed()
    for f in B:
        c=C[f];D={}
        def at(name,pt,rot,scale=1.):
            D[name]=Matrix.Translation(pt)@rot.to_4x4()@Matrix.Scale(scale,4)@Matrix.Translation(-rest[name].head_local)
        def aim(name,p,t):
            delta=t-p;ratio=delta.length/rest[name].length
            rot=restdir(name).rotation_difference(delta).to_matrix()
            if name=='Forearm.R':rot=Quaternion(unit(delta),deg(152.)).to_matrix()@rot
            at(name,p,rot)
        def point(name):
            return D[rest[name].parent.name]@rest[name].head_local
        x,y,d,tilt,roll,yaw=c.spider
        q=c.p(x,y,d)
        headR=c.rot@r(tilt+3.,roll,yaw-33.1)
        torso_ang=interp([(2779,-4.,-8.,-48.),(2784,-3.,-8.,-51.),(2787,3.,2.,-39.),
            (2789,5.,9.,-44.),(2792,37.,2.,-47.),(2794,44.,-1.,-49.),(2796,38.,-1.,-51.),(2799,6.,21.,-2.),(2803,-15.,42.,7.)],f)
        torsoR=c.rot@r(*torso_ang)
        # Head origin at base of skull. The shoulder line follows the independently twisted chest.
        head_size=interp([(2779,.799),(2784,.821),(2787,.872),(2791,.879),(2796,.88),(2803,.897)],f)[0]
        headBase=q-headR@V((0.,-.004,.107*head_size))
        neckpoint=headBase-torsoR@(rest['Head'].head_local-rest['Neck'].head_local)
        pelvis=neckpoint+torsoR@(rest['Pelvis'].head_local-rest['Neck'].head_local)
        at('Pelvis',pelvis,torsoR)
        for name in ('Spine','Chest','Neck'):at(name,point(name),torsoR)
        at('Head',headBase,headR,head_size)
        for side in ['.R','.L']:
            name='Clavicle'+side;at(name,point(name),torsoR)
        shoulder=point('UpperArm.R')
        wrist,weapon=c.weapon()
        elbow_xyz=interp([(2779,824,388,.927),(2782,822,369,.921),(2785,724,353,.875),
            (2787,612,374,.875),(2789,555,438,1.036),(2791,587,474,.954),
            (2794,592,467,.942),(2796,583,459,.901),(2799,641,441,.836),
            (2801,845,482,.693),(2805,1417,808,.45)],f)
        elbow=c.p(*elbow_xyz)
        if f>=2799:
            wrist=c.p(*interp([(2798,447,361,1.082),(2799,502,357,1.011),(2800,636,387,.931),
                (2801,834,401,.789),(2802,1088,457,.654),(2805,1383,789,.442)],f))
        aim('UpperArm.R',shoulder,elbow);aim('Forearm.R',elbow,wrist)
        at('Hand.R',wrist,weapon@glove_basis.inverted_safe())
        shoulder=point('UpperArm.L')
        elbow=shoulder+c.rot@V((.24,-.188,-.025))
        aim('UpperArm.L',shoulder,elbow)
        aim('Forearm.L',elbow,elbow+c.rot@V((.20,-.136,-.052)))
        for name in D:
            b=rest[name];basis=b.matrix_local.copy()
            rel=(D[b.parent.name].inverted_safe()@D[name]) if b.parent else D[name]
            local=basis.inverted_safe()@rel@basis
            pb=rig.pose.bones[name];quat=local.to_quaternion()
            if name in prev and quat.dot(prev[name])<0:quat.negate()
            prev[name]=quat.copy();pb.rotation_quaternion=quat;pb.location=local.to_translation()
            pb.keyframe_insert(data_path='rotation_quaternion',frame=f,group=name)
            if name in ['Pelvis','Forearm.R','Hand.R','Forearm.L','Head']:
                pb.keyframe_insert(data_path='location',frame=f,group=name)
            if name=='Head':pb.scale=local.to_scale();pb.keyframe_insert(data_path='scale',frame=f,group=name)
        for digit in ['Index','Middle','Ring','Little','Thumb']:
            for j in range(3):
                name=digit+'.0'+str(j+1)+'.R';pb=rig.pose.bones[name]
                b=rest[name];rot=Matrix.Rotation(deg((51.,76.,59.)[j]*(.76 if digit=='Thumb' else 1.)*(1.-.53*soft((f-2799)/2.5))),3,Vector((0,-1,0)))
                ori=b.matrix_local.to_3x3()
                pb.rotation_quaternion=(ori.inverted_safe()@rot@ori).to_quaternion()
                pb.keyframe_insert(data_path='rotation_quaternion',frame=f,group=name)
    action_name(rig,'Spider-Man | brace / unseat / fall')
    linear(rig)
    print('SPIDER',len(rig.pose.bones),'FK bones',flush=True)
    return model

