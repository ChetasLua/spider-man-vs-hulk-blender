"""Articulated woven gauntlet liners. Native eighteen-bone hand with 15 phalanges.
Design stations are in millimetres, converted to SI at the skin bind.
"""
from stage import *
TAGS=['Index','Middle','Ring','Little','Thumb']
DIMS=[
    (96.,-28.2,.4,10.01,[37.,26.,21.4]),(99.,-8.45,1.67,10.08,[39.,28.1,22.]),
    (94.2,11.82,.91,9.78,[36.,25.4,21.2]),(85.9,31.24,-.98,8.61,[31.91,19.4,18.2]),
    (34.1,-28.21,-7.07,12.38,[40.,29.8,24.7])]
# Longitudinal section: distance, half width, depth radius, offset, dorsal offset.
PALM=np.asarray([
    (-489,49.8,48.6,4.1,-7.),(-414,52.1,51.7,5.3,-4.3),(-312,50.7,48.9,4.4,-1.7),
    (-271,47.4,45.6,3.,2.1),(-235,48.6,44.1,2.43,2.41),(-177,43.8,39.6,1.67,1.16),
    (-129,40.1,35.4,.38,.37),(-81,34.8,29.5,-.51,-.41),(-51,32.6,24.6,-.84,-.47),
    (-24,32.,22.9,-.35,-.19),(-8,31.3,21.46,.0,-.21),(-3,31.21,21.26,.26,-.37),
    (3.9,31.68,21.62,.38,-.23),(11.2,33.41,21.09,-.37,-.29),(20.1,38.71,20.81,-1.36,-.37),
    (29.1,42.11,20.21,-1.96,-.67),(39.3,43.32,19.83,-2.23,-1.04),(48.,42.18,18.13,-1.52,-.41),
    (64.,41.28,15.66,.04,-.07),(74.6,41.49,14.61,.51,.61),(83.1,41.84,13.61,1.11,.84),
    (88.9,40.,12.7,1.41,.68),(93.7,36.4,10.86,.09,.23),(99.9,28.,7.21,-1.96,-1.8),
    (103.7,15.33,4.22,-3.26,-2.91),(104.9,6.04,1.06,-5.4,-2.66)])
def stretch(s,ex):return np.sign(s)*(np.abs(s)**ex)
def palm(x,a,hand,pad=.0):
    x,a=np.broadcast_arrays(x,a)
    w,h,y,z=[np.interp(x,PALM[:,0],PALM[:,j]) for j in (1,2,3,4)]
    ex=.877-.244*np.clip((x-3.)/71.,0.,1.)
    ca,sa=stretch(np.cos(a),ex),stretch(np.sin(a),ex)
    sy=y+(w+pad)*ca
    sz=z+(h+pad)*sa
    for t,q in [(k[1],k[0]) for k in DIMS[:4]]:
        sz+=np.exp(-((sy-t)/7.29)**2)*np.maximum(0.,sa)*(1.71*np.exp(-((x-q+12.1)/11.3)**2)+.73*np.exp(-((x-58.)/36.)**2))
    sz-=3.391*np.exp(-((x-39.)/26.4)**2-((sy+21.)/14.2)**2)*np.maximum(.0,-sa)
    return np.stack([x,hand*sy,sz],axis=-1)
def digit(x,a,hand,j,pad=.0):
    x,a=np.broadcast_arrays(x,a)
    dx,y,z,rad,l=DIMS[j]
    k,l2,L=np.cumsum(l)
    ids=[-10.,-6.,.0,k*.26,k*.67,k-3.,k-.31,k+1.,k+4.9,l2-4.1,l2-.91,l2+.71,l2+4.21,L-8.9,L-6.1,L-2.93,L-.7,L]
    fac=[.52,.93,1.13,1.112,1.021,1.037,1.046,.989,1.021,.94,.93,.895,.914,.894,.851,.695,.367,.083]
    if j==4:ids=[-14.,-9.,.0,k*.26,k*.67,k-3.,k-.31,k+1.,k+4.9,l2-4.1,l2-.91,l2+.71,l2+4.21,L-8.9,L-6.1,L-2.93,L-.7,L];fac[:5]=[.47,.96,1.312,1.319,1.215]
    r=rad*np.interp(x,ids,fac)
    sy=hand*(y+(r+pad)*stretch(np.cos(a),.948))
    p=1.+.106*np.cos(x*.081)+.076*(j==4)
    sz=z+(.939*r*p+pad)*stretch(np.sin(a),.949)+.47*np.exp(-((x-k)/6.7)**2)
    return np.stack([x+dx,sy,sz],axis=-1)
def weave():
    m=mat('Glove | Deep carmine • knit',(.343,.011,.018),.028,.533,.689,.000054,2968.,.009)
    if m.get('woven'):return m
    m['woven']=True
    t=m.node_tree;n=t.nodes;w=t.links.new
    def N(kind,x,y):
        p=n.new('ShaderNode'+kind);p.location=(x,y);return p
    bs=n.get('Principled BSDF');bs.inputs['Specular IOR Level'].default_value=.274
    src=N('Attribute',-2111,-114);src.attribute_name='Weft'
    for p in n:
        if p.type=='TEX_NOISE':w(src.outputs['Vector'],p.inputs[0])
    a=N('VectorMath',-1714,-449);a.operation='MULTIPLY';a.inputs[1].default_value=(1.15,1.,.84)
    w(src.outputs['Vector'],a.inputs[0])
    cells=N('TexVoronoi',-1381,-586);cells.feature='DISTANCE_TO_EDGE';cells.voronoi_dimensions='3D'
    cells.inputs['Scale'].default_value=306.;cells.inputs['Randomness'].default_value=.351
    w(a.outputs[0],cells.inputs[0])
    band=N('MapRange',-1019,-556);band.clamp=True;band.interpolation_type='SMOOTHSTEP'
    band.inputs[1].default_value=.009;band.inputs[2].default_value=.077;band.inputs[3].default_value=.606;band.inputs[4].default_value=1.
    w(cells.outputs['Distance'],band.inputs[0])
    dye=N('MixRGB',-362,372);dye.blend_type='MULTIPLY';dye.inputs[0].default_value=.694
    w(bs.inputs['Base Color'].links[0].from_socket,dye.inputs[1]);w(band.outputs[0],dye.inputs[2]);w(dye.outputs[0],bs.inputs['Base Color'])
    b=N('Bump',-211,-446);b.inputs['Strength'].default_value=.347;b.inputs['Distance'].default_value=.000119
    w(bs.inputs['Normal'].links[0].from_socket,b.inputs['Normal']);w(band.outputs[0],b.inputs['Height']);w(b.outputs[0],bs.inputs['Normal'])
    return m
def rest_label(j,k):return TAGS[j]+'.0'+str(k+1)
class Surface:
    def __init__(self,owner,title,material):
        self.owner=owner;self.title=title;self.m=material;self.v=[];self.f=[];self.weights={}
    def add(self,pts,j=-1):
        # Point weights are a soft hinge field along the unchanged rest chart.
        rows,around,_=pts.shape;v=pts.reshape(-1,3)
        offset=len(self.v)
        self.v.extend(v.tolist())
        self.f.extend(tuple(offset+i for i in q) for q in rings(rows,around,flip=(self.owner.hand<0 and around>=18)))
        x=v[:,0]
        def gate(a,width):
            f=np.clip((a+width)/(2.*width),0.,1.);return f*f*(3.-2.*f)
        if j<0:
            q=gate(x+1.,13.4)
            weights={'Palm':q,'Forearm':1.-q}
        else:
            dx,dy,dz,rr,l=DIMS[j]
            a=gate(x-dx+4.,8.5);b=gate(x-dx-l[0],6.837);d=gate(x-dx-l[0]-l[1],5.1)
            weights={'Palm':1.-a,rest_label(j,0):a-b,rest_label(j,1):b-d,rest_label(j,2):d}
        for bone,vals in weights.items():
            bind=self.weights.setdefault(bone,{})
            for idx,val in enumerate(np.rint(vals*96).astype(int)):
                if val>0:bind.setdefault(val,[]).append(offset+idx)
    def finish(self):
        a=self.owner
        data=np.asarray(self.v)*.001
        q=mesh(a.c,a.label+' | '+self.title,data,self.f,self.m,a.rig)
        # Surface normals follow winding. Normalized station direction is X.
        att=q.data.attributes.new('Weft','FLOAT_VECTOR','POINT');att.data.foreach_set('vector',data.astype('f').ravel())
        for name,groups in self.weights.items():
            group=q.vertex_groups.new(name=name)
            for k,ids in groups.items():group.add(ids,k/96.,'REPLACE')
        mod=q.modifiers.new('Atlas | finger tendons','ARMATURE');mod.object=a.rig;mod.use_deform_preserve_volume=True
        return q
def make_mesh(a):
    hand=a.hand
    dark=mat('Glove | Spider piping',(.011,.013,.018),.192,.467,.397,.000016,3391.)
    main=Surface(a,'01 • Vambrace, palm, heel',weave());seams=Surface(a,'07 • Raised webbing',dark)
    x=np.unique(np.r_[PALM[:,0],np.linspace(-489.,-90.,51),np.linspace(-82.,104.,93)])
    u=2*pi*np.arange(70)/70.
    main.add(palm(x[:,None],u[None,:],hand))
    main.finish()
    # Web along the knuckles, raised rather than painted.
    x=np.linspace(-467.,91.1,133)
    for j,k in enumerate([.195,.762,1.327,1.86,2.421,2.982,3.696,4.136,5.327,5.894]):
        a0=k+.043*np.sin((x+36.)*.023+j*.31)
        seams.add(sweep(palm(x,a0,hand,.17),.768 if j%3 else .837,6))
    for j,d in enumerate([-401,-349,-303,-263,-224,-188,-152,-118,-85,-51,-19,9.6,32.7,53.6,72.3,85.7]):
        arc=np.linspace(.0,2.*pi,71)
        x=d+(3.97 if d<0 else 2.39)*np.cos(6.013*arc-.1)-2.7*np.cos(arc)**2
        seams.add(sweep(palm(x,arc,hand,.193),.559 if d>14 else .664,6))
    for j in range(5):
        x0,y,z,r,l=DIMS[j];L=sum(l);u=2*pi*np.arange(34)/34.
        x=np.unique(np.r_[np.linspace(-9.8,L,48),[l[0],sum(l[:2]),L-2.93,L-.7]])
        finger=Surface(a,'%02d • '%(j+2)+TAGS[j],weave())
        finger.add(digit(x[:,None],u[None,:],hand,j),j);finger.finish()
        # Slim ribs between joints, including the web crossing the proximal hook.
        for i,d in enumerate([l[0]*.36,l[0]*.872,l[0]+l[1]*.563,sum(l[:2])+.37*l[-1]]):
            u=np.linspace(0.,2.*pi,35);x=d+.613*np.cos(u*2.13+.69*j)
            seams.add(sweep(digit(x,u,hand,j,.161),.422 if i in (0,3) else .517,6),j)
        x=np.linspace(.0,L-7.3,29)
        for u in [.43,2.735]:
            seams.add(sweep(digit(x,np.full(len(x),u),hand,j,.069),.321,5),j)
    seams.finish()
class Hand:
    def __init__(self,sc,hand):
        self.hand=hand;self.label='L' if hand>0 else 'R'
        self.c=coll(sc,('02' if hand>0 else '03')+'   /   '+self.label+' • articulated glove')
        self.wrist=ob(self.c,'WRIST | '+self.label);self.wrist.empty_display_type='ARROWS'
        d=bpy.data.armatures.new('Liner | Tendons '+self.label)
        self.rig=ob(self.c,'RIG | Glove.'+self.label,d,self.wrist);self.rig.show_in_front=True;d.display_type='STICK'
        bpy.context.view_layer.objects.active=self.rig;self.rig.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT')
        def bone(name,p,q,parent=None):
            b=d.edit_bones.new(name);b.head=V(p)*.001;b.tail=V(q)*.001
            if parent:b.parent=d.edit_bones[parent]
        bone('Palm',(0,0,0),(86,0,0))
        bone('Forearm',(0,0,0),(-311,0,0),'Palm')
        bone('Keeper',(0,0,0),(0,0,15),'Palm')
        for j,(x,y,z,r,l) in enumerate(DIMS):
            p='Palm'
            for k,h in enumerate(l):
                name=rest_label(j,k)
                bone(name,(x,hand*y,z),(x+h,hand*y,z),p);p=name;x+=h
        bpy.ops.object.mode_set(mode='OBJECT');self.rig.select_set(False)
        self.last={};make_mesh(self)
        self.rig['Local chart']='18 bones. Direction +X toward tips, +Z dorsal. Parent WRIST carries grip.'
    def channel(self,name,q,f):
        b=self.rig.pose.bones[name];r=b.bone.matrix_local.to_3x3()
        rot=(r.transposed()@q@r).to_quaternion()
        if name in self.last and rot.dot(self.last[name])<0:rot.negate()
        self.last[name]=rot.copy();b.rotation_mode='QUATERNION';b.rotation_quaternion=rot
        b.keyframe_insert(data_path='rotation_quaternion',frame=f,group=name)
    def grip(self,f,angles,spreads,rolls,wrist):
        hand=self.hand
        bend,lateral=wrist
        self.channel('Forearm',R(0.,bend,hand*lateral),f)
        tips=[]
        for j,(x,y,z,d,l) in enumerate(DIMS):
            p=V((x,y*hand,z));r=M.Identity(3)
            for k,length in enumerate(l):
                a=R(rolls[j]*hand if k==0 else 0.,angles[j][k],spreads[j]*hand if k==0 else 0.)
                self.channel(rest_label(j,k),a,f)
                r=r@a;p+=r@X*length
            tips.append(p*.001)
        return tips
    def finish(self):
        linear(self.wrist);linear(self.rig)
        self.rig.animation_data.action.name='Glove | '+self.label+' • grip'
        self.wrist.animation_data.action.name='Glove | '+self.label+' • wrist'

