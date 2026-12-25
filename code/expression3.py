"""RIVERGLASS / expression unit • corrective set for the physical double, 4.5 LTS.

The hand-shaped ocular insert, compressed cheek, cervical release and enamel
all live on the same skinned actor. Coordinates are anatomical in metres.
Only the two vocal close shots are changed. Existing blink/effort tracks
are sampled at build time; no handler, image, projection, UV or script is
required after the stage is saved.
"""
from collections import Counter
from types import SimpleNamespace
from math import pi
import numpy as np
from numpy import cos,sin
import bpy
import anatomy_hulk as H
from anatomy_hulk import xyz,gate,g,sat,mix,mul,_field
import titan as T

STAMP = 'Riverglass / vocal insert 4.0'
PREFIX = 'R3  /  Riverglass  /  '
LIMITS = {'Lattice':(1817,1838,1844),'Corridor':(765,789,839)}
AQUA = 'RG • aqueous surface'
COMPLEXION = 'RG • under tungsten'
SALT = 'RG • salt in creases'

def at(k,o,t,f,audit):
    return SimpleNamespace(take=t,o=o,label=k,now=f,audit=audit,
        n=len(o.data.vertices),v=H._basis(o.data))

def _setcurve(host,path,sched,title,linear=True):
    for f,v in sched:
        setattr(host,path,v)
        host.keyframe_insert(data_path=path,frame=f,group=PREFIX+title)
    if linear:
        ad=host.id_data.animation_data
        track=host.path_from_id(path)
        if ad and ad.action:
            for c in ad.action.fcurves:
                if c.data_path==track:
                    for k in c.keyframe_points:k.interpolation='LINEAR'

def switch(t,peak=1.):
    b,e=LIMITS[t][::2]
    return [(b-1,0.),(b,float(peak)),(e,float(peak)),(e+1,0.)]

def correction(p,title,d,track=None,limit=.044):
    if not track:track=switch(p.take)
    d=np.asarray(d,'f')
    if d.shape!=p.v.shape or not np.isfinite(d).all():raise ValueError((p.label,title,d.shape))
    d=mul(d,np.minimum(1.,limit/np.maximum(1.e-10,np.linalg.norm(d,axis=1))))
    if np.max(np.abs(d))<1.e-7:return
    obj=p.o
    if not obj.data.shape_keys:obj.shape_key_add(name='Basis',from_mix=False)
    key=obj.data.shape_keys
    if not key.use_relative:raise ValueError((obj.name,'relative targets only'))
    save=obj.active_shape_key_index
    k=obj.shape_key_add(name='RG   /   '+title,from_mix=False)
    k.relative_key=key.reference_key
    k.data.foreach_set('co',np.ascontiguousarray(p.v+d,'f').ravel())
    if min(w for f,w in track)<0.:k.slider_min=-1.
    _setcurve(k,'value',track,'tissue')
    k.value=float(np.interp(p.now,*zip(*track)))
    obj.active_shape_key_index=save
    p.audit['keys'][title]+=1
    p.audit['samples']+=len(track)

def point(p,name,A):
    A=np.asarray(A,'f')
    col=A.ndim==2
    assert A.shape==((p.n,3) if col else (p.n,)) and np.isfinite(A).all(),(name,A.shape)
    if col:A=np.column_stack([A,np.ones(p.n,'f')])
    a=p.o.data.attributes
    slot=a.get(name) or a.new(name,'FLOAT_COLOR' if col else 'FLOAT','POINT')
    slot.data.foreach_set('color' if col else 'value',np.ascontiguousarray(A,'f').ravel())

def guarded_material(p):
    # A copy guards the other actors and material slots even on assemblies
    # where an earlier scene reused a single wet-lip or enamel material.
    o=p.o
    if not len(o.data.materials):return
    old=o.data.materials[0]
    if old is None or not old.use_nodes:return
    mat=old.copy()
    mat.name=PREFIX+'skin response • '+p.label
    o.data.materials[0]=mat
    return mat

def lobe(p,tint=None,salt=None,rough=0.,weight=0.,spec=0.,coarse=0.):
    if tint is not None:point(p,COMPLEXION,tint)
    if salt is not None:point(p,SALT,salt)
    mat=guarded_material(p)
    if not mat:return
    nt=mat.node_tree
    bs=next((m for m in nt.nodes if m.type=='BSDF_PRINCIPLED'),None)
    if not bs:return
    low=min(m.location.y for m in nt.nodes)-370.
    def node(kind,label,x,y):
        n=nt.nodes.new('ShaderNode'+kind)
        n.label=PREFIX+label;n.location=x,y+low
        return n
    def attr(name,y):
        a=node('Attribute',name,-1430,y);a.attribute_name=name
        return a
    def link(x,pin):
        if isinstance(x,bpy.types.NodeSocket):nt.links.new(x,pin)
        else:pin.default_value=x
    def prev(k):
        q=bs.inputs[k]
        return q.links[0].from_socket if q.is_linked else q.default_value
    val=node('Value','insert guard',-1660,150).outputs[0]
    _setcurve(val,'default_value',switch(p.take),'shot')
    if tint is not None:
        a=attr(COMPLEXION,280)
        m=node('MixRGB','local tissue',-1070,450)
        m.blend_type='MULTIPLY'
        link(val,m.inputs[0]);link(prev('Base Color'),m.inputs[1]);link(a.outputs['Color'],m.inputs[2])
        link(m.outputs[0],bs.inputs['Base Color'])
    if salt is not None:
        a=attr(SALT,-180)
        gateval=node('Math','contraction',-1130,-143)
        gateval.operation='MULTIPLY'
        link(val,gateval.inputs[0]);link(a.outputs['Fac'],gateval.inputs[1])
        for i,(k,delta) in enumerate([('Roughness',rough),('Coat Weight',weight),
                ('Specular IOR Level',spec),('Coat Roughness',coarse)]):
            if not delta:continue
            m=node('Math',k,-827+258*(i%2),-45-191*(i//2));m.operation='MULTIPLY_ADD';m.use_clamp=True
            link(gateval.outputs[0],m.inputs[0]);link(delta,m.inputs[1]);link(prev(k),m.inputs[2])
            link(m.outputs[0],bs.inputs[k])
    p.audit['shading'].append(p.label)

def sheet(src,name,V,polys,material,eye=False):
    V=np.ascontiguousarray(V,dtype='f').reshape(-1,3)
    if not np.isfinite(V).all():raise ValueError(name)
    me=bpy.data.meshes.new(PREFIX+name)
    me.from_pydata(V.tolist(),[],polys)
    me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),dtype=bool))
    me.materials.append(material);me.update(calc_edges=True)
    ob=bpy.data.objects.new(me.name,me)
    ob.parent=src.o.parent
    ob.matrix_parent_inverse=src.o.matrix_parent_inverse.copy()
    ob.matrix_basis=src.o.matrix_basis.copy()
    ob.vertex_groups.new(name='Head').add(list(range(len(V))),1.,'REPLACE')
    mod=ob.modifiers.new('Anatomical socket • rigid attachment','ARMATURE')
    mod.object=next(m.object for m in src.o.modifiers if m.type=='ARMATURE' and m.object)
    mod.use_deform_preserve_volume=True
    for coll in src.o.users_collection:coll.objects.link(ob)
    ob[STAMP]=name
    p=SimpleNamespace(o=ob,v=V,n=len(V),now=src.now,take=src.take,label=name,audit=src.audit)
    p.audit['anatomy'][name]=p.n
    # Only the vocal insert uses the finer inner geometry; at neighboring
    # cuts the original ocular mechanism is untouched.
    vis=[(f,not bool(w)) for f,w in switch(src.take)]
    _setcurve(ob,'hide_render',vis,'visibility',False)
    _setcurve(ob,'hide_viewport',vis,'visibility',False)
    ob.hide_render=ob.hide_viewport=not (LIMITS[src.take][0]<=src.now<=LIMITS[src.take][-1])
    return p

def wrap(shape,side):
    # Increasing radius then positive elevation winds toward anterior (-Y)
    # on the left eye; reverse the order for the mirrored globe.
    idx=np.arange(int(np.prod(shape)),dtype='i').reshape(shape)
    nxt=np.roll(idx,-1,axis=1)
    q=np.stack([idx[:-1],idx[1:],nxt[1:],nxt[:-1]],axis=2).reshape(-1,4)
    return (q if side>0 else q[:,::-1]).tolist()

def merge_fields(head,lp,t):
    """Match the actor's own tissue right up to the outer lid rim. Inherit
    rest position too, so the same spatial pore follows both surfaces."""
    from mathutils.kdtree import KDTree
    t=t.ravel()
    pos=T._sample(head,LIMITS[head.take][1])
    x,y,z=pos.T
    ids=np.flatnonzero((y<-.181)&(z>2.513)&(z<2.674)&(x*np.sign(lp.v[0,0])>0.))
    if not len(ids):return
    tree=KDTree(len(ids))
    for i in ids:tree.insert(pos[i].tolist(),int(i))
    tree.balance()
    weight=gate(t,.24,.60)
    selected=np.flatnonzero(weight>.0001)
    records=[tree.find_n(lp.v[i].tolist(),6) for i in selected]
    mask=np.asarray([[a[1] for a in row] for row in records],dtype='i')
    dist=np.asarray([[a[2] for a in row] for row in records])
    norm=1./(.002**2+dist**2)
    norm/=norm.sum(axis=1,keepdims=True)
    for attr in head.o.data.attributes:
        if attr.name.startswith('.') or attr.domain!='POINT':continue
        if attr.name not in {H.REST,H.COLOUR,H.SHEEN,H.RELIEF,H.WHISKERS,H.SALT,H.THIN,COMPLEXION,SALT,'Titan / jaw roots'}:
            continue
        kind=attr.data_type
        if kind not in ('FLOAT','FLOAT_VECTOR','FLOAT_COLOR'):continue
        field,width={'FLOAT':('value',1),'FLOAT_VECTOR':('vector',3),'FLOAT_COLOR':('color',4)}[kind]
        old=np.empty((head.n,width),'f')
        attr.data.foreach_get(field,old.ravel())
        v=lp.o.data.attributes
        cell=v.get(attr.name)
        if cell:
            out=np.empty((lp.n,width),'f')
            cell.data.foreach_get(field,out.ravel())
        else:
            out=np.zeros((lp.n,width),'f')
            if attr.name==COMPLEXION:out[:]=1.
            cell=v.new(attr.name,kind,'POINT')
        real=(old[mask]*norm[:,:,None]).sum(axis=1)
        out[selected]+=(real-out[selected])*weight[selected,None]
        cell.data.foreach_set(field,out.ravel())
    lp.o.data.update()

def pinlight(head,orb,eye):
    """Narrow portrait strip, optically linked only to this wet cornea.
    The armature, not a track-to-camera constraint, carries the glint."""
    from mathutils import Matrix,Vector
    if orb.wall and orb.side>0:return
    src=head.o
    arm=next(m.object for m in src.modifiers if m.type=='ARMATURE' and m.object)
    bone=arm.data.bones['Head']
    title=PREFIX+'portrait strip '+('R' if orb.side<0 else 'L')
    lamp=bpy.data.lights.new(title,'AREA')
    lamp.shape='RECTANGLE'
    lamp.size=.00974;lamp.size_y=.0322
    lamp.color=(.667,.846,1.)
    lamp.spread=2.86
    watts=.029 if orb.wall else (.064 if orb.side<0 else .026)
    lamp.energy=watts
    ob=bpy.data.objects.new(title,lamp)
    for coll in src.users_collection:coll.objects.link(ob)
    if hasattr(ob,'light_linking'):
        coll=bpy.data.collections.new(title+' • receiver')
        coll.objects.link(eye.o)
        ob.light_linking.receiver_collection=coll
    basis=arm.matrix_world.inverted_safe()@src.matrix_world
    ob.parent=arm;ob.parent_type='BONE';ob.parent_bone='Head'
    offset=Matrix.Translation((0.,-bone.length,0.))@bone.matrix_local.inverted_safe()
    ob.matrix_parent_inverse=basis if bone.use_relative_parent else offset@basis
    origin=Vector((orb.side*(orb.cx+orb.iris),orb.depth-.0013,orb.cz+orb.up))
    if orb.wall:axis=Vector((-.199,-.962,.256))
    else:axis=Vector((-.299 if orb.side<0 else .579,-.921,.215))
    axis.normalize()
    ob.matrix_basis=Matrix.Translation(origin+.174*axis)@(-axis).to_track_quat('-Z','Y').to_matrix().to_4x4()
    _setcurve(lamp,'energy',switch(head.take,watts),'linked portrait strip')
    head.audit['strip lights']=head.audit.get('strip lights',0)+1

def clearcoat():
    # A fully curved limbus and sclera with a continuous, optically smooth
    # tear film. Catchlights come only from actual lamps on the stage.
    m=bpy.data.materials.new(PREFIX+'striate iris in saline')
    m.use_nodes=True
    nt=m.node_tree
    b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    a=nt.nodes.new('ShaderNodeAttribute');a.attribute_name=AQUA;a.location=(-505,308)
    nt.links.new(a.outputs['Color'],b.inputs['Base Color'])
    for k,v in (('IOR',1.376),('Specular IOR Level',.334),('Coat Weight',.49),
        ('Coat IOR',1.337),('Coat Roughness',.065),('Roughness',.163),
        ('Subsurface Weight',.016),('Subsurface Scale',.000355)):
        H._input(b,k,v)
    # A thin, polished corneal apex blends into the vascular conjunctiva.
    # Keep the broad sky from reading like a white paper reflection.
    field=nt.nodes.new('ShaderNodeAttribute')
    field.attribute_name='RG • central glisten';field.location=(-819,-93)
    for i,(k,outer,inner) in enumerate([('Specular IOR Level',.009,.138),('Coat Weight',0.,.239),
                                 ('Roughness',.447,.098),('Coat Roughness',.532,.048)]):
        v=nt.nodes.new('ShaderNodeMath')
        v.location=(-382,-75-168*i)
        v.operation='MULTIPLY_ADD';v.label='limbus  /  '+k
        nt.links.new(field.outputs['Fac'],v.inputs[0])
        v.inputs[1].default_value=inner-outer;v.inputs[2].default_value=outer
        nt.links.new(v.outputs[0],b.inputs[k])
    return m

class Orbit:
    """Local coordinates on the orbicularis; u toward temple, h cranial."""
    def __init__(self,t,side):
        self.wall=(t=='Lattice')
        self.side=side
        self.cx=.0673 if self.wall else .0652
        self.cz=(2.5865 if self.wall else 2.5911)+(.0004 if side==1 else 0.)
        self.slope=(-.229 if side<0 else .126) if self.wall else .034
        self.width=(.0192 if side<0 else .0183) if self.wall else (.0239 if side<0 else .0226)
        self.height=(.00651 if side<0 else .00471) if self.wall else (.00812 if side<0 else .00758)
        self.depth=-.27337 if self.wall else -.27331
        self.iris=(.00531 if side<0 else -.0018) if self.wall else (-.00383 if side<0 else -.00326)
        self.up=-.00069 if self.wall else -.00183
    def cornea(self,u,h,lat=0.,rise=0.):
        r2=(u-self.iris-lat)**2+(h-self.up-rise)**2
        return self.depth+.318*u+8.81*u*u+11.51*h*h-.00131*np.exp(-r2/.000129)
    def contour(self,u,h):
        # A gently convex temporal plane, one superficial sulcus above the
        # lashes and two diverging folds ending below the lateral canthus.
        v=h-u*self.slope
        c=g(u,.034)
        cheek=g(v+.024+.165*u,.0129)*g(u-.008,.029)
        roll=g(v+.013,.0066)*c
        upper=g(v-.0177-.12*u,.0096)*c
        ridge=g(v-.028-.118*u,.0097)*g(u+.008,.0354)
        sulcus=g(v-.013-.25*u,.0031)*c
        bag_low=g(v+.0208-.083*u,.00356)*g(u-.006,.0232)
        radial=g(u-.031,.0168)
        fan=(g(v+.0057+.31*(u-.022),.00165)+.67*g(v+.0004-.108*(u-.024),.00155))*radial
        return (-.2741+.333*u+1.5*u*u-.0036*upper-.00367*ridge-.00374*cheek-
            .00076*roll+.00139*sulcus+.00081*bag_low+.00064*fan)
    def sclera(self,theta,rad,lat=0.,rise=0.):
        u=self.iris+lat+.967*rad*cos(theta)
        h=self.up+rise+rad*sin(theta)
        y=self.cornea(u,h,lat,rise)+.025*gate(rad,.0237,.036)
        return xyz(self.side*(self.cx+u),y,self.cz+h)
    def eyelid(self,ang,t,close=0.):
        cs=cos(ang);sn=sin(ang)
        upper=gate(sn,-.1,.1)
        near_limbus=gate(t,.76,.01)
        part=close*near_limbus
        relax=(1.-.996*part)
        h=(self.height+.00088*upper-.00085*(1.-upper))
        # Angular cuts at the corners disappear into rounded canthi.
        inner_h=sn*(.648+.352*abs(sn))*(1.-.108*cs)*h
        inner_z=.00054*cs*cs-.00076+.00067*sn*cs
        inner_z+=inner_h*relax-.00276*part*abs(sn)
        w=np.interp(t,[0.,.035,.083,.17,.31,.59,.82,1.],
                   [.00053,0.,.00053,.00186,.00471,.0113,.0171,.023])
        u=cs*(self.width+w)+.00048*sn*cos(ang*2.1)
        sub=sn*w*(.83+.14*upper)
        v=self.slope*u+inner_z+sub
        prev=self.cornea(u,v)
        skin=self.contour(u,v)
        mix_w=gate(t,.096,.544)
        profile=np.interp(t,[0.,.023,.061,.105,.172,.253,.324,.427,.56,.72,.88,1.],
              [.0011,.000017,-.00143,-.00226,-.00285,-.00232,-.00129,-.00091,-.00028,.00037,.00109,.0046])
        # Thick upper lid; fine double fold at the wet lower border.
        crease=(.00084*upper*g(t-.414,.057)-.0011*upper*g(t-.324,.071)
            -.00049*(1.-upper)*g(t-.287,.067)+.00031*(1.-upper)*g(t-.519,.074))
        damp=.000073*sin(17*ang+3.1*t)*g(t-.27,.26)
        y=prev*(1.-mix_w)+skin*mix_w+profile+crease+damp
        return xyz(self.side*(self.cx+u),y,self.cz+v)

def eyeunit(head,orbit,mat,blink,aim,take):
    side=orbit.side
    tag='right' if side<0 else 'left'
    # Ring density is highest at the limbus and the pupillary ruff. Neither
    # sclera nor pupil is a planar disc, and both move under one clear film.
    rr=np.r_[np.linspace(.000002,.0043,12),np.linspace(.00444,.0097,27),
            np.linspace(.00986,.01185,10),np.linspace(.01204,.037,25)]
    radius,polar=np.meshgrid(rr,np.linspace(0.,2*pi,120,endpoint=False),indexing='ij')
    eye=orbit.sclera(polar,radius)
    faces=wrap(radius.shape,side)
    faces+=[list(range(120)) if side>0 else list(range(119,-1,-1))]
    e=sheet(head,'Corneoscleral cup • '+tag,eye,faces,mat,True)
    x,y,z=eye.reshape(-1,3).T
    u=side*x-orbit.cx
    r=radius.ravel();p=polar.ravel()
    noise=_field(x,y,z,.00136,647)
    wet=g(z-orbit.cz,.009)
    ulnar=gate(u,-.0051,-.0168)
    corneum=gate(u,.012,.024)
    white=H.col(e.n,(.020,.019,.017) if orbit.wall else (.026,.024,.022))
    pink=g(z-orbit.cz+.00087+.09*u,.00452)
    vein=g(z-orbit.cz-.00102*sin(518*u)+.00027*cos(2940*u),.00027)
    white=mix(white,(.104,.057,.047),ulnar*(.531+.42*pink+.211*vein))
    white=mul(white,1.+.106*noise-.59*corneum-.36*(1.-wet))
    # Fine crypts over a cool grey-green striated iris; slightly warmer ring.
    az=p+.14*cos(3.*p)+.048*sin(9.*p)+.052*noise+.024*cos(1831.*r)
    radial=sin(37.*az+4.1*r/.011)*cos(19.*az-.6)
    thorn=sin(54.*az+3.1*cos(871.*r))*.47+.42*cos(13.*p+.881)
    iris=H.col(e.n,(.0131,.0205,.0189))
    iris=mix(iris,(.035,.029,.015),.603*g(r-.0054+.00055*sin(12.1*p),.00193))
    iris=mul(iris,1.+.312*radial+.173*thorn+.134*noise)
    iris=mix(iris,(.00143,.00351,.00385),gate(r,.00947,.01133))
    iris=mix(iris,(.00039,.00061,.00054),gate(r,.00544,.00486))
    color=mix(iris,white,gate(r,.01144,.01268))
    shade=gate(z-orbit.cz-u*orbit.slope,.00266,.00862)
    point(e,AQUA,mul(color,.83-.396*shade+.043*noise))
    oil=gate(r,.00941,.00476)
    if orbit.wall:oil*=1.-.926*gate(u,.00577,.0101)
    point(e,'RG • central glisten',oil)
    pinlight(head,orbit,e)
    # Retain the original change of gaze as two small sliding rotations.
    for axis,name in enumerate(('adduction','saccade')):
        for sign in (-1.,1.):
            weight=[(f,max(0.,sign*vec[axis])) for f,vec in aim]
            if max(v for f,v in weight)<.001:continue
            pair=(sign*.0036,0.) if not axis else (0.,sign*.00236)
            change=orbit.sclera(polar,radius,*pair)-eye
            correction(e,name+(' lead' if sign>0 else ' recovery'),change.reshape(-1,3),weight,.006)
    # A continuous cuff curls under at the waterline and merges behind the
    # existing face. The lid moves separately around the corneal surface.
    widths=np.r_[np.linspace(0.,.172,12),np.linspace(.188,1.,39)]
    t,th=np.meshgrid(widths,np.linspace(0.,2*pi,136,endpoint=False),indexing='ij')
    lid=orbit.eyelid(th,t)
    lp=sheet(head,'Orbicularis & punctum • '+tag,lid,wrap(t.shape,side),head.o.data.materials[0])
    mixp=H.Paint(lp.o,'live','lid','face',lp.v)
    n=_field(*lp.v.T,.00202,1972)
    q=t.ravel();a=th.ravel()
    upper=gate(sin(a),-.24,.14)
    rim=g(q-.057,.055)
    pale=g(q-.052,.017)*g(cos(a),.82)
    duct=g(q-.093,.091)*gate(cos(a),-.68,-.972)
    lash=g(q-.148,.032)*upper
    under=g(q-.463,.089)*(1.-upper)
    c=H.col(lp.n,(.059,.072,.042))
    c=mix(c,(.019,.024,.017),.376*upper+.28*under+.241*g(q-.25,.27))
    c=mix(c,(.059,.026,.019),.557*rim+.529*duct)
    c=mix(c,(.005,.007,.005),.828*lash)
    c=mul(c,.949+.112*n+.055*sin(37.*a+.6)+.1*pale)
    mixp.c=c;mixp.oil=.33+.384*rim+.29*pale+.225*duct+.054*n
    mixp.relief=.27+.077*n-.09*rim
    mixp.prime=bool(mixp.o.data.materials[0].get(H.PRIME));mixp.salt=.146+.522*rim
    mixp.transfer()
    merge_fields(head,lp,t)
    closed=orbit.eyelid(th,t,1.)
    correction(lp,'palpebral reflex',(closed-lid).reshape(-1,3),blink,.015)

def channels(white,iris,side):
    t=white.take
    b,h,e=LIMITS[t]
    kc=white.o.data.shape_keys
    blink_key=next((k for k in kc.key_blocks if 'blink' in k.name.lower()),None)
    act=kc.animation_data.action if kc.animation_data else None
    fcurve=next((k for k in act.fcurves if k.data_path==blink_key.path_from_id('value')),None) if act and blink_key else None
    blink=[]
    aim=[]
    ids=side*iris.v[:,0]>0.
    base=T._sample(iris,h)[ids].mean(0)
    for f in range(b,e+1):
        # Glare pinches the opening; a real blink then sweeps the two
        # palpebral edges together without flattening the pupil.
        v=fcurve.evaluate(f) if fcurve else .12
        strength=.82*gate(v,.385,.965)+.153*sat(v*1.5)
        if t=='Lattice' and side>0:strength=min(.981,.612+.385*strength)
        blink.append((f,float(strength)))
        d=T._sample(iris,f)[ids].mean(0)-base
        x=side*d[0]/.0036
        z=d[2]/.00236
        if t=='Lattice':
            x+=np.interp(f,[1817,1822,1827,1830,1835,1838,1841,1844],[.43,.26,.393,-.34,-.051,0.,.125,.091])
            z+=np.interp(f,[1817,1822,1828,1834,1838,1844],[-.129,.027,.23,.08,0.,.068])
        else:
            x+=side*np.interp(f,[765,779,785,789,793,797,815,825,839],[-.35,-.21,.073,0.,.086,.355,.176,-.07,-.34])
            z+=np.interp(f,[765,774,784,789,797,807,824,839],[-.71,-.216,.142,0.,.098,-.155,.183,.47])
        aim.append((f,tuple(np.clip([x,z],-.95,.95))))
    return blink,aim

def eye_fit(head):
    # Fold the actor's real, continuous face mesh behind the cornea. The
    # surround remains skin all the way from the nasal bridge to the temple.
    # Use each live deformation at the endpoints of a native pulse, not a
    # screen-space contact or a camera-relative offset.
    t=head.take
    frames=([1817,1822,1825,1829,1834,1838,1841,1844] if t=='Lattice' else
            [765,773,780,789,795,800,809,818,827,839])
    x,y,z=head.v.T
    choose=(y<-.156)&(z>2.535)&(z<2.646)&(abs(x)<.142)&(abs(x)>.0011)
    ids=np.flatnonzero(choose)
    front=gate(y[ids],-.161,-.232)*gate(z[ids],2.54,2.559)*gate(z[ids],2.639,2.621)
    side=gate(abs(x[ids]),.006,.024)*gate(abs(x[ids]),.137,.106)
    fitted={};stats={}
    for f in frames:
        P=T._sample(head,f)[ids]
        d=np.zeros_like(P)
        for sign in (-1,1):
            orb=Orbit(t,sign)
            X,Y,Z=P.T
            u=sign*X-orb.cx;h=Z-orb.cz
            v=h-orb.slope*u
            r=((u/(orb.width+.00091))**2+(v/(orb.height+.0022))**2)**.5
            ring=gate(r,1.73,.891)
            contour=orb.contour(u,h)
            inner=orb.cornea(u,h)
            # This bowl continues all the way under the inner surface of
            # the cuff. At the rim it turns behind its wet, rolled edge.
            hold=np.maximum(inner+.00273,contour+.0043)
            well=contour+(hold-contour)*ring
            under=g(v+.024+.064*u,.0042)*g(u-.006,.026)
            well+=.00073*under+.00018*cos(461.*u+36.*v)*gate(r,.99,1.93)
            weight=front*side*gate(abs(u),.053,.034)*gate(abs(v),.035,.017)
            d[:,1]+=np.clip(well-Y,-.025,.037)*weight
            if f==LIMITS[t][1]:
                stats[str(sign)]=dict(full=int((weight>.95).sum()),
                  tissue=int(((weight>.2)&(r<1.)).sum()))
        fitted[f]=d
    base=fitted[LIMITS[t][1]]
    delta=np.zeros_like(head.v)
    delta[ids]=base
    correction(head,'continuous socket and tear trough',delta,limit=.041)
    for i,f in enumerate(frames):
        target=fitted[f]-base
        if np.max(abs(target))<.00037:continue
        before=frames[i-1] if i else f-1
        after=frames[i+1] if i+1<len(frames) else f+1
        delta[ids]=target
        correction(head,'rim follow • '+str(f),delta,[(before,0.),(f,1.),(after,0.)],.034)
    head.audit['fit']=stats

def replace_orbits(cast):
    head=cast['head'];white=cast['white'];iris=cast['iris']
    eye_fit(head)
    mat=clearcoat()
    for side in (-1,1):
        blink,aim=channels(white,iris,side)
        k='R' if side<0 else 'L'
        head.audit['blink '+k]=[round(float(min(w for f,w in blink)),4),round(float(max(w for f,w in blink)),4)]
        eyeunit(head,Orbit(head.take,side),mat,blink,aim,head.take)
    for label in ('white','lower_lid','lash','iris','pupil','limbus'):
        src=cast.get(label)
        if not src:continue
        # Retain the entire input performance and its channels on the prior
        # eye assembly. Recess it only for the fine insert.
        retire=np.zeros_like(src.v)
        retire[:,1]=.053
        correction(src,'park coarse aperture',retire,limit=.054)

def frame_action(p):
    t=p.take
    if t=='Lattice':
        return [(1816,0.),(1817,.04),(1821,.002),(1826,.047),(1828,.332),(1831,.796),
                (1834,.72),(1837,.926),(1838,1.),(1841,.947),(1844,.958),(1845,0.)]
    return [(764,0.),(765,0.),(771,.036),(777,.471),(783,.849),(789,1.),(793,1.),
        (800,.743),(807,.926),(813,.633),(818,.82),(825,.41),(830,.147),(839,0.)]

def mandible(p):
    # One field in physical coordinates moves the mouth corner, skin, gums,
    # palate, supporting lip rail, dentition and the moving inner cheek.
    wall=p.take=='Lattice'
    P=T._sample(p,LIMITS[p.take][1])
    x,y,z=P.T
    a=abs(x)
    u=g(x+.066,.046)
    v=g(x+.033,.089)
    turn=gate(a,.149,.087)*gate(y,-.078,-.191)*gate(z,2.536,2.476)*gate(z,2.321,2.384)
    if wall:
        lift=gate(z,2.519,2.465)
        # The near corner folds back, and the upper arch rides in the
        # groove of the lip, not along its anterior surface.
        d=xyz(.0053+.0124*u+.0022*g(x+.061,.032)*g(z-2.444,.043),
            -.00371*v+.0021*u-.00243*g(z-2.398,.021),
            -.0032-.0079*u-.00165*lift+.0012*g(z-2.402,.017)+.0044*g(x-.037,.034)*g(z-2.474,.039))
    else:
        d=xyz(-.00162*g(z-2.377,.056)+.00131*np.sign(x)*g(x,.079),
            -.00231*v-.0024*g(z-2.36,.033),
            -.0038*g(z-2.47,.047)+.0007*x/.087)
    d=mul(d,turn)
    if not wall:
        # As the jaw drops it also comes round the loaded hinge. One arc
        # for skin, lips, palate, gums and teeth maintains their contact.
        swing=gate(a,.184,.083)*gate(y,-.116,-.22)*gate(z,2.581,2.496)*gate(z,2.298,2.363)
        d+=mul(xyz(.0157-.00219*g(z-2.545,.031),.00346*x/.11,
                     -.00462*g(z-2.411,.077)),swing)
    if p.label=='oral' and 'Tongue' in p.o.name:
        # Recede behind the near incisor with a softer centre furrow.
        shine=g(x,.054)*gate(y,-.207,-.239)
        d+=mul(xyz(.0007,.00638,(.00132 if wall else .0048)+.00293*g(x,.012)),shine)
        lobe(p,H.col(p.n,(.489,.536,.638) if wall else (.558,.673,.711)),shine,-.017)
    elif p.label=='cavity':
        lobe(p,H.col(p.n,(.386,.498,.644) if wall else (.492,.556,.639)))
    correction(p,'loaded commissure / hinge',d,frame_action(p),.025)

def crowns(p):
    if p.n!=3200:return
    wall=p.take=='Lattice'
    v=p.v.reshape(16,200,3)
    x,z=v[:,:,0],v[:,:,2]
    group=np.arange(16)[:,None]
    i=group//2
    lower=group%2==0
    center=np.mean(x,axis=1,keepdims=True)
    side=(x-center)/np.maximum(.0001,np.ptp(x,axis=1,keepdims=True))
    tip=(z-z.min(1,keepdims=True))/np.maximum(.0001,np.ptp(z,axis=1,keepdims=True))
    tip=np.where(lower,tip,1.-tip)
    anterior=g(i-3.64,2.46)
    lateral=1.-anterior
    retreat=gate(i,2.5,-.15)
    base=gate(tip,.59,.051)
    edge=gate(tip,.13,.968)
    bevel=gate(abs(side),.334,.522)
    crown=np.array([-.00073,.00137,.00118,-.00036,-.00062,.00081,.00107,-.00017])[i]
    twist=np.array([.47,-.34,.24,.113,-.216,-.182,.326,-.291])[i]
    bend=.00176*side*twist*edge+.00031*sin(4.43*group+.728)
    short=(.00041+.00102*lateral+.00031*retreat+.00013*lower+.743*crown)*edge
    short+=(.00097*bevel+.00041*sin(7.*side+group)+.00066*g(side-.28*sin(4.43*group),.183))*edge**3
    if not wall:short*=.54
    dZ=np.where(lower,-1.,1.)*(short+bend)
    dY=.0008*bevel+.00062*side*sin(group*3.92)+.00037*cos(7.4*side+3.07*group)
    dY+=np.where(lower,.00037,.00043)+lateral*.0016
    if wall:
        dY+=np.where(lower,-.00144,-.00076)+.00175*retreat
        dZ+=np.where(lower,.0024+.00134*edge,-.00049+.00042*lateral+.00111*retreat)
    else:
        dZ+=np.where(lower,.00192*edge,-.00137*edge)
    dX=(x-center)*(.056-.039*bevel*edge-.024*base)+.00036*edge*twist
    correction(p,'incisor sweep and canine heights',xyz(dX,dY,dZ).reshape(-1,3),frame_action(p),.0094)
    # Interproximal darkening follows each crown around its gingival edge.
    # A warmer, narrower canine and a pearly central third replace the
    # equally white, undifferentiated blocks of the coarser double.
    mid=g(tip-.656,.242)
    stain=(.902+.082*sin(group*2.731+.66))*(1.-.346*base-.133*bevel+.136*mid)
    stain*=1.+.074*sin(side*21.1+.85*group)+.044*cos(34.6*side+.33*group)
    if wall:
        gain=np.where(lower,.472+.179*anterior,.227+.247*anterior)
        gain*=1.-.149*retreat
        tint=np.asarray([1.03,1.023,.987])
    else:
        gain=np.where(lower,.664+.39*anterior,.852+.684*gate(i,1.,5.81))
        tint=np.asarray([1.09,1.027,.901])
    warm=np.stack((1.+.17*base,1.-.033*base,1.-.26*base),axis=2)
    rgb=warm*tint[None,None,:]*(gain*stain)[:,:,None]
    saliva=(.246+.31*mid+.137*edge)*(.82+.18*cos(side*19.+.26*group))
    lobe(p,rgb.reshape(-1,3),saliva.ravel(),-.061,.039,.043,-.027)
    p.audit['enamel']=dict(arches=2,crowns=16,min_matte=round(float(rgb.min()),3),
                          max_matte=round(float(rgb.max()),3))

def lips(p):
    if p.n!=2020:return
    wall=p.take=='Lattice'
    q=T._sample(p,LIMITS[p.take][1]).reshape(2,101,10,3)
    mean=q.mean(axis=2,keepdims=True)
    radial=q-mean
    t=np.linspace(-1.,1.,101)[None,:,None]
    lower=np.arange(2)[:,None,None]
    side=gate(abs(t),.396,.965)
    mid=g(t,.736)
    near=g(t+.54,.316)*mid
    # Rework the oval profile, fattening the lower lip out of the reflected
    # light and covering the roots on the upper arc. Break the CG smile.
    delta=radial*(.069+.092*lower+.054*near-.097*side)[...,None]
    delta[...,1]+=(.0015-.00091*lower)*mid
    delta[...,2]+=(-.00168-.00041*near+.00121*lower)*mid
    phase=mean[...,0]*539.+.361*sin(mean[...,0]*118.)
    delta[...,1]+=.00017*sin(phase)*mid
    delta[...,2]+=.00015*cos(phase)*mid
    correction(p,'vermillion curl',delta.reshape(-1,3),frame_action(p),.0076)
    d=g(radial[...,1]+.003,.003)*mid
    rough=(.52+.47*cos(phase*1.26))*d
    rgb=(np.ones_like(d)+.126*lower-.21*side+.088*rough)[...,None]*np.array([1.204,1.201,1.014])
    outer=gate(radial[...,2]*(1.-2.*lower),.0004,.0056)
    rgb*=1.+.38*outer[...,None]
    lobe(p,rgb.reshape(-1,3),(.446*d+.275*rough).ravel(),-.101,.131,.106,-.047)

def cheek(p):
    # Pull down the hard alar ledge, widen the septal return and then
    # recover a single, asymmetrical soft flare in the tissue itself.
    wall=p.take=='Lattice'
    x,y,z=p.v.T
    a=abs(x);side=np.sign(x)
    front=gate(y,-.112,-.239)*gate(z,2.314,2.407)*gate(z,2.665,2.62)
    near=gate(x,.039,-.055)
    free=.28+.72*near if wall else np.ones_like(x)
    def E(q,w,c,d,k=0.):return H.ellipse(a,z,q,w,c,d,k)
    pore=_field(x,y,z,.00361,878)
    tissue=_field(x,y,z,.00911,334)
    axis=2.459-.0125*(x/.081)**2+.001*sin(x*95.)
    tunnel=gate((a/.0868)**2.41+((z-axis)/.0153)**2,
        1.315,2.88)
    aperture=gate(z,2.583,2.554)
    safe=front*free*aperture*tunnel
    cheekbone=E(.116,2.529,.048,.049,.34)
    pad=E(.093,2.538,.045,.054,.256)
    under=E(.103,2.562,.037,.016,.061)
    upper=E(.122,2.494,.029,.037,.461)
    fold=H._smooth_curve(z,[2.414,2.438,2.463,2.489,2.521,2.547,2.561],
            [.118,.097,.085,.076,.058,.047,.031])
    sidecrease=a-fold-.0045+.0013*tissue-.00229*side
    mask=g(z-2.506,.049)
    trench=g(sidecrease,.0067)*mask
    ridge=g(sidecrease-.011,.0132)*mask
    medial=g(sidecrease+.0113,.013)*mask
    roll=E(.039,2.489,.049,.046,.022)
    valve=E(.037,2.535,.0166,.0159,-.138)
    tip=E(.003,2.549,.031,.025)
    dome=E(.017,2.541,.022,.019)
    r=(a-.0243-.0012*side)/.0112
    level=(z-2.5309-.00124*r+.00312*r*r)/.00403
    bore=np.exp(-np.power(r*r+level*level,1.16))
    band=g(np.sqrt(r*r+level*level)-1.24,.574)
    inner=E(.026,2.528,.016,.0084,.236)
    groove=E(.055,2.533,.011,.028,-.271)
    brow=E(.103,2.618,.031,.02,.151)
    padeye=E(.117,2.576,.027,.021,.161)
    fans=0.
    for j,(off,k,w) in enumerate([(.0019,-.134,.012),(-.0011,.123,.015),(-.0063,-.295,.023)]):
        v=z-2.5888-off-k*(a-.095)+.00073*tissue+.00114*cos(95.*a+side+j)
        fans+=(g(v,.00167)-.62*g(v-.0025,.00231))*g(a-.119,w)
    # Fair the connected skin only. Keep the actual mouth, eye openings,
    # implanted brow, nostril and loaded stone side out of the relaxation.
    P=T._sample(p,LIMITS[p.take][1])
    small,smooth=T._smooth_live(p,P,safe)
    fair=mul(.44*smooth+.35*small,safe*sat(.97*cheekbone+.83*pad+.64*upper+.52*under+
                         .468*valve+.438*dome+.737*trench))
    fair[:,0]*=.651
    fair[:,2]*=.633
    dX=-side*((.00641 if wall else .0049)*cheekbone+.0024*pad-.0011*medial)
    dY=(.00674*cheekbone+.00313*pad-.00169*ridge-.00274*medial+
        .0014*trench-.00276*roll-.00231*tip-.00161*dome-.00124*valve-
        .00117*inner+.0021*bore-.00093*band+.00104*groove-.00039*tissue*cheekbone)
    dZ=-.00187*cheekbone+.00139*pad-.00164*valve+.00063*tip-.00047*inner
    # The septal floor turns at the tip. The wing must be lower than
    # the light on its dome, with just a shallow, horizontal inlet beneath.
    nasal=E(.019,2.543,.036,.029)
    floor=E(.023,2.527,.019,.009,.034)
    dX+=.00143*side*valve+(.0051 if wall else .00141)*nasal
    dY+=-.00418*valve-.00462*floor+.00194*bore-.00116*band-.00175*nasal
    dZ+=-.00391*nasal-.00176*valve-.00074*floor
    if wall:
        # The near ala is a short turned edge, not a cone sitting on
        # top of the cheek. Carry its upper plane into the vault.
        rotate=E(.023,2.546,.044,.036)
        turn=E(.038,2.531,.025,.025)
        pleat=E(.054,2.529,.009,.022,-.381)
        dX+=.00861*rotate+.00351*turn
        dY+=-.00319*rotate-.00383*turn+.00315*pleat
        drop=E(.006,2.532,.019,.017)
        rollwing=E(.041,2.531,.017,.014,-.18)
        dZ+=.00123*turn-.00077*rotate+.00453*rollwing-.0028*drop
        dY+=-.00261*rollwing+.00184*drop
    d=fair+mul(xyz(dX,dY,dZ),safe)
    if wall:
        bridge=E(.018,2.591,.027,.048,-.138)
        blend=gate(a,.042,.018)*front
        d+=mul(xyz(.0051*bridge,-.00272*bridge,0.),blend)
    aperture_w=.0123*sat(1.-(x/.081)**2)**.68+.00108
    rim=z-axis
    outside=g(x,.083)*gate(y,-.199,-.265)
    top=g(rim-aperture_w-.0089,.0102)*outside
    base=g(rim+aperture_w+.0121,.0153)*outside
    cleft=g(x,.0124)*g(rim-aperture_w-.013,.014)*outside
    d[:,1]-=.00478*top+.00519*base-.00134*cleft
    d[:,2]+=-.00164*top+.00061*base
    # Two knitted lines branching over the central brow and brow return.
    upper_skin=gate(y,-.157,-.263)*gate(z,2.713,2.675)
    arc=g(z-2.652,.038)*upper_skin*gate(z,2.602,2.629)
    cord=a-.014-.281*(z-2.635)-.00266*sin(72*z+side)
    creases=(g(cord,.00391)-.61*g(cord+.0051,.00648))*arc
    fold0=(g(a-.07,.046)*g(z-2.641-.142*(a-.068),.017)*upper_skin)
    d[:,1]+=.00288*creases+.00112*fold0-.00193*arc*g(a-.029,.021)
    d[:,2]+=.00296*fold0
    d+=mul(xyz(-.0024*side*brow,.00067*fans+.00183*brow,-.00124*brow),
           front*free*gate(a,.096,.115))
    if wall:
        # Form a broad slope between the zygoma and the hinge. Collapse
        # the small ball of colour at the lobe, not the edge of the mouth.
        edge=g(x+.115,.039)*g(z-2.494,.059)*gate(y,-.127,-.231)
        lean=g(x+.122,.037)*g(z-2.466,.044)*gate(y,-.138,-.216)
        d[:,0]+=.0061*edge-.00272*lean
        d[:,1]+=.0041*edge+.0037*lean
        d[:,2]+=.00108*edge
    else:
        crest=g(x-.117,.057)*g(z-2.628,.039)*gate(y,-.117,-.213)
        lower=g(x-.097,.031)*g(z-2.401,.051)*gate(y,-.109,-.217)
        angle=g(x-.118,.036)*g(z-2.478,.054)*gate(y,-.125,-.219)
        slope=g(x-.091,.048)*g(z-2.42,.064)*gate(y,-.161,-.232)
        d[:,0]+=.0037*lower-.00417*crest-.00471*angle
        d[:,1]+=.00438*crest-.0116*lower+.00428*angle-.00324*slope
        d[:,2]+=.0026*lower+.00531*angle
        d+=mul(.296*small+.395*smooth,sat(lower+angle+.31*crest)*tunnel)
    correction(p,'pulled cheek and malar shelf',d,limit=.024 if wall else .021)
    if p.audit.get('pores'):return
    # Sweat under the temple and on the jaw is irregularly distributed:
    # matte roots along the lip, glancing wet hairs against the cheek.
    chin=E(.026,2.399,.067,.046)
    patch=g(a-.117,.043)*g(z-2.459,.075)
    muzzle=g(a-.029,.061)*g(z-2.491,.03)
    outer=E(.138,2.509,.035,.059)
    shade=front*(.137*lowerface(a,z)+.19*groove+.475*bore+.14*fans+.064*trench+
            .111*under+.124*upper+.133*roll+.098*padeye+.235*inner)
    if wall:
        socket=E(.072,2.586,.052,.031,-.06)
        bag=E(.083,2.566,.038,.018,-.08)
        shade+=front*(.226*socket+.147*bag+.114*pad)
    hue=front*(.088*ridge+.11*cheekbone+.082*medial+.073*tip+.07*band)
    var=front*sat(pad+cheekbone+.88*chin+.71*roll+.91*muzzle+.75*patch)
    v=1.+hue-shade+var*(.16*pore+.124*tissue)
    c=mul(np.ones_like(p.v),np.clip(v,.271,1.55))
    c*=1.+np.asarray([.037,.011,-.041])[None,:]*var[:,None]
    if wall:
        j=gate(x,.003,.137)*gate(z,2.579,2.541)*gate(y,-.071,-.164)
        c=mul(c,1.-.402*j)
        beardline=g(z-2.461,.063)*g(a-.124,.048)*gate(y,-.071,-.185)
        c=mul(c,1.-.334*beardline-.212*patch*front)
        c*=1.+np.array([.046,.041,-.091])[None,:]*(beardline+.46*patch*front)[:,None]
    else:
        beam=g(x-.107,.055)*g(z-2.43,.085)*gate(y,-.105,-.222)
        c=mul(c,1.+.048*beam-.149*crest-.163*padeye*front)
    c=mul(c,1.-.17*creases-.223*floor*front+.11*fold0)
    damp=sat(.172+1.6*pore+.463*tissue)
    sweat=front*sat(.183*tip+.169*valve+.17*ridge+.187*patch+.148*cheekbone+.18*chin+
        damp*(.511*muzzle+.673*patch+.391*pad+.772*outer+.223*tip+.333*chin))
    if not wall:
        sweat=sat(sweat*(1.-.284*beam)+beam*sat(.143+.681*pore+.183*tissue))
    lobe(p,c,sweat,-.115,.196,.133,-.074)
    p.audit['pores']=int(np.sum(sweat>.231))

def lowerface(a,z):
    return g(a-.04,.067)*g(z-2.459,.035)

def neck(p,s):
    # Applied on the actual deformed skin in a rigid Head frame. Unrotate
    # a compact relaxation stencil with each vertex's dual quaternion; do
    # not disconnect skeletal weights or move the gripping hand.
    mod=next((m for m in p.o.modifiers if m.type=='ARMATURE' and m.object),None)
    if not mod:return
    arm=mod.object
    x,y,z=p.v.T
    soft=gate(x,-.563,-.328)*gate(x,.038,-.082)*gate(z,2.069,2.271)*gate(y,-.298,-.137)
    ids=np.flatnonzero(soft>.00001)
    mask=soft[ids]
    n=len(ids)
    index=np.full(p.n,-1,'i')
    index[ids]=np.arange(n)
    names={g.index:g.name for g in p.o.vertex_groups if arm.pose.bones.get(g.name)}
    groups={}
    for j,v in enumerate(ids):
        for w in p.o.data.vertices[int(v)].groups:
            if w.group in names and w.weight>1.e-5:
                groups.setdefault(names[w.group],[]).append((j,w.weight))
    if not groups:return
    lines=np.empty((len(p.o.data.edges),2),'i')
    p.o.data.edges.foreach_get('vertices',lines.ravel())
    pairs=index[lines];before,after=pairs[(pairs>=0).all(1)].T
    a,b=np.r_[before,after],np.r_[after,before]
    cnt=np.maximum(1.,np.bincount(a,minlength=n))
    def fair(Q,steps,alpha):
        D=Q.copy()
        for i in range(steps):
            for j in range(3):
                q=np.bincount(a,weights=D[b,j],minlength=n)/cnt
                D[:,j]+=alpha*(q-D[:,j])*mask
        return D
    def rel(f):
        s.frame_set(f);bpy.context.view_layer.update()
        dep=bpy.context.evaluated_depsgraph_get()
        live=p.o.evaluated_get(dep)
        assert len(live.data.vertices)==p.n,'Cervical topology mismatch'
        q=np.empty((p.n,3),'f')
        live.data.vertices.foreach_get('co',q.ravel())
        def bone(k):
            pb=arm.pose.bones[k];return pb.matrix@pb.bone.matrix_local.inverted_safe()
        H1=bone('Head').inverted_safe()
        bind=arm.matrix_world.inverted_safe()@live.matrix_world
        B=H1@bind
        M=np.asarray(B)
        Q=q[ids]@M[:3,:3].T+M[:3,3]
        eye=H1.to_quaternion()
        relative=bind.to_quaternion()
        base=bone('Chest').to_quaternion()
        rot=np.zeros((n,4))
        for k,items in groups.items():
            m=bone(k).to_quaternion()
            if m.dot(base)<0:m.negate()
            ids1=np.asarray([i for i,v in items],'i')
            weights=np.asarray([v for i,v in items])[:,None]
            rot[ids1]+=weights*np.asarray(tuple(eye@m@relative))
        rot/=np.maximum(1.e-8,np.linalg.norm(rot,axis=1,keepdims=True))
        # Work from the upper trapezius into the stretched mastoid. The
        # near ear must remain in front of the neck even at peak tension.
        dx,dy,dz=Q.T
        u=-dx;v=-dy
        shoulder=gate(u,.05,.135)*gate(u,.483,.32)
        shoulder*=gate(v,-.119,.083)*gate(v,.363,.233)*gate(dz,2.22,2.393)
        sm=fair(Q,539,.773)
        V=Q+(sm-Q)*(.987*shoulder)[:,None]
        ux=-V[:,0];vy=-V[:,1]
        contour=(2.466+.014*g(ux-.218,.052)+.006*g(ux-.298,.063)-
            .089*gate(ux,.229,.479)-.277*np.maximum(0.,vy-.166))
        excess=.012*np.logaddexp(0.,(V[:,2]-contour)/.012)
        crest=.112*np.tanh(excess/.106)
        headlock=g(ux-.181,.059)*g(vy-.184,.118)*gate(V[:,2],2.324,2.481)
        knot=g(ux-.219,.038)*g(vy-.222,.071)*gate(V[:,2],2.301,2.429)
        # One shadow under the lobe rather than the near-vertical edge
        # thrown by a volume-preserving neck kink.
        V[:,0]+=(.0012*headlock+.0025*knot)*shoulder
        V[:,1]+=(.009*headlock-.0077*knot)*shoulder
        V[:,2]-=(crest+.0029*headlock)*shoulder
        # Restore a monotonically turning clavicle through the rest-space
        # rows compressed by the raised shoulder. Fair *positions*, not
        # just offsets: the latter would preserve the pinched fold.
        sx=-x[ids]
        band=g(sx-.227,.105)*g(y[ids]+.063,.127)*gate(z[ids],2.254,2.375)
        zone=band*gate(sx,.098,.166)
        V[:,0]-=(.437*(sx-.237)-.003)*zone
        V[:,1]-=.0203*zone
        V[:,2]+=.0155*zone+.008*g(sx-.193,.039)*zone
        shoulder_front=g(v-.285,.064)*g(u-.288,.073)*gate(dz,2.208,2.391)
        V[:,2]+=.023*shoulder_front
        V[:,1]-=.015*shoulder_front
        blend=sat(.826*shoulder+.784*zone)
        V+=(fair(V,248,.752)-V)*blend[:,None]
        D=(V-Q)*mask[:,None]
        v=-rot[:,1:];r=rot[:,0:1]
        back=D+2.*np.cross(v,np.cross(v,D)+r*D)
        out=np.zeros_like(p.v)
        out[ids]=back
        return out,dict(count=int((shoulder>.5).sum()),
                     maximum_mm=round(float(np.linalg.norm(back,axis=1).max())*1000,2))
    poses={}
    for f in (1819,1829,1838,1844):
        poses[f]=rel(f)
    fs=list(poses)
    p.audit['nape']={}
    for j,(f,(d,r)) in enumerate(poses.items()):
        curve=([(1816,0.),(1817,1.)] if j==0 else [(fs[j-1],0.)])
        curve+=[(f,1.),(fs[j+1] if j+1<len(fs) else 1845,0.)]
        correction(p,'mastoid release • '+str(f),d,curve,.119)
        p.audit['nape'][int(f)]=r
    # Ear geometry is attached independently. Leave the inner root buried
    # in the scalp; roll the flared cartilage toward the viewing side.
    ear=next((o for o in H._objects(s) if o.name.startswith('Titan  /  bilateral auricular cartilage')),None)
    if ear:
        q=at('ear',ear,p.take,p.now,p.audit)
        x,y,z=q.v.T
        w=gate(x,-.116,-.161)
        tilt=(z-2.56)/.063
        across=-.581*(abs(x)-.1579)-.814*(y+.0839)
        height=(z-2.5608+.0019*((across-.0031)/.0417))/.06071
        u=(across-.0031)/.0417
        low=g(tilt+.684,.296)
        bowl=g(u-.114,.256)*g(height+.053,.314)
        fossa=g(u+.197-.467*height,.232)*g(height-.238,.386)
        root=g(u-.384,.123)*g(height+.217,.109)
        ant=g(u-.062,.173)*g(height+.482,.112)
        rim=g(np.hypot(u-.021,height)-.854,.164)*gate(u,.723,.326)
        curve=g(u+.328-.117*height-.517*height**2,.146)*g(height+.093,.625)
        fork=g(height-.368-.418*u,.077)*g(u-.08,.382)
        lobule=g(height+.69,.262)*g(u-.172,.42)
        canal=g(u-.263,.155)*g(height+.203,.156)
        pad=g(u-.469,.131)*g(height+.137,.267)
        inner=g(u+.249-.293*height,.071)*g(height+.203,.423)
        split=g(height+.425+.273*u,.079)*g(u+.064,.271)
        depth=.00731*bowl+.0076*canal+.0054*fossa-.00219*curve-.00497*fork
        depth-=.00471*inner+.00377*split
        depth-=.00303*ant+.00214*pad+.0012*rim+.00155*lobule
        slope=.0164*tilt-.0052*low-.0041*root
        out=xyz(-.00218-.00213*tilt+.814*depth-.477*slope+.00465*low,
                -.00617-.814*depth+.932*slope-.00668*low,.00331+.00118*low)
        correction(q,'curl of auricle',mul(out,w),limit=.025)
        cart=gate(-x,.149,.183)
        shade=np.clip(.912-.614*bowl-.691*canal-.393*fossa+.227*low+
                      .071*cart+.36*curve+.29*fork+.217*pad+.196*rim+.34*split+.32*inner,.184,1.71)
        col=np.asarray([1.232,1.118,.987])*shade[:,None]
        lobe(q,col,w*sat(.42*low+.266*cart+.14*curve),-.137,.197,.153,-.087)
    u,v,z=p.v.T
    skin=gate(u,-.619,-.292)*gate(u,.027,-.088)*gate(z,2.213,2.403)
    fleck=_field(u,v,z,.00241,414)
    hue=skin*(.903+.138*fleck+.066*_field(u,v,z,.00848,2526))+(1.-skin)
    lobe(p,mul(np.ones_like(p.v),hue),skin*sat(.343+1.57*fleck),-.093,.121,.105,-.079)

def jawreturn(p):
    """A broad return from zygoma to mandible across the stressed hinge.
    Constrain fairing to the actual external skin, away from the aperture.
    """
    if p.take!='Corridor':return
    P=T._sample(p,LIMITS[p.take][1])
    x,y,z=P.T
    u,v,w=p.v.T
    line=2.459-.0125*(u/.081)**2+.001*sin(u*95.)
    keep=gate((abs(u)/.0841)**2.41+((w-line)/.0153)**2,1.43,2.53)
    keep*=gate(x,.077,.117)*gate(y,-.063,-.148)*gate(z,2.293,2.357)*gate(z,2.589,2.514)
    if np.max(keep)<.47:return
    sm=P.copy()
    for j in range(5):
        _,coarse=T._smooth_live(p,sm,keep)
        sm+=mul(coarse,keep)
    knot=g(x-.133,.049)*g(z-2.422,.051)
    fill=g(x-.124,.043)*g(z-2.391,.031)
    apple=g(x-.141,.043)*g(z-2.519,.048)
    hinge=g(x-.128,.045)*g(z-2.449,.026)
    d=mul(sm-P,keep*sat(1.29*knot+.513*fill+.76*apple))
    d+=mul(xyz(.0059*fill-.0035*knot-.0065*apple,
                -.0081*fill+.0052*hinge+.0021*apple,
                .0037*knot-.0028*apple),keep)
    correction(p,'continuous jaw / adductor roll',d,frame_action(p),.018)

def salt_rake(head,locks):
    """A low winter highlight on translucent whiskers, not the cheek."""
    from mathutils import Matrix,Vector
    if head.take!='Lattice':return
    src=head.o
    arm=next(m.object for m in src.modifiers if m.type=='ARMATURE' and m.object)
    bone=arm.data.bones['Head']
    title=PREFIX+'Salt wind • rim'
    lamp=bpy.data.lights.new(title,'AREA')
    lamp.shape='RECTANGLE';lamp.size=.087;lamp.size_y=.164;lamp.spread=1.43
    lamp.color=(1.,.948,.866)
    watts=.428
    lamp.energy=watts
    ob=bpy.data.objects.new(title,lamp)
    for coll in src.users_collection:coll.objects.link(ob)
    coll=bpy.data.collections.new(title+' • hair receivers')
    coll.objects.link(locks.o)
    ob.light_linking.receiver_collection=coll
    basis=arm.matrix_world.inverted_safe()@src.matrix_world
    ob.parent=arm;ob.parent_type='BONE';ob.parent_bone='Head'
    offset=Matrix.Translation((0.,-bone.length,0.))@bone.matrix_local.inverted_safe()
    ob.matrix_parent_inverse=basis if bone.use_relative_parent else offset@basis
    origin=Vector((-.524,-.106,2.558))
    target=Vector((-.142,-.186,2.461))
    ob.matrix_basis=Matrix.Translation(origin)@(target-origin).to_track_quat('-Z','Y').to_matrix().to_4x4()
    _setcurve(lamp,'energy',switch(head.take,watts),'jaw glint')
    head.audit['rim']=watts

def soften_brows(p):
    # Thin the heavy, near-horizontal leading whiskers while keeping their
    # original muscle response. The new small shafts occupy the intervals.
    if not p or p.n%35:return
    V=T._sample(p,LIMITS[p.take][1]).reshape(-1,7,5,3)
    C=V.mean(axis=2,keepdims=True)
    t=np.linspace(0.,1.,7)[None,:,None,None]
    roll=g(abs(C[...,0:1])-.078,.047)
    d=(C-V)*(.38+.265*roll)
    d[...,1:2]+=.00071*(1.-t)
    d[...,2:3]+=.00116*roll+.00048*t
    correction(p,'individual supraorbital whiskers',d.reshape(-1,3),limit=.004)

def saltpepper(head,previous,brow):
    """Scatter short, tapered guard hairs in the cheeks and jaw. Roots
    remain at barycentric points of the same three facial vertices through
    every sampled breath, rather than being attached to an idealized oval.
    """
    wall=head.take=='Lattice'
    v=head.v
    me=head.o.data
    me.calc_loop_triangles()
    tri=np.empty((len(me.loop_triangles),3),dtype='i')
    me.loop_triangles.foreach_get('vertices',tri.ravel())
    rng=np.random.default_rng(7738)
    mid=v[tri].mean(axis=1)
    x,y,z=mid.T
    a=abs(x)
    front=gate(y,-.073,-.159)
    chin=g(a-.038,.078)*g(z-2.392,.043)
    lip=g(a-.032,.042)*g(z-2.495,.014)*gate(z,2.51,2.501)
    jaw=g(a-.126,.051)*g(z-2.468,.069)
    burn=g(a-.151,.023)*g(y+.156,.061)*g(z-2.555,.052)
    mask=front*sat(1.16*chin+.819*lip+1.31*jaw)+.926*burn
    mask*=gate(a,.175,.159)*gate(z,2.608,2.557)
    mouthline=2.459-.0125*(x/.081)**2+.001*sin(x*95.)
    axis=(a/.0866)**2.41+((z-mouthline)/.0153)**2
    mask*=gate(axis,1.91,3.18)
    mask*=1.-gate(a,.056,.032)*gate(z,2.499,2.512)
    mask*=gate(z,2.326,2.358)
    mask*=gate(x,.049,-.029) if wall else .441+.559*gate(x,-.087,.031)
    # Include only outward, exposed planes of tissue. No roots inside the
    # cheek, in the oral cavity or on the underside of the nostrils.
    e=np.cross(v[tri[:,1]]-v[tri[:,0]],v[tri[:,2]]-v[tri[:,0]])
    area=np.linalg.norm(e,axis=1)
    normal=T._normal(e)
    outward=T._normal(xyz(x*1.37,y+.136,(z-2.513)*.72))
    aligned=(outward*normal).sum(axis=1)
    eligible=(mask>.035)&(area>1.e-8)
    orient=1. if np.median(aligned[eligible])>0. else -1.
    mask*=gate(orient*aligned,.27,.657)
    density=mask*area
    if density.sum()<=1.e-9:return
    count=13690 if wall else 9307
    weights=density.astype('d')
    anchor=rng.choice(len(tri),size=count,p=weights/weights.sum())
    start,h,end=LIMITS[head.take]
    P=T._sample(head,h)
    X,Y,Z=P[tri].mean(axis=1).T
    arch=abs(X)
    archline=2.6117+.0112*g(arch-.076,.032)+.053*(arch-.073)+.00102*sin(127.*X)
    fertile=g(Z-archline,.00787)*gate(arch,.018,.042)*gate(arch,.123,.101)
    fertile*=gate(Y,-.199,-.248)*gate(orient*aligned,.287,.743)
    if wall:fertile*=gate(X,.016,-.027)
    w=(fertile*area).astype('d')
    count_brows=(1031 if wall else 1758) if w.sum()>1.e-10 else 0
    leading=count
    if count_brows:
        extra=rng.choice(len(tri),size=count_brows,p=w/w.sum())
        anchor=np.concatenate([anchor,extra]);count+=count_brows
        soften_brows(brow)
    browline=np.arange(count)>=leading
    ids=tri[anchor]
    w=rng.uniform(0.,1.,(count,2))
    w=np.where(w.sum(axis=1,keepdims=True)>1.,1.-w,w)
    bary=np.column_stack([w,1.-w.sum(axis=1)])
    def roots(P):
        return (P[ids]*bary[:,:,None]).sum(axis=1)
    R=roots(P)
    rest=roots(v)
    xx,yy,zz=rest.T
    side=np.sign(xx)
    a=np.abs(xx)
    gray=gate(a,.085,.151)
    ear=burn[anchor]
    tip=lip[anchor]
    chin=chin[anchor]
    # The tangent derives from deformed face normals, so the hair never
    # grows along the camera ray. Only roots translate on the smaller keys.
    d=P[ids[:,1]]-P[ids[:,0]]
    N=orient*T._normal(np.cross(d,P[ids[:,2]]-P[ids[:,0]]))
    V=orient*normal[anchor]
    N=np.where(((N*V).sum(axis=1)>.43)[:,None],N,V)
    N=T._normal(.513*N+.323*V+.164*outward[anchor])
    rest_noise=_field(xx,yy,zz,.0157,138)
    f=rng.uniform(-1.,1.,count)
    axis=xyz(.473*side*(tip-.913*gray)+.262*f+.296*rest_noise,
           -.371*gray-.521*ear+.275*f,-.939+.315*tip+.241*chin)
    growth=xyz(.931*side,.199+.152*f,.187-.615*(a-.068)/.047+.264*f)
    axis=np.where(browline[:,None],growth,axis)
    along=T._normal(axis-N*(axis*N).sum(axis=1,keepdims=True))
    vary=rng.uniform(.361,1.767,count)
    vary=np.where(browline,.061+.143*vary,vary)
    shaft=T._normal(along+vary[:,None]*N)
    B=T._normal(np.cross(shaft,N))
    C=np.cross(shaft,B)
    radius=rng.uniform(.000077,.000173,count)*(1.-.188*ear-.066*tip)
    length=rng.uniform(.00063,.00209,count)*(1.+1.21*ear+.331*gray+.104*tip)
    length=np.where(browline,.00438+.0042*(f+1.)*.5,length)
    radius=np.where(browline,radius*.893,radius)
    foot=.00031+.000129*abs(f)
    origin=R-foot[:,None]*N
    endpoint=R+length[:,None]*shaft
    twist=rng.uniform(0.,2.*pi,count)[:,None]
    angle=np.array([0.,2.*pi/3.,4.*pi/3.])[None,:]+twist
    circle=(B[:,None,:]*cos(angle[:,:,None])+C[:,None,:]*sin(angle[:,:,None]))*radius[:,None,None]
    vertices=np.concatenate((origin[:,None,:]+circle,endpoint[:,None,:]+.14*circle),axis=1)
    index=np.arange(6*count,dtype='i').reshape(count,2,3)
    a,b=index[:,0],index[:,1]
    faces=np.stack([a,np.roll(a,-1,axis=1),np.roll(b,-1,axis=1),b],axis=2)
    hair='RG • cut cortex'
    mat=bpy.data.materials.new(PREFIX+'clipped salt & pepper')
    mat.use_nodes=True
    nt=mat.node_tree
    bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    pigment=nt.nodes.new('ShaderNodeAttribute');pigment.location=(-416,243)
    pigment.attribute_name=hair
    nt.links.new(pigment.outputs['Color'],bs.inputs['Base Color'])
    for k,q in (('Roughness',.306),('IOR',1.513),('Specular IOR Level',.504),
                ('Coat Weight',.119),('Coat Roughness',.198)):
        H._input(bs,k,q)
    p=sheet(head,'Barycentric follicle group',vertices,faces.reshape(-1,4).tolist(),mat)
    warm=rng.uniform(0.,1.,count)
    silver=rng.uniform(0.,1.,count)<(.044+.229*gray+.113*ear)
    tone=mix(H.col(count,(.0098,.0114,.0073)),(.036,.027,.014),warm**2.)
    silver&=~browline
    tone=mix(tone,(.233,.221,.195),silver*(.517+.453*warm))
    tone=mul(tone,1.-.287*browline)
    tone=mul(tone,1.+.361*rest_noise+.09*f)
    color=tone[:,None,:]*np.repeat([.481,1.17],3)[None,:,None]
    point(p,hair,color.reshape(-1,3))
    salt_rake(head,p)
    # Reconstruct every integer-frame displacement from this head's
    # actual relative blend shapes, then remove redundant motion channels.
    # This prevents individual whiskers skating off the lip at peak effort.
    key=head.o.data.shape_keys
    act=key.animation_data.action if key.animation_data else None
    curves={fc.data_path:fc for fc in act.fcurves if not fc.mute} if act else {}
    seq=list(range(start,end+1))
    terms=[]
    vals=[]
    buf=np.empty_like(v);baseline=np.empty_like(v)
    for target in list(key.key_blocks)[1:]:
        fc=curves.get(target.path_from_id('value'))
        if not fc or target.mute or target.vertex_group:continue
        home=fc.evaluate(h)
        values=[fc.evaluate(frame)-home for frame in seq]
        if max(abs(x) for x in values)<1.e-7:continue
        target.data.foreach_get('co',buf.ravel())
        if target.relative_key==key.reference_key:
            delta=buf-v
        else:
            target.relative_key.data.foreach_get('co',baseline.ravel())
            delta=buf-baseline
        d=roots(delta)
        if np.max(np.abs(d))<1.e-8:continue
        terms.append(d.ravel());vals.append(values)
    if terms:
        signal=np.asarray(vals).T@np.asarray(terms)
        covariance=signal@signal.T
        values,basis=np.linalg.eigh(covariance)
        remain=signal.copy()
        rank=0
        error=0.
        for j in range(len(seq)-1,-1,-1):
            coeff=basis[:,j]
            peak=np.max(np.abs(coeff))
            mode=coeff@signal
            delta=(mode*peak).reshape(count,3)
            weight=coeff/peak
            if np.max(abs(delta))<1.e-8:continue
            rank+=1
            curve=[(seq[0]-1,0.)]+list(zip(seq,weight.tolist()))+[(seq[-1]+1,0.)]
            correction(p,'follicle registration • '+str(rank),np.repeat(delta,6,axis=0),curve,.24)
            remain-=np.outer(coeff,mode)
            error=np.sqrt(np.max(np.sum(remain.reshape(-1,3)**2,axis=1)))
            if error<.000047:break
        head.audit['root fit']=dict(frames=len(seq),rank=rank,maximum_microns=round(float(error)*1.e6,3))
    if previous:
        u,y,z=previous.v.T
        w=gate(y,-.071,-.169)
        inward=T._normal(xyz(-u,-.118-y,2.517-z))
        correction(previous,'root the original taper',mul(inward,.00074+.00217*w),limit=.0031)
    head.audit['follicles']=dict(roots=count,salt=int(silver.sum()),brows=count_brows,poses=len(seq))

def apply(s,ctx):
    t=ctx['take']
    if t not in LIMITS:return {}
    if s.get(STAMP):return {'revision':STAMP,'already_built':True}
    f=s.frame_current
    log=dict(take=t,revision=STAMP,keys=Counter(),samples=0,shading=[],anatomy={})
    live={};inside=[]
    for o in list(H._objects(s)):
        who=T._identity(o)
        if not who or who[0]!='live':continue
        lab=who[1]
        if lab in ('head','body','brow','teeth','lip','cavity','lash','iris','limbus','lower_lid','white','pupil','beard','oral'):
            p=at(lab,o,t,f,log)
            if lab=='oral':inside.append(p)
            else:live[lab]=p
    missing={'head','body','white','teeth','iris','lip','cavity'}-set(live)
    if missing:raise ValueError('Expression unit missing live meshes: '+repr(missing))
    try:
        if t=='Lattice':neck(live['body'],s)
        s.frame_set(LIMITS[t][1]);bpy.context.view_layer.update()
        cheek(live['head'])
        replace_orbits(live)
        for p in [live[k] for k in ('head','lip','cavity','teeth','beard') if k in live]+inside:
            mandible(p)
        jawreturn(live['head'])
        crowns(live['teeth'])
        lips(live['lip'])
        saltpepper(live['head'],live.get('beard'),live.get('brow'))
        log['keys']=dict(log['keys'])
        s[STAMP]=True
        print('RIVERGLASS',t,log['samples'],log['anatomy'],log.get('nape'),flush=True)
        return log
    finally:
        s.frame_set(f);bpy.context.view_layer.update()
