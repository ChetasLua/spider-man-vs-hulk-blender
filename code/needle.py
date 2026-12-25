"""Needle / 07 08 09. Metric close-up action on the Recovery unit.

Two passes. First load the shoulder, nape and trailing fibres. Then sample
the actual posed skin to ride the metal sole, the working fingertip and the
support hand. All effects are physical geometry, native materials, scene
lights and editable keys. No plates, bitmaps, handlers or render-time code.
"""
from types import SimpleNamespace
from math import radians, cos, sin, pi, atan2
import random
import bpy, numpy as np
from mathutils import Quaternion, Matrix, Vector, Euler
from movement import (V,X,Y,Z,R,unit,align,planar,limit,rail,ease,beat,suf,
                      Tracks,Camera,find_cast)
from keyring import appearance,scale
from cues import alter
from anatomy_hulk import gate,g,sat,xyz,mul,mix
from express import read,write
import anatomy_hulk as H
import titan,roll
from roll import spline

SPAN=(456,472,481,520)
TOUCH=[(480,0.),(493,0.),(495,.37),(496,.75),(497,.91),(498,1.),
       (501,.63),(503,.748),(505,.987),(506,.787),(508,1.),(509,.948),
       (511,.722),(512,.89),(513,.512),(514,.218),(516,.13),(519,.21)]

def turn(axis,deg):
    return Quaternion(axis,radians(deg))

def gaze(front,crown):
    fr=unit(front)
    x=unit(crown.cross(fr),X)
    return Matrix((x,-fr,x.cross(-fr))).transposed().to_quaternion()

def case_q(top,normal):
    z=unit(normal)
    y=planar(top,z)
    return Matrix((y.cross(z),y,z)).transposed().to_quaternion()

def tag(s):
    name=' '.join(s.lower().split()).removeprefix('a2 · ')
    return name[:-4] if name[-4:-3]=='.' and name[-3:].isdigit() else name

def bsdf(m):
    if m and m.use_nodes:
        return next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)

def plain(bs,key,val):
    if bs and key in bs.inputs and not bs.inputs[key].is_linked:
        bs.inputs[key].default_value=val

def tint(m,bs,key,col,what):
    sock=bs.inputs.get(key)
    if sock is None:return
    if not sock.is_linked:
        old=sock.default_value
        sock.default_value=(*(old[i]*col[i] for i in range(3)),1.)
        return
    nt=m.node_tree
    prev=sock.links[0].from_socket
    node=nt.nodes.new('ShaderNodeMixRGB')
    node.name=node.label='Needle / '+what
    node.blend_type='MULTIPLY';node.inputs[0].default_value=1.
    node.location=bs.location+Vector((-278.,97.))
    nt.links.new(prev,node.inputs[1])
    node.inputs[2].default_value=(*col,1.)
    nt.links.new(node.outputs[0],sock)

def correction(o,v,d,label,track=None):
    if not np.isfinite(d).all():raise ValueError('Non-finite tissue '+o.name)
    if np.max(abs(d))<.00001:return
    active=o.active_shape_key_index
    if not o.data.shape_keys:o.shape_key_add(name='Basis',from_mix=False)
    k=o.shape_key_add(name='Needle  /  '+label,from_mix=False)
    k.relative_key=o.data.shape_keys.reference_key
    k.data.foreach_set('co',np.ascontiguousarray(v+d,'f').ravel())
    if track:
        for f,w in track:
            k.value=float(w);k.keyframe_insert(data_path='value',frame=f,group='Load and release')
        k.value=0.
    else:k.value=1.
    o.active_shape_key_index=active

def material(name,c,rough=.47,metal=0.,emit=0.,grain=0.):
    m=bpy.data.materials.new('Needle  /  '+name);m.use_nodes=True;m.diffuse_color=(*c,1.)
    nt=m.node_tree
    bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    for key,value in [('Base Color',(*c,1.)),('Roughness',rough),('Metallic',metal),
                      ('Emission Color',(*c,1.)),('Emission Strength',emit)]:
        bs.inputs[key].default_value=value
    if grain:
        uv=nt.nodes.new('ShaderNodeTexCoord');uv.location=(-1270,126)
        q=nt.nodes.new('ShaderNodeTexNoise');q.location=(-1025,122)
        nt.links.new(uv.outputs['Object'],q.inputs[0])
        for key,value in [('Scale',grain),('Detail',4.7),('Roughness',.674),('Distortion',.12)]:
            q.inputs[key].default_value=value
        r=nt.nodes.new('ShaderNodeValToRGB');r.location=(-746,143)
        nt.links.new(q.outputs[0],r.inputs['Fac'])
        for el,k,v in zip(r.color_ramp.elements,[.311,.693],[.32,1.75]):
            el.position=k;el.color=(*(d*v for d in c),1.)
        nt.links.new(r.outputs[0],bs.inputs['Base Color'])
        b=nt.nodes.new('ShaderNodeBump');b.location=(-552,-146)
        nt.links.new(q.outputs[0],b.inputs['Height'])
        b.inputs['Strength'].default_value=.542;b.inputs['Distance'].default_value=.106/grain
        nt.links.new(b.outputs[0],bs.inputs['Normal'])
    return m

def mesh(col,name,v,faces,mats,mi=None,smooth=False):
    d=bpy.data.meshes.new('Needle  /  '+name)
    d.from_pydata(v,[],faces)
    for m in mats:d.materials.append(m)
    if mi is not None:d.polygons.foreach_set('material_index',np.ascontiguousarray(mi,'i'))
    if smooth:d.polygons.foreach_set('use_smooth',np.ones(len(faces),'?'))
    d.update()
    o=bpy.data.objects.new(d.name,d);col.objects.link(o)
    return o

class Mason:
    def __init__(self,col,label,materials,seed):
        self.col=col;self.name=label;self.mats=materials
        self.v=[];self.f=[];self.m=[];self.r=random.Random(seed)
    def face(self,ix,f,k):
        self.f.append(tuple(ix+t for t in f));self.m.append(k)
    def box(self,p,dim,k,ang=(0.,0.,0.)):
        ix=len(self.v);R0=Euler(ang).to_matrix()
        for z in [-.5,.5]:
            for x,y in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]:
                self.v.append(Vector(p)+R0@V(x*dim[0],y*dim[1],z*dim[2]))
        for f in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
            self.face(ix,f,k)
    def shaft(self,a,b,r,q,k,n=10):
        a=Vector(a);b=Vector(b)
        ii=len(self.v);basis=unit(b-a).to_track_quat('Z','Y')
        for p,rad in ((a,r),(b,q)):
            for j in range(n):
                phi=j*2*pi/n
                self.v.append(p+basis@V(rad*cos(phi),rad*sin(phi),0))
        for j in range(n):self.face(ii,(j,(j+1)%n,(j+1)%n+n,j+n),k)
        self.face(ii,range(n-1,-1,-1),k);self.face(ii,range(n,2*n),k)
    def stone(self,p,rad,k,tilt=None,n=6):
        # Stagger the fractured top and foot; keep a second abrupt plane
        # between them instead of a regular prism.
        r=self.r.uniform
        q=Euler(tilt or (r(-.37,.31),r(-.31,.55),r(0.,pi))).to_matrix()
        ix=len(self.v);origin=Vector(p);corners=[]
        for j in range(n):
            a=(j+r(-.224,.224))*2*pi/n
            f=r(.68,1.21)
            corners.append((rad[0]*f*cos(a),rad[1]*f*sin(a)))
        for h,fac in [(-.69,.91),(.288,1.),(.84,.79)]:
            for x,y in corners:
                self.v.append(origin+q@V(x*fac+r(-.09,.09)*rad[0],y*fac+r(-.09,.09)*rad[1],rad[2]*(h+r(-.251,.211))))
        for t in range(2):
            for j in range(n):
                a=ix+t*n+j;b=ix+t*n+(j+1)%n
                self.face(0,(a,b,b+n),k);self.face(0,(a,b+n,a+n),k)
        for j in range(1,n-1):
            self.face(ix,(0,j+1,j),k)
            self.face(ix+2*n,(0,j,j+1),k)
    def finish(self,bevel=0.):
        ob=mesh(self.col,self.name,self.v,self.f,self.mats,self.m)
        if bevel:
            mod=ob.modifiers.new('Fracture edges','BEVEL');mod.width=bevel;mod.segments=2
        return ob

def lamp(col,n,name,p,t,power,color,size,angle=130.,kind='AREA',who=None):
    key='Needle / %02d / '%n+name
    l=bpy.data.lights.new(key,kind)
    o=bpy.data.objects.new(key,l);col.objects.link(o)
    o.location=p;l.color=color;l.energy=power;l.use_shadow=True
    if t is not None:o.rotation_euler=unit(t-p).to_track_quat('-Z','Y').to_euler()
    if kind=='AREA':
        l.shape='RECTANGLE';l.size=size[0];l.size_y=size[1];l.spread=radians(angle)
    else:
        l.shadow_soft_size=size
        if kind=='SPOT':
            l.spot_size=radians(angle);l.spot_blend=.63
    appearance(o,SPAN[n-7],SPAN[n-6]-1)
    if who is not None and hasattr(o,'light_linking'):
        o.light_linking.receiver_collection=who
    return o

def lock(ob,f,bank,p,q,sc=None):
    b=bank(ob)
    b.push('location',f,p,ob.location)
    b.push('rotation_quaternion',f,q,ob.rotation_quaternion)
    if sc is not None:b.push('scale',f,sc,ob.scale)

def free(ob,f,bank):
    b=bank(ob)
    return (Vector(b.read('location',f,ob.location)),
            b.qread('rotation_quaternion',f,ob.rotation_quaternion),
            Vector(b.read('scale',f,ob.scale)))

def focus(c,d,fstop):
    dof=c.ob.data.dof
    dof.use_dof=True;dof.focus_object=None
    c.d.push('dof.focus_distance',c.f,(d,),(dof.focus_distance,))
    c.d.push('dof.aperture_fstop',c.f,(fstop,),(dof.aperture_fstop,))

def cue_lamp(o,seq):
    vals={f:spline(f,seq)[0] for f in range(456,520)}
    return alter(o.data,'energy',vals)

def group(s,label,objects):
    col=bpy.data.collections.new('Needle receivers / '+label)
    for o in objects:
        if not o.library and o.type in {'CURVES','MESH','CURVE'}:col.objects.link(o)
    return col

def amber(s,ctrl,col,out):
    # Retain the failure, battery and momentary switch drivers. Adjust
    # spectral balance on the diode itself; no second luminous screen.
    out['diodes']=[]
    for m in list(bpy.data.materials):
        name=tag(m.name)
        if not ('beacon |' in name and name.endswith(('hot cathode','ruby guide'))):continue
        bs=bsdf(m)
        if not bs:continue
        sock=bs.inputs['Emission Color']
        if sock.is_linked:continue
        ad=m.node_tree.animation_data
        if ad:
            for fc in ad.drivers:
                if fc.data_path==sock.path_from_id('default_value') and fc.array_index in (1,2):
                    fac=(1.013 if fc.array_index==1 else .009)
                    fc.driver.expression=str(fac)+'*('+fc.driver.expression+')'
            if ad.action:
                for fc in ad.action.fcurves:
                    if fc.data_path!=sock.path_from_id('default_value') or fc.array_index!=0:continue
                    for k in fc.keyframe_points:
                        t=k.co[0]
                        q=.628 if t<472 else (.674 if t<481 else .939 if t<493 else .773)
                        k.co[1]*=q;k.handle_left[1]*=q;k.handle_right[1]*=q
                    fc.update()
        sock.default_value[2]=.00018
        out['diodes'].append(m.name)
    flash=lamp(col,9,'T / contact bounce',V(0.,.0093,.0116),None,.0021,
               (1.,.192,.009),.0063,kind='POINT')
    flash.parent=ctrl
    for f,w in [(481,.0043),(483,.0091),(488,.0101),(491,.0076),(493,.0022),
                (495,.0058),(497,.0091),(499,.0086),(500,.0003),(501,.0),(504,.0),
                (505,.0044),(506,0.),(507,.0),(508,.0043),(509,.0011),(510,.0),
                (511,0.),(512,.0039),(513,.00036),(514,0.),(519,0.)]:
        flash.data.energy=w
        flash.data.keyframe_insert('energy',frame=f,group='Incandescent spill')

def grit(s,col,out):
    """Ruptured damp screed. Crush the rail foot into oxide and form small
    blisters of trapped water in the low cuts between the larger stones."""
    A=V(9.,0.,0.);Q=R(-21.6);rot=(0.,0.,radians(-21.6))
    for o in list(s.objects):
        k=tag(o.name)
        if o.type=='LIGHT':
            fac={'sodium key':1.13,'window edge':.687,'traveller':.652,
                 'hip • thin cool edge':.831,'gate • sodium rake':.674}.get(k)
            if fac:scale(o.data,'energy',fac)
        elif k=='slab / pitted granite' and o.type=='MESH':
            v=H._basis(o.data);x,y,z=v.T;x=x-9.
            kerf=y+.0357+.031*x+.0017*np.sin(129.*x)
            vein=x+.031-.016*np.sin(17.*y)
            channel=(g(kerf,.00159)*gate(x,-.043,.026)
                     +g(vein,.00171)*gate(y,.064,.009))
            grit=.000131*np.sin(423.*x+19.*y)*np.cos(398.*y+22.*x)
            w=.63+.37*np.cos(x*62.+y*54.)
            correction(o,v,xyz(0.,0.,grit*w-.00099*channel),'screed shrinkage')
    for m in list(bpy.data.materials):
        k=tag(m.name);bs=bsdf(m)
        if not bs or m.library:continue
        if 'iron-rich screed' in k:
            tint(m,bs,'Base Color',(.981,.902,.986),'film of iron oxide')
            plain(bs,'Roughness',.643);plain(bs,'Specular IOR Level',.135)
            plain(bs,'Coat Weight',.0);plain(bs,'Coat Roughness',.462)
        elif k in ('b · feldspar','b · quartz','b · glimmer','b · flint'):
            fac={'b · feldspar':.147,'b · quartz':.056,'b · glimmer':.145,'b · flint':.691}[k]
            tint(m,bs,'Base Color',(fac,.87*fac,.79*fac),'embedded mineral')
            plain(bs,'Roughness',.327);plain(bs,'Metallic',.313)
        elif k.startswith('shard '):
            tint(m,bs,'Base Color',(.64,.68,.79),'fracture')
            plain(bs,'Roughness',.241)
        elif k in ('track / wear strips','catch - corrosion'):
            tint(m,bs,'Base Color',(1.36,1.13,.939),'track wear')
            plain(bs,'Roughness',.333)
        elif 'pearl silk' in k:
            tint(m,bs,'Base Color',(.589,.634,.713),'drag line')
            plain(bs,'Roughness',.431);plain(bs,'Metallic',.21)
    mats=[
        material('Crushed sienna',(.064,.025,.013),.339,.071,grain=1415.),
        material('Cinders',(.019,.012,.011),.274,.087,grain=1091.),
        material('Red grit',(.095,.048,.026),.416,.177,grain=1396.),
        material('Jet',(.011,.009,.012),.203,.34,grain=976.),
        material('Oxide',(.142,.053,.019),.371,.459,grain=1344.),
        material('Channel grease',(.0037,.0036,.0048),.318,.196,grain=488.),
        material('Damp crushed quartz',(.062,.048,.039),.166,.373,grain=1877.)]
    for i in (0,1,3,6):
        bs=bsdf(mats[i])
        plain(bs,'Coat Weight',.362);plain(bs,'Coat Roughness',.137)
    b=Mason(col,'Rain-hardened clay / aggregates',mats,38173)
    r=b.r;u=r.uniform;count=0
    for _ in range(684):
        x=u(-.088,.211);y=u(-.143,.141)
        if x<-.058+.38*y or x*x+y*y<.000435:continue
        fall=r.choice((.0018,.0021,.0041,.0056))
        k=r.choice((0,0,1,1,1,2,3,3,6))
        # Small groups of fines form around larger embedded grains.
        for j in range(r.randint(2,13)):
            dx=r.gauss(0.,fall);dy=r.gauss(0.,fall*.751)
            rad=(u(.00077,.00237) if j==0 else min(.00166,.00017+r.expovariate(2365.)))
            if y>.053:rad*=1.24
            a=x+dx;d=y+dy
            if a*a+d*d<.00043:continue
            b.stone(A+V(a,d,.000025),V(rad,rad*u(.58,1.24),rad*u(.29,.791)),
                    k if j==0 else r.choice((k,k,0,1,3,6)),n=r.choice((4,5,6)))
            count+=1
    for _ in range(143):
        x=u(-.039,.232);y=-.0357-.031*x-.0017*sin(129.*x)+r.choice((-1.,1.))*u(.00048,.00135)
        rad=u(.00026,.00143)
        b.stone(A+V(x,y,.000018),V(1.46*rad,.638*rad,.317*rad),r.choice((0,1,2,3)))
    gravel=b.finish();appearance(gravel,456,471);out['gravel']=count+143
    stones=group(s,'Rain on grit',[gravel]+[o for o in s.objects if tag(o.name).startswith(
                  ('shale /','b • clay and mica','catch • broken oxide'))])
    b=Mason(col,'Gate / broken bead and dirt seal',mats,778)
    for x,z,rad,k,y in [(-.0613,.0136,.00347,4,-.106),
                           (-.0622,.0168,.00169,5,-.115),
                           (-.0741,.0287,.00271,1,-.136),
                           (-.0727,.0302,.00102,4,-.117)]:
        b.shaft(A+Q@V(x,y,z),A+Q@V(x,.19,z),rad,rad*.94,k,13)
    for x,y,z,w,d,h,k in [
            (-.0734,-.0577,.0244,.046,.055,.041,5),
            (-.0777,-.0577,.0441,.041,.055,.0073,1),
            (-.0526,-.0584,.0267,.0031,.053,.0244,5),
            (-.0687,-.0336,.0343,.034,.0073,.015,4),
            (-.0655,-.0334,.0363,.035,.0076,.013,5)]:
        b.box(A+Q@V(x,y,z),(w,d,h),k,rot)
    for j in range(5):
        a=-.0463-j*.00612
        b.box(A+Q@V(-.051,a,.0237),(.0021,.0037,.022),1,rot)
    appearance(b.finish(.000814),456,471)
    b=Mason(col,'Gate / curled delamination',mats,39183)
    for j in range(726):
        x,y,z=r.choice(((-.0587,u(-.108,.16),.01371),
                     (-.0552,u(-.11,.16),.00692),(-.0721,u(-.036,.146),.0281),
                     (-.0508,u(-.084,-.035),.0322)))
        rad=min(.0027,.00033+r.expovariate(1437.))
        b.stone(A+Q@V(x+u(-.0014,.0014),y,z+u(-.0014,.0009)),
                V(rad,rad*u(.61,1.63),rad*u(.39,1.02)),r.choice((0,0,1,3,4,4)),n=5)
    appearance(b.finish(),456,471)
    # Gravel is carried by the skid before the tether lifts the housing.
    for j in range(21):
        rad=u(.00037,.00137)
        b=Mason(col,'Skitter / %02d'%j,mats,3712+j)
        b.stone(V(0.,0.,0.),V(rad,.743*rad,.56*rad),r.choice((0,1,2,3,6)),n=5)
        ob=b.finish();appearance(ob,456,471)
        f0=r.choice((460,461,462,464,465,465,466))
        p=A+V(-.012-.0021*(f0-460),u(-.014,.009),.00019)
        drift=V(u(-.018,.011),u(-.029,.026),0.)
        height=u(.0014,.009);angle=u(-3.7,2.86)
        for f in range(f0-1,f0+6):
            w=min(1.,max(0.,(f-f0+.488)/4.))
            ob.location=p+drift*w+Z*(4.*w*(1.-w)*height)
            ob.rotation_euler=Euler((angle*w,1.3*angle*w,-.75*angle*w))
            ob.keyframe_insert('location',frame=f);ob.keyframe_insert('rotation_euler',frame=f)
    lamp(col,7,'Cool slot / west bank',A+V(.041,.258,.162),A+V(.037,.044,0.),
         .231,(.476,.723,1.),(.172,.017),68.,who=stones)
    lamp(col,7,'Iron lip',A+V(.067,.131,.046),A+V(-.033,.007,.007),
         .0092,(1.,.523,.257),(.071,.011),57.)

def filament(ob,f,bank,start,end,fac):
    _,q,sc=free(ob,f,bank)
    z=end-start
    spin=align(q@Z,z)@q
    sc=V(sc.x*fac,sc.y*fac,max(.001,z.length))
    lock(ob,f,bank,start,spin,sc)

def weight_lines(lines):
    for i,o in lines.items():
        if i>4:continue
        v=H._basis(o.data)
        t=np.clip(v[:,2],0.,1.)
        belly=4.*t*(1.-t)
        # Local Y is set by the line's world vertical. The bundle bellies
        # on pickup, snaps straight and pays out as the sole lifts.
        d=xyz((.0013+.00047*i)*np.sin(t*7.23+1.7*i),-.0064-.00083*i,0.)*belly[:,None]
        correction(o,v,d,'Catenary / %02d'%i,
                   [(459,1.),(460,.87),(462,.49),(464,.72),(465,.41),(466,.09),(468,.16),(470,.28)])

def pickup(c,ctrl,bank,lines,out):
    f=c.f;roll.sensor(c,-5.6,-.8,1.)
    p,q,sc=free(ctrl,f,bank)
    seat=min((q@V(x,y,.00009)).z for x in (-.011,.011) for y in (-.017,.017))
    pad=.000216+.000036*sin(f*1.86)
    p.z+=(pad-seat-p.z)*(1.-ease(f,465,467))
    lock(ctrl,f,bank,p,q)
    for i,o in lines.items():
        if i>4 or not 459<=f<=470:continue
        a,u,b=free(o,f,bank)
        anchor=p+q@V(.0031*(i-2),.0032*(i%3-1),.00727)
        filament(o,f,bank,anchor,a+u@Z*b.z,.515 if i==0 else .733)
    focus(c,.5538+.0013*ease(f,467,470),2.186)
    if f<=465:out['shoe_mm'][str(f)]=round((p.z+seat)*1000.,3)
    return p,q

def flecks(mat,bs,skin):
    """Metre-scale pigment, raised weft or skin pores; vary the specular lobe
    separately. All detail remains sewn to the original neutral coordinates."""
    chart=H.REST if skin else 'R2 · bind position'
    nt=mat.node_tree
    tx=next((n for n in nt.nodes if n.type=='ATTRIBUTE' and n.attribute_name==chart),None)
    if not tx:
        if not skin:return
        tx=nt.nodes.new('ShaderNodeAttribute');tx.attribute_name=chart
    def node(kind,title,x,y):
        n=nt.nodes.new('ShaderNode'+kind)
        n.name=n.label='Needle • '+title
        n.location=bs.location+Vector((x,y))
        return n
    def bind(sock,v):
        if hasattr(v,'is_output'):nt.links.new(v,sock)
        else:sock.default_value=v
    def prior(sock):
        if sock.is_linked:return sock.links[0].from_socket
        try:return tuple(sock.default_value)
        except TypeError:return float(sock.default_value)
    def noise(a,scale,detail,name,y):
        t=node('TexNoise',name,-1334,y)
        bind(t.inputs['Vector'],a)
        t.inputs['Scale'].default_value=scale
        t.inputs['Detail'].default_value=detail;t.inputs['Roughness'].default_value=.681
        t.inputs['Distortion'].default_value=.37
        return t.outputs['Fac']
    def ramp(source,a,b,name,x,y,e=.33,f=.667):
        r=node('ValToRGB',name,x,y)
        for elem,p,col in zip(r.color_ramp.elements,(e,f),(a,b)):
            elem.position=p;elem.color=(*col,1.)
        bind(r.inputs['Fac'],source);return r.outputs['Color']
    def gain(port,c,w,name,y):
        sock=bs.inputs[port]
        a=node('MixRGB',name,-322,y)
        a.blend_type='MULTIPLY';bind(a.inputs[0],w)
        bind(a.inputs[1],prior(sock));bind(a.inputs[2],c)
        bind(sock,a.outputs[0])
    def height(port,v,strength,mm,y):
        sock=bs.inputs[port]
        a=node('Bump',port+' / relief',-357,y)
        if sock.is_linked:bind(a.inputs['Normal'],prior(sock))
        bind(a.inputs['Height'],v)
        bind(a.inputs['Distance'],mm*.001);bind(a.inputs['Strength'],strength)
        bind(sock,a.outputs[0])
    v=tx.outputs['Vector'];st=node('VectorMath','Grain',-1773,-1043)
    st.operation='MULTIPLY';bind(st.inputs[0],v)
    bind(st.inputs[1],(.714,1.44,2.23) if skin else (1.91,1.37,.673))
    grain=noise(st.outputs[0],46.3 if skin else 114.,4.7,'Binder',-817)
    cells=noise(v,656. if skin else 873.,2.3,'Cuticle' if skin else 'Combed yarn',-1174)
    if skin:
        low=(.34,.35,.3);hi=(.98,.92,.86)
        dye=ramp(grain,low,hi,'Moss and olive',-933,-738,.29,.701)
        gain('Base Color',dye,.763,'Capillary shade',-743)
        rough=ramp(grain,(.629,)*3,(.184,)*3,'Worn surface',-946,-1111,.301,.736)
        sock=bs.inputs['Roughness']
        mixn=node('MixRGB','Epidermis / roughness',-561,-1042)
        bind(mixn.inputs[0],.667);bind(mixn.inputs[1],prior(sock));bind(mixn.inputs[2],rough)
        bind(sock,mixn.outputs[0])
        oil=ramp(cells,(.049,)*3,(.715,)*3,'Fine perspiration',-943,-1439,.341,.604)
        bind(bs.inputs['Coat Weight'],oil)
        coat=ramp(grain,(.2,)*3,(.085,)*3,'Break up the wet film',-946,-1731)
        bind(bs.inputs['Coat Roughness'],coat)
        pores=noise(v,218.,3.71,'Shoulder pores',-1673)
        height('Normal',pores,.72,.74,-1299)
        height('Normal',cells,.398,.218,-1527);height('Normal',grain,.62,1.9,-1600)
        height('Coat Normal',pores,.93,.82,-1700);height('Coat Normal',cells,.5,.15,-1744)
        plain(bs,'Specular IOR Level',.286);plain(bs,'Subsurface Weight',.037)
    else:
        dye=ramp(grain,(.58,.49,.446),(1.147,1.206,1.146),'Yarn abrasion',-934,-837)
        gain('Base Color',dye,.751,'Scuffed twill',-974)
        height('Normal',cells,.312,.098,-1351)
        plain(bs,'Coat Weight',.039);plain(bs,'Sheen Weight',.123)
        plain(bs,'Specular IOR Level',.301)

def fabric(s,out):
    out['surfaces']=[]
    for m in list(bpy.data.materials):
        if m.library or not m.users:continue
        k=tag(m.name);bs=bsdf(m)
        if not bs:continue
        if k.startswith('h2 / skin • live tissue'):
            flecks(m,bs,True)
            out['surfaces'].append(m.name)
        elif k.startswith('r2 · s / '):
            sub=k[len('r2 · s / '):]
            if sub in ('structural knit','crimson','compression','cowl','glove'):
                flecks(m,bs,False)
                out['surfaces'].append(m.name)
                tint(m,bs,'Base Color',(1.192,.961,1.017),'undyed relief')
            elif sub in ('pewter web','panel welt'):
                tint(m,bs,'Base Color',(1.73,1.91,2.13),'polished ridges')
                plain(bs,'Roughness',.339);plain(bs,'Metallic',.616)
            elif sub in ('anodised reservoir','moulded receiver'):
                tint(m,bs,'Base Color',(.438,.532,.604),'tempered carrier')
            elif sub=='optical grille':
                tint(m,bs,'Base Color',(.652,.724,.81),'shade under brow')

def mantle(o,label,out):
    v=H._basis(o.data);x,y,z=v.T
    a=np.abs(x)
    skin=gate(y,.022,.147)*gate(z,1.819,2.041)*gate(z,2.539,2.387)
    far=gate(x,-.037,.18)*gate(x,.666,.492)
    near=gate(x,-.045,-.196)*gate(x,-.69,-.53)
    ridge=z+.32*(x-.278)+.008*np.sin(27.*x)
    dome=g(x-.266,.231)*g(ridge-2.239,.142)*far
    lip=g(x-.309,.178)*g(ridge-2.112,.029)*far
    delt=g(x-.451,.149)*g(z-2.224,.122)*far
    beam=g(x+.337,.231)*g(z-2.187-.362*(x+.276),.119)*near
    ledge=g(x+.296,.247)*g(z-2.073-.38*(x+.294),.022)*near
    cable=g(a-.098+.119*(z-2.21),.046)*g(z-2.317,.217)
    bundle=g(x-.094,.079)*g(z-2.311,.148)
    sulcus=g(x+.047+.151*(z-2.227),.044)*g(z-2.249,.227)
    strain=.47*np.sin(169.*ridge+14.*x+2.7*np.cos(41.*x))+.53*np.sin(144.*z-31.*y+77.*a)
    lift=.0171*dome+.014*delt-.009*beam+.012*cable+.009*bundle
    release=-.004*lip-.003*ledge-.004*sulcus+.0006*strain
    delta=xyz(.011*delt+.006*beam, lift+release,
              .017*dome+.009*delt-.006*beam+.007*cable-.002*lip-.002*ledge)*skin[:,None]
    correction(o,v,delta,'Far scapula / rollover',
               [(472,.314),(476,.41),(478,.496),(480,.42),(481,.227),(485,.31),
                (489,.313),(492,.361),(496,.577),(498,.836),(502,.936),(505,.983),
                (508,.971),(512,.861),(515,.82),(518,.713),(519,.687)])
    # At the cervicothoracic socket the pad flattens first, then a rolling
    # concentric shoulder of skin rises around its metal sole. The flexors
    # underneath lag the compression by one to two frames.
    dx=x+.129;dz=z-2.276-.066*dx
    r=np.hypot(dx/.042,dz/.052)
    rear=gate(y,.03,.129)
    depression=g(r,1.12)*rear
    rolloff=g(r-1.18,.428)*rear
    channel=g(r-1.769,.224)*rear
    tendon=g(x+.154-.217*(z-2.264),.024)*g(z-2.347,.154)*rear
    p=-.0129*depression+.0039*rolloff-.0021*channel+.0034*tendon
    d=xyz(.082*rolloff*dx,p,.086*rolloff*dz-.0068*depression)
    correction(o,v,d,'C7 / compression and elastic return',TOUCH)
    hammock=g(z-2.257,.162)*g(x+.133,.176)*gate(y,.023,.142)
    slope=g(z-2.218,.198)*g(x+.335,.186)*gate(y,.029,.148)
    # As the neck contracts the loaded trapezius rises and the nearer
    # shoulder rotates down. Keep the die clear of the rolling deltoid.
    correction(o,v,xyz(.017*slope,.042*hammock-.023*slope,.021*hammock-.018*slope),
            'Shoulder depression under pinch',
            [(481,.029),(490,.116),(493,.291),(496,.489),(498,.673),
             (503,.953),(505,1.),(509,.937),(511,.708),(514,.114),(518,.019)])
    bulge=xyz(.0042*delt-.0024*beam,.0081*cable+.0075*beam+.011*dome,.011*dome+.0061*cable)
    correction(o,v,bulge*skin[:,None],'Held breath',
               [(481,.217),(489,.457),(494,.069),(497,.889),(499,.967),
                (502,.663),(504,.587),(506,.963),(510,.868),(512,.815),(514,1.),(519,.301)])
    part=SimpleNamespace(o=o,n=len(v),v=v)
    colour=read(part,H.COLOUR)
    if colour is not None:
        mottling=np.sin(50.*x-73.*z+11.*y)*np.cos(79.*x+17.*z)+.73*np.sin(125.*z+144.*x)
        tone=skin*(.133*dome+.084*beam-.245*ledge-.289*lip-.21*sulcus+.122*cable+.091*mottling)
        wash=(1.+tone-.18*channel-.118*depression)[:,None]
        write(part,H.COLOUR,colour*wash*np.array((.9,.93,.72),'f'))
    o.data.update();out['anatomy'].append([o.name,label,len(v)])

def napecurls(o,label):
    v=H._basis(o.data);x,y,z=v.T
    lower=gate(z,2.796,2.54)*gate(y,-.098,.071)
    crown=gate(z,2.663,2.835)
    mess=.65*np.sin(x*88.+y*36.+z*17.)+.35*np.cos(115.*x-99.*y)
    tail=g(x+.06,.129)
    ends=.738 if label=='scalp' else 1.
    d=.3*xyz(.089*x*lower-.011*crown,
          (.035+.009*tail+.012*mess)*lower+.008*crown,
          -(.064+.016*tail+.015*mess)*lower+.008*crown*mess)
    correction(o,v,d*ends,'Lower occipital curls',
               [(472,.37),(478,.54),(480,.56),(481,.681),(484,.628),(491,.736),
                (495,.836),(498,.989),(501,.932),(504,1.),(509,.964),(512,.841),
                (515,.574),(518,.501),(519,.564)])
    if label in ('curl','wisp','fibres'):
        correction(o,v,xyz(.019*lower*mess,.009*mess*lower,.021*lower),
                   'Rooted nape / recoil',
                   [(481,.417),(485,.29),(489,.59),(496,.893),(498,.14),(502,.369),
                    (506,.071),(509,.133),(513,.673),(516,.93),(519,.044)])

def comb(o,out):
    me=o.data;pos=me.attributes.get('position')
    if pos is None or len(pos.data)%9:return
    v=np.empty((len(pos.data),3),'f');pos.data.foreach_get('vector',v.ravel())
    q=v.reshape(-1,9,3)
    x,y,z=q[:,0].copy().T
    rng=np.random.default_rng(7139)
    u=rng.uniform(-1.,1.,len(x)).astype('f')
    v1=rng.uniform(-1.,1.,len(x)).astype('f')
    locks=.63*np.cos(84.*x-43.*y+53.*z)+.37*np.sin(171.*x+131.*y)
    strands=(v1>.891).astype('f')
    tremor=(.018*locks+.014*u+.017*strands)
    side=gate(abs(x),.007,.083)
    lower=gate(z,2.822,2.532)*gate(y,-.115,.055)
    nape=gate(y,-.052,.073)*(.381+.619*gate(z,2.793,2.541))
    crown=gate(z,2.676,2.814)
    t=np.linspace(0.,1.,9,dtype='f')[None,:,None]
    w=t**1.431
    normal=titan._normal(q-np.array((.0,-.079,2.689),'f'))
    def stack(a):return a[:,None,None]
    # Split each of the guide locks into small loose families. Small tufts
    # over the ear, longer at the nuchal hairline; roots remain in the bed.
    bend=.22*stack(lower)*(.137+.59*t+.273*w)
    q+=bend*xyz(.101*x+.021*locks,.086+tremor,-.143-.019*side+tremor)[:,None,:]
    q+=w*xyz(-.016*crown+.017*nape*locks,.019*crown-.004*side,
             -.041*nape+.012*crown*locks)[:,None,:]
    q+=.25*normal*(.006+t)*stack((.017+tremor)*nape+.009*crown)
    q[:,:,0]+=(np.sin(t[:,:,0]*9.5+4.*u[:,None])*t[:,:,0]*
               (.0041+.006*strands+.0027*locks)[:,None])
    q[:,:,1]+=np.sin(t[:,:,0]*7.4+4.*v1[:,None])*t[:,:,0]*(.006*nape)[:,None]
    pos.data.foreach_set('vector',v.ravel())
    rad=me.attributes.get('radius')
    if rad and len(rad.data)==len(v):
        r=np.empty(len(v),'f');rad.data.foreach_get('value',r)
        r*=(1.268+.163*side+.249*nape-.113*strands).repeat(9)
        rad.data.foreach_set('value',r)
    dye=me.attributes.get('Titan / cuticle')
    if dye and len(dye.data)==len(v):
        rgb=np.empty((len(v),4),'f');dye.data.foreach_get('color',rgb.ravel())
        salt=.004*strands*nape
        rgb[:,:3]*=np.array((.62,.55,.5),'f')
        rgb[:,:3]+=((salt[:,None]*(.38+.79*t[0,:,0])).ravel()[:,None]*
                     np.array((.871,.943,1.),'f'))
        dye.data.foreach_set('color',rgb.ravel())
    me.update_tag();out['filaments']=int(len(x))

def nuchal(sc,bed,guide,out):
    """Secondary guard hairs fixed to the actual low occipital bed at
    peak compression. The bend grows out of the sculpt, not a scalp shell."""
    if bed is None or guide is None:return
    sc.frame_set(505)
    me=bed.data
    base=H._basis(me)
    v=base.copy()
    if me.shape_keys:
        for k in me.shape_keys.key_blocks:
            if k==me.shape_keys.reference_key or k.mute or k.value<.0001:continue
            a=np.empty_like(base)
            k.data.foreach_get('co',a.ravel())
            v+=float(k.value)*(a-base)
    x,y,z=base.T
    targets=np.flatnonzero((y>-.031)&(z<2.815)&(np.abs(x)<.216))
    if len(targets)<14:return
    rng=np.random.default_rng(517289)
    count=1216;n=count*9
    ids=rng.choice(targets,size=count,replace=True)
    roots=v[ids].repeat(9,axis=0)[:,None,:]
    normal=titan._normal(roots-np.asarray((.0,-.078,2.689),'f'))
    t=np.linspace(0.,1.,11,dtype='f')[None,:,None]
    def family():
        return rng.uniform(-1.,1.,(count,1,1)).astype('f').repeat(9,axis=0)
    def tuft():
        return rng.uniform(-1.,1.,(n,1,1)).astype('f')
    curl=family();lean=family();fluff=tuft()
    long=(fluff>.811).astype('f')
    normal=titan._normal(.63*normal+.37*np.array((.0,1.,.0),'f'))
    lateral=titan._normal(np.cross(normal,np.asarray((.0,.0,1.),'f')))
    familydir=titan._normal(normal*np.array((.338,.511,.0),'f')+
                           np.array((-.16,.091,-1.),'f')+.37*lean*lateral)
    w=gate(t,0.,.32)
    wiggle=np.sin(8.9*t+1.7*curl+.29*fluff)*w
    plume=roots+rng.normal(0.,.00411,(n,1,3)).astype('f')
    rise=.034+.011*curl+.009*long+.006*tuft()
    path=plume+normal*(-.017+.051*w+.014*wiggle+.009*fluff*w)
    path=path+t*familydir*rise+lateral*(.013*wiggle+.007*fluff*w+.012*lean*t)
    path+=normal*(.016*t**1.63)*fluff
    path+=rng.normal(0.,.00061,path.shape).astype('f')*w
    radius=(.000312+.000126*tuft())*(1.-.923*t**1.819)
    sheen=(.007+.003*tuft()+.003*sat(lean))*(.5+.5*w)
    rgb=sheen*np.array((1.,.82,.7),'f')
    name='Needle / nuchal guard hairs'
    data=bpy.data.hair_curves.new(name)
    data.add_curves([11]*n)
    data.attributes['position'].data.foreach_set('vector',np.ascontiguousarray(path,'f').ravel())
    rad=data.attributes.get('radius') or data.attributes.new('radius','FLOAT','POINT')
    rad.data.foreach_set('value',np.ascontiguousarray(radius,'f').ravel())
    titan._strand_tint(data,rgb)
    data.materials.append(guide.data.materials[0])
    o=bpy.data.objects.new(name,data)
    o.parent=guide.parent;o.parent_type=guide.parent_type;o.parent_bone=guide.parent_bone
    o.matrix_parent_inverse=guide.matrix_parent_inverse.copy();o.matrix_basis=guide.matrix_basis.copy()
    for col in guide.users_collection:col.objects.link(o)
    data.update_tag();out['nape_strands']=n
    return o

def anatomy(s,out,cast):
    body=bed=guide=None;giant=[];scarlet=[];hair=[]
    for o in list(s.objects):
        if o.library or not o.data or o.data.library:continue
        if o.type=='CURVES' and tag(o.name).startswith('titan / combed'):
            comb(o,out);hair.append(o);giant.append(o);guide=o;continue
        if o.type!='MESH' or not len(o.data.vertices):continue
        family,label=titan._identity(o) or (None,None)
        if family=='live':
            giant.append(o)
            if label=='vasculature':o.hide_render=True;o.animation_data_clear()
            if label in ('body','vasculature'):
                mantle(o,label,out)
                if label=='body':body=o
            elif label in ('curl','wisp','scalp','grey','fibres'):
                napecurls(o,label);hair.append(o)
                if label=='scalp':bed=o
        elif (o.parent==cast[0].ob or
              any(m.type=='ARMATURE' and m.object==cast[0].ob for m in o.modifiers)):
            scarlet.append(o)
    if body is None:raise RuntimeError('Needle / missing weight-bearing body')
    tufts=nuchal(s,bed,guide,out)
    if tufts:giant.append(tufts);hair.append(tufts)
    out['receiver_count']=[len(giant),len(scarlet),len(hair)]
    return body,group(s,'shoulder',giant),group(s,'red knit',scarlet),group(s,'comb',hair)

def spectrum(m,n,value,power,cut):
    # Key an attenuation factor, not the existing driven/emissive source.
    nt=m.node_tree;old=n.inputs[value]
    drive=nt.nodes.new('ShaderNodeMath');drive.operation='MULTIPLY'
    drive.label='Needle / '+cut
    drive.location=n.location+Vector((-267.,91.))
    if old.is_linked:nt.links.new(old.links[0].from_socket,drive.inputs[0])
    else:drive.inputs[0].default_value=float(old.default_value)
    k=drive.inputs[1]
    for f,p in power:
        k.default_value=p;k.keyframe_insert(data_path='default_value',frame=f,group='Reverse / glass')
    nt.links.new(drive.outputs[0],old)

def lites(s,col,out,c):
    """Eight's floor of haze is a volume surrounding the actual emitter.
    Power the low-angle arc through the existing gimbal, not a lens flare."""
    source=next((o for o in s.objects if 'west • cyan projector' in tag(o.name)),None)
    if source is not None:
        uv=c.uv(source.location)
        shift=c.back(209.-uv.x,259.-uv.y,uv.z) if uv else V(0.,0.,0.)
        shift=limit(shift,.394)
        out['lamp_shift']=[round(v,4) for v in shift]
    else:shift=V(0.,0.,0.)
    spill=None
    for o in list(s.objects):
        name=tag(o.name)
        if any(k in name for k in ('b • recovery','west • cyan projector','west • vault lift')):
            o.location+=shift
        if 'b • recovery aureole' in name:o.scale*=.931
        if 'b • recovery spill' in name:
            o.scale.x*=1.46;o.scale.z*=1.17;spill=o
        if 'b • recovery cone' in name:
            o.scale.x*=1.116;o.scale.y*=1.043
        if o.type!='LIGHT' or o.data.library:continue
        trim={
          'west • cyan projector':(1.1,1.),
          'west • vault lift':(1.81,1.),
          'welder / theatre left':(1.137,.889),
          'hard light / east bank':(.4,.6),
          'cold rim / radiator':(.35,.6),
          'spill / exposed tungsten':(1.12,1.067),
          'west • bracelet snatch':(1.096,1.),
          'reverse • sun strip':(.6,1.),
          'contact • amber pulse':(1.,.708),
          'west • sweat grazing strip':(1.16,.3),
          'east • shoulder rim':(.931,1.16),
          'kicker / wet muscle':(1.,.33),
          'louver • shoulder crest':(1.,.36),
          'scratch • varnish':(1.,.27),
          'far window reveal':(1.,.55),
          '09 • visor return':(1.,1.014),
          '09 • glove return':(1.,.976),
          '09 • comb the nape':(1.,.15)}
        fac=next((v for key,v in trim.items() if key in name),None)
        if fac:cue_lamp(o,[(471,1.),(472,fac[0]),(480,fac[0]),(481,fac[1]),(519,fac[1])])
    for m in list(bpy.data.materials):
        if not m.use_nodes or m.library:continue
        k=tag(m.name);bs=bsdf(m)
        if 'b • recovery' in k:
            nt=m.node_tree;n=nt.nodes.get('Emission Strength · local')
            den=nt.nodes.get('Density · local')
            pv=nt.nodes.get('Dust in suspension')
            if k.endswith('cone'):
                if n:n.inputs[1].default_value*=.6
                if den:den.inputs[1].default_value*=.461
                if pv:pv.inputs['Emission Color'].default_value=(.131,.71,1.,1.)
            elif k.endswith('aureole'):
                if n:n.inputs[1].default_value*=1.176
                if pv:pv.inputs['Emission Color'].default_value=(.962,1.,.819,1.)
            elif k.endswith('spill'):
                if n:n.inputs[1].default_value*=.763
                if pv:pv.inputs['Emission Color'].default_value=(.117,.727,.814,1.)
        elif k in ('veiled sky','clear sky'):
            for n in list(m.node_tree.nodes):
                if n.type=='EMISSION':
                    spectrum(m,n,'Strength',[(472,.788),(480,.736),(481,.928),
                        (487,.931),(494,.993),(511,.972),(515,.81),(519,.737)],'Winter sky')
                    n.inputs['Color'].default_value=(.873,.957,.974,1.)
        elif k=='veiled slats' and bs:
            spectrum(m,bs,'Emission Strength',[(472,.773),(480,.697),(481,.821),
                     (487,.861),(495,.977),(510,.83),(515,.729),(519,.718)],'Linen')
        elif k=='pressed tin' and bs:
            tint(m,bs,'Base Color',(1.54,1.45,1.48),'vault patina')
            plain(bs,'Roughness',.391);plain(bs,'Metallic',.163)
        elif k=='shadow wall' and bs:
            tint(m,bs,'Base Color',(.816,.992,.982),'veiled iron')
    if spill:
        # Extend only the spill on the wall side; the gimbal stays fixed as
        # the lens moves so that the mask and the hauling silk cross the halo.
        veil=spill.copy();veil.data=spill.data.copy();veil.name='Needle / air by the welder'
        col.objects.link(veil)
        veil.location+=c.q@V(-.994,-.596,-.184)
        veil.scale.x*=.49;veil.scale.y*=.92;veil.scale.z*=1.277
        if len(veil.data.materials):
            mr=veil.data.materials[0].copy();mr.name='Needle / discharge fog'
            veil.data.materials[0]=mr
            n=mr.node_tree.nodes.get('Emission Strength · local')
            if n:n.inputs[1].default_value*=1.81
            pv=mr.node_tree.nodes.get('Dust in suspension')
            if pv:pv.inputs['Emission Color'].default_value=(.661,.968,.796,1.)
        lift=spill.copy();lift.data=spill.data.copy();lift.name='Needle / scattering over the return'
        col.objects.link(lift)
        lift.location=anchor(c,207.,155.,2.411)
        lift.scale=V(.91,.56,.393)
        mr=lift.data.materials[0].copy();mr.name='Needle / steel blue fill'
        lift.data.materials[0]=mr
        n=mr.node_tree.nodes.get('Emission Strength · local')
        if n:n.inputs[1].default_value*=.232
        pv=mr.node_tree.nodes.get('Dust in suspension')
        if pv:pv.inputs['Emission Color'].default_value=(.127,.671,.908,1.)

def fenestration(col):
    # Actual aluminium transoms, sash locks, wire cords and a garage air
    # return at full scale, forward of the existing vertical blinds.
    frames=material('Enamel / ash',(.017,.042,.049),.318,.481,grain=99.)
    dull=material('Bead / zinc',(.067,.077,.068),.293,.38,grain=212.)
    paint=material('Aged louvres',(.068,.117,.109),.361,.31,grain=121.)
    b=Mason(col,'East sash / transom and catches',[frames,dull,paint],74319)
    for angle,anchor in [(0,V(0.,15.1,0.)),(90,V(-3.4,10.4,0.)),(-90,V(3.4,10.4,0.))]:
        q=R(angle);a=(0.,0.,radians(angle))
        def box(v,d,k):b.box(anchor+q@Vector(v),d,k,a)
        for j in range(-2,3):
            u=2.068*j-.144
            for dx in (-.842,.827):
                box((u+dx,-.201,2.355),(.029,.063,3.15),0)
                box((u+dx,-.237,2.355),(.011,.009,3.14),1)
            for dx in (-.653,-.237,.245,.611):
                edge=dx in (-.653,.611)
                box((u+dx,-.187,2.4),(.0141 if edge else .0067,.013,3.116),0)
                box((u+dx+.0039,-.196,2.4),(.0029,.0031,3.111),1)
                if edge:box((u+dx,-.193,2.167),(.036,.033,.057),0)
            for z in (1.743,2.84,3.636):
                box((u,-.179,z),(1.661,.019,.0096),0)
                box((u,-.182,z+.007),(1.667,.011,.0033),1)
            for dx in (-.762,.719):
                b.shaft(anchor+q@V(u+dx,-.213,3.886),anchor+q@V(u+dx-.021,-.218,1.642),
                        .00181,.00137,1,5)
            for k in range(8):
                box((u-.984,-.254,3.074+.0561*k),(.281,.038,.0149),2)
    appearance(b.finish(.0012),472,519)

def slats(col,c,p):
    """A real slotted flag and a single point-source west lamp. Distances
    determine the bar width, penumbra and parallax as the actors move."""
    U,up,out=c.q@X,c.q@Y,c.q@Z
    source_dir=unit(.813*up+.549*out-.241*U)
    axis=planar(U-.284*up,source_dir)
    stack=unit(source_dir.cross(axis))
    q=Matrix((axis,stack,source_dir)).transposed().to_quaternion()
    source=p+source_dir*1.72
    target=p-U*.042
    # Set the vane pack a little over half way to the source, above every
    # moving performer. The slots are real gaps; no shader projects a mask.
    l=lamp(col,9,'Sun / narrow louvre',source,target,520.,(1.,.908,.724),.00079,51.,'SPOT')
    cue_lamp(l,[(481,.521),(485,.934),(490,.763),(496,.491),(499,.719),
                (503,1.23),(508,1.38),(512,1.),(515,.539),(519,.361)])
    enamel=material('Venetian / black enamel',(.009,.018,.021),.522,.239)
    b=Mason(col,'West bank / slotted vanes',[enamel],78133)
    slots=[(-.264,.0034),(-.193,.0167),(-.164,.0023),(-.138,.0017),
           (-.102,.0042),(-.089,.0012),(-.061,.0013),(-.039,.0032),
           (-.021,.0016),(.008,.0021),(.053,.0031),(.129,.0026),
           (.144,.0017),(.177,.0031),(.203,.0019),(.263,.0012),(.323,.0061)]
    centre=p+source_dir*.926
    lo=-.447
    for m,w in slots+[(.449,.0)]:
        end=m-w*.694
        b.box(centre+stack*((lo+end)*.5),(1.014,end-lo,.008),0,q.to_euler())
        lo=m+w*.694
    appearance(b.finish(),481,519)

def accents(col,c,p,receivers):
    u,v,w=c.q@X,c.q@Y,c.q@Z
    giant,spider,hair=receivers
    if c.f==477:
        actor=p
        lamp(col,8,'Vault / amber shoulder lip',p+u*.814+v*.281-w*.246,
             p,3.61,(1.,.526,.356),(.113,.377),65.,who=spider)
        lamp(col,8,'Return / acetylene',p-u*.921+v*.091-w*.421,
             p,2.681,(.309,.779,1.),(.092,.417),71.,who=spider)
        lamp(col,8,'Vault / far shoulder',actor-u*.824-v*.416+w*.316,
             actor-v*.531+w*.416,2.31,(1.,.561,.179),(.082,.217),41.,who=giant)
        lamp(col,8,'Vault / comb',actor+u*.127+v*.019-w*.209,
             actor+u*.487-v*.299+w*.439,1.4,(.311,.913,1.),(.063,.227),49.,who=hair)
        lamp(col,8,'Upper air / reflected noon',p-u*.49+v*.13+w*.623,p+v*1.3-w*1.9,
             14.9,(.589,.752,1.),(.749,1.23),127.)
        lamp(col,8,'Hard tungsten / sternum and sleeve',p+u*.673+v*.254+w*.016,
             p+u*.026,1.56,(1.,.724,.589),(.139,.383),91.,who=spider)
        lamp(col,8,'Vault / blue wall return',p-u*1.71+v*.829-w*.667,
             p-u*.441+v*.283-w*1.129,15.,(.38,.739,1.),(.43,.91),124.)
    elif c.f==497:
        slats(col,c,p)
        o=lamp(col,9,'High sun / sweat ribbon',p-u*.167+v*.572-w*.803,
               p,6.2,(.879,1.,.814),(.071,.746),57.,who=giant)
        cue_lamp(o,[(481,.794),(487,.912),(493,.847),(498,.714),(505,.604),(513,.466),(519,.617)])
        o=lamp(col,9,'Occiput / broken silver',p-u*.382+v*.444-w*.474,
               p+u*.141+v*.063-w*.399,2.1,(.647,.813,1.),(.083,.257),48.,who=hair)
        cue_lamp(o,[(481,.521),(489,.754),(496,.932),(504,.801),(511,.583),(519,.414)])
        o=lamp(col,9,'Knife edge / textile',p-u*.239+v*.327-w*.348,
               p-u*.121+v*.027+w*.084,1.127,(.791,.876,1.),(.043,.311),62.,who=spider)
        cue_lamp(o,[(481,.893),(485,1.37),(491,1.),(496,.718),(505,.43),
                   (510,.483),(513,.364),(517,1.03),(519,1.124)])
        rim=lamp(col,9,'Window / split shoulder',p-u*.437+v*.815-w*.216,
                 p-u*.159-w*.29,5.2,(.836,1.,.819),(.139,.713),93.)
        cue_lamp(rim,[(481,1.076),(485,1.413),(490,1.213),(495,.774),(498,.617),
                  (504,.55),(509,.5),(513,.6),(516,.72),(519,.782)])
        fill=lamp(col,9,'Soft lamp / over the arm',p-u*.68+v*.339+w*.017,p+u*.055-w*.13,
                  3.769,(.779,.918,1.),(.186,.371),114.)
        cue_lamp(fill,[(481,.991),(485,1.2),(491,1.021),(495,.681),(499,.639),
                  (503,.432),(509,.417),(513,.728),(516,.89),(519,.937)])
        # A narrow bank high to the west, linear glints that walk across
        # the shoulder stress lines as it rolls into the final two presses.
        for i in range(3):
            origin=p-u*(.427-.135*i)+v*(.443+.078*i)-w*(.347+.082*i)
            ob=lamp(col,9,'Raking window / %02d'%i,origin,p-u*.118+w*.142,
                    (1.1,2.5,1.5)[i],(.859,1.,.819),(.417,.014),72.,who=giant)
            ob.rotation_euler=(ob.rotation_euler.to_quaternion()@turn(Z,-28.)).to_euler()
            cue_lamp(ob,[(481,.769),(485,1.136),(489,1.127),(494,.5),(497,.643),
                         (501,.966),(504,.8),(509,.7),(513,.746),(518,.481)])
        wet=lamp(col,9,'Shoulder / drip edge',p-u*.357+v*.141+w*.394,
             p-u*.129+w*.064,1.51,(.836,1.,.781),(.613,.031),79.,who=giant)
        cue_lamp(wet,[(481,.777),(485,1.267),(491,.926),(495,.669),
                  (498,.783),(504,1.31),(509,1.61),(513,.686),(518,.226)])
        o=lamp(col,9,'Cut edge / vermilion',p+u*.286+v*.178+w*.441,
               p-u*.12+v*.044+w*.146,.372,(1.,.41,.288),(.061,.426),58.,who=spider)
        cue_lamp(o,[(481,.932),(485,1.089),(492,.879),(496,.387),(506,.245),(513,.291),(519,.5)])

def supports(a):
    return [(sd,a.at('Foot'+suf(sd)),a.at('Shin'+suf(sd)),a.rot('Foot'+suf(sd))) for sd in (-1,1)]

def root(a,pads):
    for sd,p,knee,q in pads:
        a.ik(sd,True,p,knee,keep_tip=True)
        a.rotate('Foot'+suf(sd),q)

def fit(a,side,hand,margin):
    u,v,w=[a.at(b+suf(side)) for b in ('UpperArm','Forearm','Hand')]
    return hand-u,(u-v).length+(v-w).length-margin

def plant(a,Rp,Lp):
    # Feasible translations of each shoulder form balls. Solve both;
    # hard constraint on the right if the pelvis hits its travel limit.
    left,l=fit(a,1,Lp,.0031)
    right,r=fit(a,-1,Rp,.0027)
    correction=V(0.,0.,0.)
    for j in range(23):
        correction=left+limit(correction-left,l)
        correction=right+limit(correction-right,r)
    if correction.length>1.e-7:a.move(correction)
    return correction.length

def twist(a,name,axis,bearing,target,cap):
    src=planar(bearing,axis)
    dst=planar(target,axis)
    angle=atan2(axis.dot(src.cross(dst)),src.dot(dst))
    angle=max(-radians(cap),min(radians(cap),angle))
    a.rotate(name,Quaternion(axis,angle)@a.rot(name))

def anchor(c,x,y,d):
    return c.p+roll.point(c,x,y,d)

def giant(c,h):
    f=c.f
    U,up,out=c.q@X,c.q@Y,c.q@Z
    pads=supports(h)
    if f<481:
        # As he stands the right shoulder rolls toward us first. Keep the
        # torso broadside, back of head rather than cheek to the reverse.
        x,y,d,swing=spline(f,[(472,492.,176.,1.56,10.2),(474,484.,176.,1.54,11.9),
                     (476,476.,170.,1.51,13.7),(478,470.,164.,1.48,15.6),
                     (479,467.,162.,1.46,15.8),(480,463.,160.,1.45,13.6)])
        old=h.skull()
        h.rotate('Spine',turn(out,-1.1)@h.rot('Spine'))
        h.rotate('Chest',turn(out,swing)@turn(up,2.91)@h.rot('Chest'))
        toward=unit(U*.412-out*.85-up*.68)
        head=gaze(toward,U*.71+up*.96-out*.17)
        h.rotate('Neck',head,.39)
        h.rotate('Head',head,.664)
        goal=anchor(c,x,y,d)
        h.move(limit(goal-h.skull(),.422))
        root(h,pads)
    else:
        tap=spline(f,TOUCH)[0]
        early=1.-ease(f,488,493)
        pull=ease(f,512,517)
        # A tiny heave, then a pinch and an involuntary head recoil. Do
        # not drag the armature through the switch to simulate pressure.
        yaw,nod,bank=spline(f,[(481,-2.,-3.,4.),(484,1.,-4.,6.),
                 (488,-3.,-5.,4.),(492,-7.,-1.,1.),
                 (495,-9.,1.,-3.),(497,-12.,3.,-4.),
                 (500,-11.4,.3,-3.5),(503,-8.,4.1,-2.5),
                 (506,-12.,3.9,-3.4),(509,-13.,5.,-3.3),
                 (512,-14.,1.3,-1.),(514,-7.,-2.,1.1),
                 (516,.5,-3.,3.9),(519,8.,-8.,7.1)])
        chest=h.rot('Chest')
        pivot=h.at('Neck')
        h.rotate('Chest',turn(out,.341*bank)@turn(U,.193*nod)@chest)
        h.move(pivot-h.at('Neck'))
        h.rotate('Neck',turn(out,bank)@turn(U,nod+2.8*tap)@h.rot('Neck'))
        h.rotate('Head',turn(up,yaw)@turn(U,nod*.74-2.8*tap)@h.rot('Head'))
        if early or pull:
            aim=unit(U*(.86-.164*pull)-out*(.469+.337*pull)-up*(.128+.17*pull))
            h.rotate('Head',gaze(aim,up+U*.09),.319*early+.217*pull)
        root(h,pads)
    h.write()

class Patch:
    """Ray queries against the animated skin in metres. The chart defines
    search centres only. Position comes from the evaluated triangles."""
    def __init__(self,scene,body,h,f):
        scene.frame_set(f)
        graph=bpy.context.evaluated_depsgraph_get()
        self.host=body.evaluated_get(graph)
        self.m=self.host.matrix_world.copy()
        self.inv=self.m.inverted_safe();self.vec=self.inv.to_3x3()
        self.nrm=self.vec.transposed();self.chest=h.rot('Chest')
        self.scale=h.world.to_scale().x
        self.base=h.at('Neck');self.rest=h.r.rest['Neck'].translation
    def chart(self,x,y,z):
        return self.base+self.chest@((V(x,y,z)-self.rest)*self.scale)
    def hit(self,p,axis,hi=.294,lo=.209):
        src=self.inv@(p+axis*hi)
        v=self.vec@(-axis)
        ok,x,n,_=self.host.ray_cast(src,unit(v),distance=(hi+lo)*v.length)
        if not ok:return
        n=unit(self.nrm@n)
        return self.m@x,n if n.dot(axis)>.0 else -n
    def plane(self,p,axis,span=.018):
        axis=unit(axis)
        for dz in (0.,-.019,-.039,-.061,-.091):
            hit=self.hit(p+(self.chest@Z)*dz,axis,.392,.337)
            if hit:break
        if not hit:return p,axis,False
        p,n=hit
        u=planar(self.chest@X,axis);v=axis.cross(u)
        def pair(a):
            aa=self.hit(p+span*a,axis,.052,.087)
            bb=self.hit(p-span*a,axis,.052,.087)
            return unit(aa[0]-bb[0]) if aa and bb else a
        broad=unit(pair(u).cross(pair(v)),n)
        if broad.dot(axis)<0.:broad=-broad
        return p,unit(.64*broad+.23*n+.13*axis),True

def shoulder(f,patch,c):
    # The left hand walks along the crest through the second beat. As
    # the body pitches around it the fingertips pass over the silhouette.
    x,z=spline(f,[(481,.354,2.334),(484,.346,2.356),(487,.337,2.352),
           (490,.342,2.354),(493,.367,2.337),(496,.384,2.321),
           (499,.431,2.311),(503,.45,2.296),(509,.447,2.295),
           (512,.461,2.296),(514,.368,2.317),(517,.263,2.336),(519,.211,2.31)])
    p=patch.chart(x,.136,z)
    ax=unit(.56*(patch.chest@V(.081,.862,.527))+.52*unit(c.p-p))
    return patch.plane(p,ax,.024)

def brace(s,patch,f,tap,c):
    p,n,ok=shoulder(f,patch,c)
    line=patch.chest@V(-.418-.237*ease(f,490,500),-.219,.969)
    direction=planar(line,n)
    s.wrist(1,unit(direction+.213*n),n)
    s.fingers(1,(.246+.018*tap,.292+.041*tap,.326+.048*tap,.336+.041*tap,.396),
              8.7-.638*tap)
    hand=s.at('Hand.L')
    target=p+n*.006-(s.end('Middle.03.L')-hand)
    # Settle against the first of 15 pad / bone-end clearances. The
    # three-quarter press compresses these distal pads by about 0.8 mm.
    lift=-.009
    if ok:
        for name in ('Index','Middle','Ring','Little','Thumb'):
            for point,r in ((s.end(name+'.03.L'),.0064),(s.at(name+'.03.L'),.0081),
                            (s.at(name+'.01.L'),.0124)):
                q=target+point-hand
                hit=patch.hit(q,n,.133,.139)
                if hit:lift=max(lift,(hit[0]-q).dot(n)+r)
        lift=min(lift,.043)
    else:lift=0.
    return target+n*(lift-.00088*tap),s.rot('Hand.L'),ok,p,n

def surface_bind(patch,p,n,state):
    # Carry the contact by a cluster of evaluated skin vertices. A local
    # normal query re-seats the centroid after subdivision and compression.
    data=patch.host.data
    if not hasattr(data,'vertices') or not len(data.vertices):return p,n
    if 'skin_cluster' not in state:
        world=patch.inv@p
        verts=np.empty((len(data.vertices),3),'f')
        data.vertices.foreach_get('co',verts.ravel())
        d2=np.sum((verts-np.array(tuple(world),'f'))**2,axis=1)
        indices=np.argpartition(d2,15)[:15]
        weight=1./(.000012+d2[indices])
        state['skin_cluster']=[(int(i),float(k)) for i,k in zip(indices,weight/weight.sum())]
        state['skin_length']=len(data.vertices)
    if len(data.vertices)!=state['skin_length']:return p,n
    centroid=V(0.,0.,0.);normal=V(0.,0.,0.)
    for i,w in state['skin_cluster']:
        vertex=data.vertices[i]
        centroid+=vertex.co*w;normal+=vertex.normal*w
    centroid=patch.m@centroid
    normal=unit(patch.nrm@normal,n)
    if normal.dot(n)<0.:normal=-normal
    normal=unit(.28*n+.72*normal,n)
    hit=patch.hit(centroid,normal,.022,.031)
    if not hit:return centroid,normal
    return hit[0],normal

def socket(f,c,patch,state):
    # The T points up the cervical line. Carry its tangent in chest bind
    # space once down; no rotation to follow the camera after the landing.
    p=patch.chart(-.129,.176,2.276)
    direction=unit(patch.chest@V(-.091,.942,.302))
    p,n,ok=patch.plane(p,direction,.0215)
    if f>=496 and ok:p,n=surface_bind(patch,p,n,state)
    if 'longitudinal' not in state:
        state['longitudinal']=patch.chest.inverted()@planar(c.q@V(.871,.034,-.133),n)
    axis=patch.chest@state['longitudinal']
    q=case_q(axis,n)
    # Four corners straddle the rolling lip. Seat the centre and one heel
    # rather than hovering over a single per-polygon normal.
    depth=[]
    for u,v in ((-.015,-.019),(.015,-.019),(-.015,.019),(.015,.019),(0.,0.)):
        t=p+q@V(u,v,0.)
        hit=patch.hit(t,n,.034,.047)
        if hit:depth.append((hit[0]-t).dot(n))
    lift=min(.00274,max(-.00034,sorted(depth)[len(depth)//2] if depth else 0.))
    return p+n*(lift+.00014),q,ok,depth

def thumb(s,target,drive=1.,digit='Thumb',caps=(57.,37.,27.)):
    # Resolve the three thumb bends by a short cyclic solve. Apply finite
    # joint limits around the authored arc, rather than translating bones.
    names=[digit+'.0'+str(i)+'.R' for i in (1,2,3)]
    baseline=[s.local(k).copy() for k in names]
    for _ in range(6):
        for i in (2,1,0):
            key=names[i]
            p=s.at(key);tip=s.end(names[2])
            a=align(tip-p,target-p)
            if a.angle<1.e-6:continue
            s.rotate(key,a@s.rot(key),.812*drive)
            q=s.local(key)
            deviation=baseline[i].rotation_difference(q).angle
            if deviation>pi:deviation=2.*pi-deviation
            cap=radians(caps[i])*drive
            if deviation>cap:s.setq(key,baseline[i].slerp(q,cap/deviation))
    return (s.end(names[2])-target).length

def return_shot(c,s,h,ctrl,bank,lines,out):
    f=c.f;U,up,w=c.q@X,c.q@Y,c.q@Z
    feet=supports(s)
    x,y,d,ex,ey,ez,aim=spline(f,[
        (472,232.,117.,1.744, 279.,94.,1.989,.162),
        (474,227.,100.,1.702, 269.,93.,1.936,.453),
        (476,236.,86.,1.671, 267.,91.,1.917,.731),
        (478,247.,81.,1.697, 282.,89.,1.873,.917),
        (479,254.,76.,1.729, 286.,89.,1.873,.958),
        (480,262.,74.,1.712, 291.,87.,1.911,1.)])
    left=s.at('Hand.L');left_rot=s.rot('Hand.L')
    shoulder=s.at('UpperArm.L')
    face=gaze(unit(w*(.96-.49*aim)-U*(.15+.63*aim)-up*(.24+.29*aim)),up+U*.13)
    s.rotate('Neck',face,.367)
    s.rotate('Head',face,.914)
    mx,my,md=spline(f,[(472,305.,51.,1.969),(474,311.,53.,1.957),(476,317.,51.,1.933),
                       (478,326.,56.,1.917),(479,333.,55.,1.909),(480,341.,54.,1.921)])
    s.move(limit(anchor(c,mx,my,md)-s.skull(),.107))
    # Keep the wrist arc on the forward branch of a sphere around
    # the clavicle. The leftward reach nearly straightens the arm.
    arm=s.at('UpperArm.R')
    ray=roll.point(c,x,y,1.);toward=arm-c.p
    span=fit(s,-1,arm,.0024+.0046*(1.-aim))[1]
    A=ray.length_squared;B=ray.dot(toward)
    C=toward.length_squared-span*span
    d=(B-max(0.,B*B-A*C)**.5)/A
    dst=c.p+ray*d
    s.ik(-1,False,dst,arm+c.q@V(-.313,.071,.131),rebuild=True)
    s.ik(1,False,left,s.at('Forearm.L')+U*.033-up*.031,keep_tip=True)
    s.rotate('Hand.L',left_rot)
    root(s,feet)
    t=ease(f,478,480)
    swing=rail(f,[(472,-.117),(474,.029),(476,-.091),(478,-.063),(480,-.121)])[0]
    s.wrist(-1,unit(-U+up*swing+w*(.311-.127*aim)),unit(-w-up*(.141+.27*aim)))
    s.fingers(-1,(.023+.304*t,.818-.393*t,.856-.353*t,.061+.411*t,.133+.217*t),
              13.4-8.81*t)
    p,q,sc=free(ctrl,f,bank)
    if f<=478:
        x,y=spline(f,[(472,-608.,542.),(474,-277.,352.),(475,-116.,241.),
                      (476,24.,178.),(477,110.,126.),(478,181.,89.)])
        v=c.uv(p)
        d=max(.517,v.z) if v else .614
        d=d*(1.-ease(f,474,478))+1.346*ease(f,474,478)
        p=anchor(c,x,y,d)
        q=q.slerp(case_q(-U-up*.319,-U*.15+w+up*.233),.77*ease(f,474,478))
        for i,o in lines.items():
            if i not in (11,12,13):continue
            a=p+q@V((i-12)*.0036,.0075,.0076)
            b=s.at('Hand.R')+s.rot('Hand.R')@V(.018+(i-12)*.0024,-.002,-.018)
            filament(o,f,bank,a,b,.848)
    else:
        index=s.end('Index.03.R');pad=s.end('Middle.03.R');tip=s.end('Thumb.03.R')
        p=.387*index+.261*pad+.352*tip
        q=case_q(-U+up*.49,w*.918+U*.171)
        thumb(s,p-q@V(.017,.006,.0),.823)
    lock(ctrl,f,bank,p,q)
    focus(c,1.907-.151*aim,2.87)
    return p,q

# Measurements on the 480 x 200.5 action gate. The camera is the only
# solved optical component. Whole lens and subject transforms are baked;
# there is no rectangular geometry attached to it in the scene.
DRAW=[
#  film    amber        focus   pitch  yaw    roll    focal ratio
 (481,379.,86.,.664,     2.1,-8.1,  .7,1.043),
 (482,302.,73.,.574,     2.7,-12., 1.1,1.048),
 (483,259.,71.,.529,     2.7,-13., 1.6,1.047),
 (485,263.,85.,.489,     2.3,-12., 1.1,1.046),
 (487,244.,70.,.468,     2.8,-9.1,-.9,1.043),
 (489,206.,71.,.486,     3.4,-6.7,-2.8,1.032),
 (490,178.,74.,.511,     4.2,-4.3,-3.5,1.034),
 (491,155.,58.,.536,     4.9,-2.5,-4.2,1.043),
 (492,149.,55.,.541,     4.8,  .4,-4.1,1.051),
 (493,171.,66.,.531,     4.4, 2.1,-3.4,1.056),
 (494,201.,91.,.517,     3.7, 4.3,-2.1,1.062),
 (495,244.,122.,.524,    2.2, 5.9,-1.3,1.064),
 (496,271.,118.,.541,    2.6, 7.1, -.9,1.071),
 (497,307.,127.,.554,    3.1, 8.7,  .3,1.08),
 (498,302.,109.,.562,    3.7, 9.3, 1.4,1.086),
 (499,284.,109.,.581,    4.3, 9.9, 2.7,1.091),
 (501,244.,103.,.58,     4.9,11.7, 3.3,1.097),
 (503,228.,97.,.594,     5.1,12.9, 2.7,1.093),
 (505,209.,79.,.607,     4.6,14.3, 2.1,1.081),
 (507,203.,83.,.622,     3.3,13.9, 1.1,1.073),
 (509,219.,84.,.632,     2.9,14.1,  .8,1.07),
 (511,240.,76.,.638,     2.4,13.1, 1.1,1.064),
 (512,299.,84.,.649,     3.7,10.7, 1.6,1.058),
 (513,352.,82.,.702,     4.1, 8.9, 2.6,1.041),
 (514,407.,131.,.777,    2.1, 7.2, 3.7,1.04),
 (515,431.,156.,.803,    1.3, 5.9, 4.8,1.036),
 (516,459.,164.,.896,    1.6, 4.6, 3.7,1.041),
 (519,501.,198.,.985,    3.7, 7.2, 1.1,1.071)]

def framing(c,h,die):
    f=c.f
    x,y,d,tilt,yaw,bank,ratio=spline(f,DRAW)
    tilt,yaw,skew,factor=spline(f,[
           (481,2.1,-3.7,.6,.986),(484,1.7,-14.7,.8,.999),
           (485,1.8,-15.2,1.,1.),(488,4.3,-10.3,1.,.996),
           (490,5.2,-4.9,.63,.991),(493,5.9,1.5,-.1,.981),
           (495,4.1,3.4,-.16,.964),(496,3.7,4.2,.67,.962),
           (498,3.8,5.4,1.7,.973),(501,4.2,5.8,1.1,.954),
           (504,4.8,4.96,-.7,.934),(506,5.8,4.5,-1.3,.932),
           (509,5.6,4.3,-1.8,.936),(511,5.8,5.6,-1.7,.943),
           (512,5.2,6.8,-.7,.961),(513,3.8,7.8,.6,.981),
           (514,3.4,9.1,1.1,.977),(516,2.1,12.8,1.9,.983),
           (519,4.31,13.4,3.4,.987)])
    q=c.q@turn(Y,yaw)@turn(X,tilt)@turn(Z,bank+skew)
    c.write(q=q,l=c.l*ratio*factor)
    eye=die-roll.point(c,x,y,d)
    leave=ease(f,513,515.65)
    if leave:
        hx,hy,hd=spline(f,[(513,426.,75.,1.226),(514,437.,101.,1.261),
                      (515,459.,103.,1.31),(516,478.,117.,1.363),
                      (518,515.,134.,1.407),(519,527.,154.,1.44)])
        eye=eye.lerp(h.skull()-roll.point(c,hx,hy,hd),leave)
    c.write(p=eye)
    depth=d+.024*(1.-ease(f,487,493))-.017*beat(f,493,496,510,513)
    fstop=spline(f,[(481,3.742),(484,3.983),(488,3.432),(494,4.086),
                    (496,3.94),(501,3.771),(509,4.26),(513,3.78),(516,3.09),(519,3.381)])[0]
    focus(c,depth*(1.-leave)+(.871+.079*ease(f,515,519))*leave,fstop*(2.171-.448*leave))

MASK=[
# frame, nose arc,                look(unitless),    cervical incline
 (481,78.,75.,.827,     .963,-.381,.41, .47),
 (482,61.,74.,.699,     .592,-.211,.899, .32),
 (483,35.,71.,.674,     .59,-.236,.811, .37),
 (485,29.,63.,.651,     .569,-.237,.812, .347),
 (487,41.,59.,.684,     .796,-.283,.629, .417),
 (489,44.,63.,.689,      .894,-.25,.446, .493),
 (490,38.,59.,.693,     .814,-.25,.57, .389),
 (491,11.,47.,.766,     .896,-.231,.421, .445),
 (492,-57.,43.,.769,    .938,-.227,.257, .447),
 (493,-99.,47.,.78,     .987,-.218,.193, .49),
 (496,-127.,63.,.801,   .978,-.207,.156, .564),
 (499,-115.,49.,.846,.31,.03,.067, .561),
 (503,-134.,43.,.891,.31,.03,.151, .537),
 (509,-139.,47.,.903,.31,.03,.198, .449),
 (511,-107.,43.,.912,   .994,-.203,.052, .437),
 (512,-63.,45.,.916,    .939,-.213,-.171, .34),
 (513,-18.,58.,.896,     .819,-.211,-.639,.249),
 (514,54.,88.,.899,     .507,-.294,-.953, .111),
 (515,115.,111.,.864,   .541,-.473,-.867, .068),
 (516,142.,131.,.933,    .395,-.351,-.934, .111),
 (517,163.,142.,.901,   .391,-.479,-.906,.123),
 (518,182.,156.,.912,   .459,-.715,-.887,.243),
 (519,188.,171.,.941,   .618,-.922,-.812,.445)]

def rider(c,s):
    f=c.f
    u,v,w=c.q@X,c.q@Y,c.q@Z
    x,y,d,dx,dy,dz,tip=spline(f,MASK)
    gazeQ=gaze(u*dx+v*dy+w*dz,v+u*tip)
    entry=1.-ease(f,488,493)
    send=ease(f,511,516)
    # On entry the near deltoid drops beneath the jaw. Carry the roll
    # through the collar into the pelvis, exposing the visor, not the crest.
    direction=u*(.917-.241*send)+w*(.394*entry-.196-.763*send)-v*(.127+.219*send)
    tilt=.631-.12*entry-.163*send
    crown=v+u*tilt-w*(.146+.473*send)
    chest=gaze(direction,crown)
    s.rotate('Spine',chest,.327+.166*entry)
    s.rotate('Chest',chest,.864+.124*entry)
    s.rotate('Neck',chest.slerp(gazeQ,.523),.918)
    s.rotate('Head',gazeQ)
    s.move(anchor(c,x,y,d)-s.skull())

# Wrist to index pad. Rise, depth, dorsal bias out of the page, the index
# bend and the extra closure of the subsequent three digits.
HAND=[
 (481,.293,-.114,.864,.193,.121),
 (482,.469,-.162,.871,.275,.162),
 (483,.598,-.106,.814,.398,.214),
 (485,.617,-.121,.869,.383,.253),
 (487,.822,-.138,.877,.394,.222),
 (489,1.081,-.164,.89,.419,.206),
 (490,1.192,-.156,.87,.426,.191),
 (491,1.267,-.141,.81,.446,.207),
 (493,.958,-.178,.639,.459,.237),
 (494,.747,-.219,.499,.476,.187),
 (495,.2,-.157,.329,.467,.116),
 (496,-.1,-.169,.201,.463,.061),
 (497,-.18,-.163,.208,.431,.041),
 (498,-.24,-.163,.192,.31,.03),
 (499,-.27,-.203,.236,.414,.049),
 (501,-.29,-.214,.283,.31,.03),
 (503,-.3,-.208,.329,.436,.054),
 (505,-.3,-.144,.258,.31,.03),
 (507,-.3,-.105,.224,.31,.03),
 (509,-.28,-.117,.179,.422,.039),
 (511,-.2,-.166,.196,.439,.057),
 (512,.02,-.098,.246,.413,.087),
 (513,.427,-.149,.397,.357,.094),
 (514,.528,-.184,.571,.22,.151),
 (516,.727,-.384,.753,.177,.127),
 (519,.283,-.427,.636,.199,.201)]

def pinch(c,s,p,q,tap):
    f=c.f
    slope,rake,bias,flex,others=spline(f,HAND)
    slope+=.052*tap;flex-=.047*beat(f,492,497,511,516)
    contact=ease(f,491,496);release=ease(f,513,516)
    U,up,out=c.q@X,c.q@Y,c.q@Z
    shaft=unit(U+up*slope+out*rake)
    dorsal=planar(up*(1.-.93*bias)+out*bias,shaft)
    s.wrist(-1,shaft,dorsal)
    draw=ease(f,481,483)
    s.fingers(-1,(flex-.018*tap,flex+others*.76-.046*contact,
                 flex+others*.967-.083*contact,flex+others*1.081-.112*contact,
                 .333+.143*contact-.096*release),6.3-5.749*draw-3.347*contact+7.7*release)
    # Keep the small fingers in the shadow of the raised index, not
    # silhouetted as a separate line of claws. Roll as one articulated arm.
    hand=s.at('Hand.R')
    d=s.end('Index.03.R')-hand
    rotation=align(d,shaft)
    s.rotate('Hand.R',rotation@s.rot('Hand.R'))
    v=s.at('Index.01.R')-s.at('Little.01.R')
    side=unit(dorsal.cross(shaft))
    if v.dot(side)<0.:side=-side
    twist(s,'Hand.R',shaft,v,side,31.)
    h=beat(f,489,495,512,516)
    across=planar(-out-up*.423,shaft)
    v=s.at('Index.01.R')-s.at('Little.01.R')
    if v.dot(across)<0.:across=-across
    twist(s,'Hand.R',shaft,v,across,83.*h)
    # Plate in the pinch first; on contact the index drops by its 2 mm
    # throw. A small silver lip stays exposed beyond the pressing pad.
    stop=p+q@V(-.0068,.00216,.01883-.00216*tap)
    edge=p+q@V(.0124,-.0026,.005)
    seat=edge.lerp(stop,contact)
    right=seat-(s.end('Index.03.R')-hand)
    thumbpt=(p+q@V(-.0199,-.0041,.0053)).lerp(p+q@V(-.0173,-.0259,.0133),contact)
    thumb(s,thumbpt-right+hand,1.-.96*release,caps=(67.,44.,36.))
    # Neighbouring pads arrive together on the outer wall of the case.
    # Their backs form one arch, rather than three separated hooks.
    for i,digit in enumerate(('Middle','Ring','Little'),1):
        z=(.0185,.033,.047)[i-1]
        t=seat-U*(.003*i+.00119*i*i)+up*(.0036*i)+out*z
        cur=s.end(digit+'.03.R')
        end=cur.lerp(t-right+hand,.988*h)
        if h:thumb(s,end,h,digit,(51.,44.,36.))
    if release:
        x,y,d=spline(f,[(513,249.,151.,.67),(514,311.,152.,.73),(515,348.,169.,.78),
                      (516,397.,192.,.791),(517,408.,211.,.823),(519,447.,248.,.849)])
        right=right.lerp(anchor(c,x,y,d),release)
        s.wrist(-1,unit(U*.968+up*(.626-.627*ease(f,516,519))-out*.396),unit(up*.419+out),release)
    return right,s.rot('Hand.R'),seat,thumbpt

def housing(c,ctrl,bank,patch,state,out):
    f=c.f
    p,q,scale=free(ctrl,f,bank)
    u,up,w=c.q@X,c.q@Y,c.q@Z
    # Spin the T from the open, forward-facing pinch onto the far plane of
    # the casing. The final contact travels with the skinned trapezius.
    early=case_q(up*.917+u*.371,w+u*.087-up*.114)
    spin=turn(w,spline(f,[(481,-37.),(483,4.),(485,-3.),(488,3.),(491,11.),(493,21.)])[0])
    q=spin@early
    dx,dy,dz=spline(f,[(481,-.006,-.148,.016),(483,-.021,-.09,.016),
                 (485,-.014,-.093,.019),(487,-.003,-.072,.033),(490,.003,-.037,.019),
                 (492,.002,-.029,.019),(494,0.,.024,.009),(495,0.,0.,0.)])
    p+=c.q@V(dx,dy,dz)
    if f>=490:
        contact=ease(f,491,496)
        p1,q1,ok,heights=socket(f,c,patch,state)
        if not ok:out['missed_case'].append(f)
        p=p.lerp(p1,contact);q=q.slerp(q1,ease(f,490,496))
        if f>=496:
            centre=patch.hit(p,q@Z,.015,.019)
            out['sole_mm'][str(f)]=round((p-centre[0]).dot(q@Z)*1.e3,3) if centre else None
    lock(ctrl,f,bank,p,q)
    return p,q

def press(c,s,h,ctrl,bank,scene,skin,state,out):
    f=c.f
    patch=Patch(scene,skin,h,f)
    p,q=housing(c,ctrl,bank,patch,state,out)
    die=p+q@V(0.,.014,.0114)
    framing(c,h,die)
    pads=supports(s)
    rider(c,s)
    U,up,w=c.q@X,c.q@Y,c.q@Z
    tap=beat(f,494,497,498,500)+.717*beat(f,502,505,505,507)+.946*beat(f,507,508,509,511)
    r,rq,target,th=pinch(c,s,p,q,tap)
    l,lq,ok,pad,n=brace(s,patch,f,tap,c)
    if not ok:out['missed_brace'].append(f)
    out['shoulder_fit_mm'][str(f)]=round(1000.*plant(s,r,l),2)
    root(s,pads)
    # Lead with the forearm instead of with the cartridge. Mid-press the
    # humerus is raised. This opens a near-horizontal silhouette into 509.
    ex,ey,ez=spline(f,[(481,-.321,-.101,.076),(484,-.408,-.064,.129),
                   (488,-.374,-.186,.089),(491,-.271,-.253,.04),
                   (493,-.341,-.179,.111),(496,-.43,-.17,.074),
                   (498,-.45,-.17,.05),(501,-.45,-.15,.05),
                   (505,-.45,-.14,.04),(509,-.45,-.13,.04),
                   (512,-.414,-.117,.123),(514,-.371,-.283,.171),
                   (516,-.349,-.416,.093),(519,-.386,-.269,.087)])
    pole=r+c.q@V(ex,ey,ez)
    pole=pole.lerp(s.at('UpperArm.R')+c.q@V(-.286,-.291,.143),ease(f,513,515))
    s.ik(-1,False,r,pole,rebuild=True)
    shaft=unit(s.at('Hand.R')-s.at('Forearm.R'))
    bracket=V(-.538,0.,1.043)-s.r.rest['Hand.R'].translation
    inward=s.rot('Forearm.R')@bracket
    twist(s,'Forearm.R',shaft,inward,-up*.38-w,104.)
    s.rotate('Hand.R',rq)
    pole=l+c.q@V(-.327,.006,-.054)
    s.ik(1,False,l,pole,rebuild=True)
    s.rotate('Hand.L',lq)
    out['brace_mm'][str(f)]=round(1000.*(l-s.at('Hand.L')).length,4)
    if f<=513:
        out['index_mm'][str(f)]=round(1000.*(s.end('Index.03.R')-target).length,4)
        out['opposition_mm'][str(f)]=round(1000.*(s.end('Thumb.03.R')-th).length,3)
    return p,q

SHUTTER=[(456,.336),(458,.323),(459,.526),(460,.681),(462,.587),(465,.617),
          (466,.701),(469,.639),(470,.587),(471,.26),
          (472,.378),(474,.623),(476,.446),(478,.337),(479,.384),(480,.301),
          (481,.542),(482,.62),(483,.438),(485,.319),(487,.384),(489,.558),
          (491,.59),(493,.461),(495,.701),(496,.648),(497,.512),(498,.387),
          (499,.488),(501,.653),(503,.478),(505,.359),(507,.481),(509,.487),
          (511,.641),(512,.741),(513,.719),(514,.681),(516,.519),(518,.62),(519,.612)]
PROOFS=(456,459,460,462,465,469,471,472,474,476,478,479,480,481,482,483,
        484,485,487,489,490,491,493,494,495,496,497,498,499,501,503,505,
        507,509,511,512,513,514,515,516,518,519)

def mark(c,a,h,p,q):
    f=c.f
    def px(point):
        v=c.uv(point)
        if not v:return None
        return [round(v.x*.5,2),round(v.y*.5,2),round(v.z,4)]
    dz=V(0.,.0088,.00736) if f<=471 else V(0.,.014,.0114)
    r={'die':px(p+q@dz),'case':px(p),'lens':round(c.l,3),
       'world':[round(v,5) for v in p],'eye':[round(v,5) for v in c.p]}
    if f>=472:
        r.update(mask=px(a.skull()),jaw=px(h.skull()),chest=px(h.at('Chest')),
                 neck=px(h.at('Neck')),chin=px(a.at('Head')),
                 right=px(a.at('Hand.R')),index=px(a.end('Index.03.R')),
                 knuckle=px(a.at('Index.01.R')),thumb=px(a.end('Thumb.03.R')),
                 left=px(a.at('Hand.L')),brace=px(a.end('Middle.03.L')),
                 elbow=px(a.at('Forearm.R')),shoulder=px(a.at('UpperArm.R')))
    return r

def apply(s,ctx):
    if ctx.get('take')!='Recovery' or s.get('Needle / baked'):return {}
    last,frac=s.frame_current,s.frame_subframe
    out={'take':'Recovery','actors':[],'preserved':[],'keys':0,
         'missed_brace':[],'missed_case':[],'marks':{},'surfaces':[],'anatomy':[],
         'index_mm':{},'brace_mm':{},'opposition_mm':{},'shoulder_fit_mm':{},
         'shoe_mm':{},'sole_mm':{}}
    marks=sorted([(int(m.frame),m.camera) for m in s.timeline_markers if m.camera],
                 key=lambda r:r[0])
    cuts=set(SPAN)|{f for f,_ in marks}
    banks={}
    def bank(o):
        if o not in banks:banks[o]=Tracks(o,456,519,cuts)
        return banks[o]
    def camera(f):
        o=next((ob for t,ob in reversed(marks) if t<=f),s.camera)
        c=Camera(o,bank(o),bank(o.data),f)
        roll.rigged(s,c)
        return c
    def flush():
        out['keys']+=sum(b.commit() for b in banks.values())
        banks.clear()
    cast=find_cast(s,bank,out)
    if 0 not in cast or 1 not in cast:raise RuntimeError('Needle / missing stunt rigs')
    ctrl=next(o for o in s.objects if o.type=='EMPTY' and o.name.startswith('BEACON | CONTROL'))
    lines={}
    for o in list(s.objects):
        k=tag(o.name)
        if (o.type=='MESH' and not o.parent and o.rotation_mode=='QUATERNION' and
                k.startswith('filament ') and k.split()[-1].isdigit()):
            lines[int(k.split()[-1])]=o
    out['lines']=sorted(lines)
    col=bpy.data.collections.new('07–09  /  Needle • practicals and stage')
    s.collection.children.link(col)
    amber(s,ctrl,col,out)
    grit(s,col,out)
    weight_lines(lines)
    body,*receivers=anatomy(s,out,cast)
    fabric(s,out)
    out['veins']=[]
    for o in s.objects:
        if o.type=='MESH' and any(m and tag(m.name).startswith('h2 / vein') for m in o.data.materials):
            out['veins'].append(o.name)
            for m in o.data.materials:
                if m and tag(m.name).startswith('h2 / vein'):
                    o.animation_data_clear();o.hide_render=True
    print('VEINS',out['veins'],flush=True)
    lites(s,col,out,camera(476))
    fenestration(col)
    for f in range(472,520):
        giant(camera(f),cast[1].pose(f))
    flush()
    # Re-read the committed body curves so the ray query and driver
    # evaluation share one pose, even on the half-frame cut boundaries.
    cast=find_cast(s,bank,{'actors':[],'preserved':[]})
    state={}
    for f in range(456,520):
        c=camera(f)
        a=cast[0].pose(f);h=cast[1].pose(f)
        if f<472:p,q=pickup(c,ctrl,bank,lines,out)
        elif f<481:
            p,q=return_shot(c,a,h,ctrl,bank,lines,out)
            if f==477:accents(col,c,a.at('Chest'),receivers)
        else:
            p,q=press(c,a,h,ctrl,bank,s,body,state,out)
            if f==497:accents(col,c,p,receivers)
        if a.dirty:a.write()
        bank(s).push('render.motion_blur_shutter',f,spline(f,SHUTTER),(s.render.motion_blur_shutter,))
    flush()
    # Slimmer gloved fingers; the bone lengths and contacts stay as solved.
    for b in cast[0].ob.pose.bones:
        if b.name.endswith(('.01.R','.01.L')):b.scale=(.84,1.,.84)
    check=find_cast(s,bank,{'actors':[],'preserved':[]})
    for f in PROOFS:
        p,q,_=free(ctrl,f,bank)
        out['marks'][str(f)]=mark(camera(f),check[0].pose(f),check[1].pose(f),p,q)
    for key in ('index_mm','brace_mm','opposition_mm','shoulder_fit_mm'):
        out['max_'+key]=max(out[key].values(),default=.0)
    # The nape sits half a metre from the lens: hold the albedo down while the
    # window bank fills it, and keep the head behind the rider's glove on entry.
    for m in bpy.data.materials:
        if m.library or not m.users or not tag(m.name).startswith('h2 / skin'):continue
        bs=bsdf(m);tint(m,bs,'Base Color',(1.,1.,1.),'window exposure')
        nd=bs.inputs['Base Color'].links[0].from_node
        tint(m,bs,'Coat Weight',(.48,.48,.48),'window sheen');tint(m,bs,'Specular IOR Level',(.5,)*3,'dry sheen') if bs.inputs['Specular IOR Level'].is_linked else plain(bs,'Specular IOR Level',.14)
        for f,k in[(456,1.),(480,1.),(481,.72),(485,.6),(489,.45),(492,.24),(496,.34),(499,.56),(503,.78),(519,.8)]:
            nd.inputs[2].default_value=(k*.9,k,k*.6,1.);nd.inputs[2].keyframe_insert('default_value',frame=f)
        for c in m.node_tree.animation_data.action.fcurves:
            for q in c.keyframe_points:
                if q.co.x==480 and nd.name in c.data_path:q.interpolation='CONSTANT'
    c=camera(484);d=2.3;k=c.width*d/(480.*c.l)
    b=Mason(col,'Window pier / walnut',[material('Pier walnut',(.006,.009,.012),.7)],99)
    b.box(anchor(c,402.,100.,d),(80.*k,3.2,.05),0,c.q.to_euler());appearance(b.finish(.004),481,519)
    hb=cast[1].ob.pose.bones['Head']
    for f,k in[(456,1.),(480,1.),(481,.68),(485,.7),(488,.82),(492,1.),(519,1.)]:
        hb.scale=(k,k,k);hb.keyframe_insert('scale',frame=f)
    ad=cast[1].ob.animation_data
    for c in ad.action.fcurves:
        if c.data_path.endswith('["Head"].scale'):
            for q in c.keyframe_points:
                if q.co.x==480:q.interpolation='CONSTANT'
    out['build']='Needle 3.0'
    s['Needle / baked']=out['build']
    s.frame_set(last,subframe=frac)
    return out
