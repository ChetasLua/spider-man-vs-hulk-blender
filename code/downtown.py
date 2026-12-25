"""Fresnel unit. Modelled spun brass, lit silk and an array of low-angle strip practicals."""
import bpy,math,numpy as np
from mathutils import Vector,Matrix,Euler
from keyring import scale,card,appearance
from lightbook import material,retire,Build,opower
from math import sin,cos,pi
def frustum(col,title,c,basis,loops,mat):
    vs=[];fs=[]
    for k,(z,r) in enumerate(loops):
        for i in range(80):
            angle=i*2*pi/80.;rr=r+.00041*sin(3.*angle)
            vs.append(c+basis@Vector((rr*cos(angle),rr*sin(angle),z)))
            if k:
                a=(k-1)*80+i;b=(k-1)*80+(i+1)%80
                fs.append((a,b,b+80,a+80))
    me=bpy.data.meshes.new(title);me.from_pydata(vs,[],fs);me.materials.append(mat);me.update()
    me.polygons.foreach_set('use_smooth',np.ones(len(fs),dtype='?'))
    o=bpy.data.objects.new(title,me);col.objects.link(o);appearance(o,286,410);return o
def rim(s,col):
    old=next((q for q in s.objects if 'overturned silk drum' in q.name),None)
    if old:retire(old)
    c=Vector((.235,2.751,1.018))
    q=Vector((-.405,-.912,.064)).normalized().to_track_quat('Z','Y').to_matrix()
    m=material('Tobacco linen • ivory',(.971,.636,.421),.52,.0,1.96,67.)
    copper=material('Silk edge • toasted',(.683,.425,.231),.446,.51,1.66)
    brass=material('Worn joint',(.192,.093,.049),.29,.82,.015)
    light=material('Filament • clouded glass',(1.,.71,.41),.31,.0,23.)
    m2=material('Silk • inside',(.958,.584,.339),.57,.0,2.76)
    frustum(col,'Ivory silk • raw evening',c,q,[(-.269,.229),(-.266,.23),(.254,.269),(.258,.269)],m)
    frustum(col,'Ivory silk • interior',c,q,[(.255,.265),(-.26,.225)],m2)
    for h,r in ((.255,.268),(-.267,.229)):
        frustum(col,'Brass • wire rim',c,q,[(h+.003*cos(t),r+.004*sin(t)) for t in np.linspace(0,pi*2,11)],copper)
    frustum(col,'Lamp holder',c,q,[(-.606,.035),(-.26,.035),(-.17,.033),(-.163,.06),(-.027,.054)],brass)
    frustum(col,'Diffuser • pearl',c,q,[(-.028,.036),(.019,.036),(.07,.076),(.117,.078),(.16,.051),(.173,.0001)],light)
    b=Build(s,col,5,'Shade • wire frame')
    for i in range(3):
        t=i*2*pi/3+.36
        b.rod(c+q@Vector((.032*cos(t),.032*sin(t),-.11)),c+q@Vector((.226*cos(t),.226*sin(t),-.266)),.0054,brass)
    b.done(.0013)
    # Actual emitted point at the bulb's open end to warm the shade's inside.
    d=bpy.data.lights.new('Incandescent fill','POINT');d.energy=1.15;d.shadow_soft_size=.074;d.color=(1,.583,.294)
    o=bpy.data.objects.new(d.name,d);o.location=c+q@Vector((0,0,.184));col.objects.link(o);appearance(o,286,410)
    # Two low, chamfered seat backs leave a distinct row of speculars under the casements.
    b=Build(s,col,5,'Ironwood • chairs');m=material('Ironwood • chair back',(.122,.151,.163),.428,.216,.033)
    for i in range(3):
        origin=Vector((1.81+.694*i,2.85+.11*i,0.));rot=Euler((.168,.0,.43-.16*i),'XYZ').to_matrix()
        b.box(origin+Vector((0,0,.49)),(.446,.474,.057),m)
        b.box(origin+Vector((0,.141,.769)),(.429,.064,.561),m,rot)
        for x in (-.168,.168):
            for y in (-.158,.168):
                b.rod(origin+Vector((x,y,.49)),origin+Vector((x*1.16,y*1.18,.015)),.032,brass)
    b.done(.025)
def strips(s,col):
    for i,(z,h,lamp) in enumerate([(1.39,.008,.412),(1.433,.005,.428),(1.62,.013,.491),(1.732,.005,.318),(1.862,.012,.436)]):
        p=Vector((-1.993,1.032+.024*i,z-.21))
        aim=Vector((.3,-.18,z));d=bpy.data.lights.new('Mica strip / %02d'%i,'AREA')
        d.shape='RECTANGLE';d.size=1.01+.12*cos(i*2.);d.size_y=h;d.spread=.014;d.energy=lamp;d.color=(.599,1.,.619)
        o=bpy.data.objects.new(d.name,d);col.objects.link(o);o.location=p
        o.rotation_euler=((aim-p).to_track_quat('-Z','Y')@Euler((0,0,.116)).to_quaternion()).to_euler()
        appearance(o,370,410)
def apply(s,c):
    if c['take']!='FirstStrike':return {}
    col=bpy.data.collections.new('17   /   Late daylight • furniture & strips');s.collection.children.link(col)
    rim(s,col);strips(s,col)
    for m in bpy.data.materials:
        if 'Torn umber' in m.name and m.use_nodes:
            g=m.node_tree;bs=next((x for x in g.nodes if x.type=='BSDF_PRINCIPLED'),None)
            if not bs:continue
            k=bs.inputs['Base Color']
            if k.is_linked:
                u=g.nodes.new('ShaderNodeMixRGB');u.blend_type='MULTIPLY'
                u.inputs[0].default_value=1.;u.inputs[2].default_value=(.562,.571,.462,1)
                g.links.new(k.links[0].from_socket,u.inputs[1]);g.links.new(u.outputs[0],k)
                u.location=(bs.location.x-244,bs.location.y+149)
            else:k.default_value=(.071,.043,.029,1)
            bs.inputs['Roughness'].default_value=.811
        elif 'Booth • silver aureole' in m.name:opower(m,1.22)
        elif 'Booth • blue bloom' in m.name:opower(m,1.393)
        elif 'Booth • cyan dust' in m.name:opower(m,1.26)
    for o in s.objects:
        if o.type!='LIGHT':continue
        for key,f in (('Slam • overhead fill',.78),('Shoulder rake',.74),('Book bounce',.68),('Cove • blue',.87),('Web shot • warm',.736),('carbon return',.76)):
            if key in o.name:scale(o.data,'energy',f);break
    for n,f in ((2,156),(3,239),(4,272),(5,329),(6,446)):
        s.frame_set(f);bpy.context.view_layer.update()
        def add(*args):return card(s,col,n,*args)
        if n==2:
            add('Cuff flare',(-.626,.09,-1.186),(-.192,-.11,-1.394),.123,.643,(.94,.793,.603),57,.614)
        if n==3:
            add('Crown high light',(.466,1.357,-6.66),(.043,.687,-5.692),.564,35.31,(.571,.764,.786),54,.48)
            add('Cable shimmer',(-2.22,1.823,-6.313),(-1.017,-.54,-4.56),.283,25.52,(.627,.836,.939),47,1.832)
        if n==4:
            add('Copper floor',(.901,.363,-1.226),(.128,-.076,-1.58),.495,5.11,(1.,.629,.372),73,1.132)
        if n==5:
            add('Pearl • flyaways',(.203,1.89,-5.213),(.296,.289,-3.963),.493,21.91,(.74,.83,.964),54,.469)
        if n==6:
            add('Cold reverse key',(-.531,.269,-1.145),(.023,.057,-.97),.184,.984,(.481,.791,1.),56,1.6)
    return {'pieces':len(col.objects)}
