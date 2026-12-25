"""Physical portrait and lens pass. No review image is loaded.
All moving focus marks inherit the real Head joint rather than 2D screen transforms.
"""
import bpy,math,re
from mathutils import Vector,Quaternion,Matrix
from lab import blocks,SHOTS
from math import pi,radians,sin,cos
def curves(x,p):
    ad=getattr(x,'animation_data',None)
    if not ad or not ad.action:return []
    return [v for v in ad.action.fcurves if v.data_path==p and not v.mute]
def scale(x,p,m=1.,bias=0.):
    ch=curves(x,p)
    if not ch:
        owner=x;parts=p.split('.')
        for i in parts[:-1]:owner=getattr(owner,i)
        setattr(owner,parts[-1],getattr(owner,parts[-1])*m+bias)
    for f in ch:
        for k in f.keyframe_points:
            v,l,r=k.co.y,k.handle_left.y,k.handle_right.y
            k.co.y=v*m+bias;k.handle_left.y=l*m+bias;k.handle_right.y=r*m+bias
        f.update()
def appearance(o,a,b):
    for n,hide in [(a-1,True),(a,False),(b,False),(b+1,True)]:
        o.hide_render=hide;o.keyframe_insert('hide_render',frame=n,group='Call sheet')
        o.hide_viewport=hide;o.keyframe_insert('hide_viewport',frame=n,group='Call sheet')
    for f in [*curves(o,'hide_render'),*curves(o,'hide_viewport')]:
        for k in f.keyframe_points:k.interpolation='CONSTANT'
def card(s,group,n,name,p,t,size,power,col,angle=87.,ratio=1.,spec=1.,mode='AREA'):
    # Values in the coordinate system of the camera at the scene blocking mark.
    # The lamp then stays in world space as actors and camera move in front of it.
    sh=SHOTS[n-1];cam=s.camera.matrix_world.normalized().copy()
    key='R3 | %02d • '%n+name;l=bpy.data.lights.new(key,mode);l.energy=power;l.color=col
    o=bpy.data.objects.new(key,l);group.objects.link(o)
    o.location=cam@Vector(p)
    o.rotation_euler=(cam.to_3x3()@(Vector(t)-Vector(p))).to_track_quat('-Z','Y').to_euler()
    if mode=='AREA':
        l.shape='RECTANGLE';l.size=size;l.size_y=size*ratio;l.spread=radians(angle);l.specular_factor=spec
    if mode=='SPOT':
        l.spot_size=radians(angle);l.spot_blend=.73;l.shadow_soft_size=size
    l.use_shadow=True;appearance(o,sh['start'],sh['end'])
    return o
def follow(s,col,who,anchor,depth=0.):
    rig=next((o for o in s.objects if o.type=='ARMATURE' and who.lower() in o.name.lower() and 'Head' in o.pose.bones),None)
    if not rig:return
    c=s.camera;d=c.data.dof
    target=rig.matrix_world@rig.pose.bones['Head'].head
    if anchor:
        obj=next((o for o in s.objects if o.type=='MESH' and anchor.lower() in o.name.lower()),None)
        if obj:
            center=sum((obj.matrix_world@Vector(v) for v in obj.bound_box),Vector())/8
            if (center-target).length<.48:target=center
    z=c.matrix_world.to_quaternion()@Vector((0,0,1))
    f=bpy.data.objects.new('R3 | 1st AC  •  '+c.name,None);col.objects.link(f)
    f.empty_display_type='CIRCLE';f.empty_display_size=.022;f.parent=rig;f.parent_type='BONE';f.parent_bone='Head'
    bpy.context.view_layer.update()
    f.matrix_world=Matrix.Translation(target+depth*z)
    d.use_dof=True;d.focus_object=f;d.focus_subtarget=''
    return round(-1*(c.matrix_world.inverted()@f.matrix_world.translation).z,4)
TREAT={'Corridor':{'Rage • cheek':1.11,'Teeth • small source':.82,'Light pool.014':.603,'Light pool.015':1.175,'Light pool.016':.58,'Light pool.017':.67,'Relay fan':.481,'Cable rebound':.56,'Arcing contact':.635},
'Lattice':{'White temple':1.418,'Hollow of cheek':.72,'Knot   /   Wet teeth':.95},
'Snarl':{'Skyline kick':1.51,'Eyeline | broken':.781,'H2 • brow rake':.82,'Crown | behind':1.71,'Rise | brow':1.49,'Rim brush':1.25,'Chin return':.62,'Sunlight | low':.685,'Stone fill':.846,'Orbital thread':2.24,'Shoulder edge':1.38,'Cold return':3.9},
'Resolve':{'Skyline kick':1.7,'H2 • brow rake':.57,'Eye socket return':.55,'Shoulder edge':2.33,'Dentine':.33,'Opposed far':.75,'Stone fill':.77,'Sky | Window line':.83,'Shoulder cyan':2.51,'Cold return':3.8}}
def apply(s,ctx):
    t=ctx['take']
    if t not in TREAT:return {}
    group=bpy.data.collections.new('11   /   Portrait • negative fill and edge');s.collection.children.link(group)
    run={'tuned':{},'follow':{}}
    for o in s.objects:
        if o.type!='LIGHT':continue
        for k,v in TREAT.get(t,{}).items():
            if k in o.name:scale(o.data,'energy',v);run['tuned'][o.name]=v;break
    for n,a,b,h in blocks(ctx):
        if n not in (14,32,35,66,68):continue
        s.frame_set(h);bpy.context.view_layer.update()
        c=s.camera;d=c.data
        def add(*args,**kw):return card(s,group,n,*args,**kw)
        cold=(.635,.817,1.);silver=(.807,.93,1.);skin=(1.,.905,.716)
        if n==14:
            scale(d,'shift_y',1,-.0245);scale(d,'shift_x',1,.015);scale(d,'lens',.978)
            d.dof.aperture_fstop=2.86
            run['follow'][n]=follow(s,group,'Hulk','Eyes • pupils',-.009)
            add('Shutter slit on jaw',(.958,-.038,-1.086),(.343,-.035,-1.409),.198,.277,skin,48,.638)
            add('Overhead practical',(-.307,.789,-2.325),(-.107,.187,-1.824),.66,.91,silver,69,.215)
            add('Wet return • eyes',(.463,.216,-.719),(.192,.084,-1.47),.074,.181,silver,26,.53)
            add('Left web kick',(-1.18,.79,-2.509),(-.601,.032,-1.934),.35,1.14,cold,51,1.051)
        if n==32:
            d.dof.aperture_fstop=2.71;scale(d,'shift_y',1,.002);scale(d,'shift_x',1,.008)
            add('Streak across gray',(-.721,.664,-2.725),(.322,.209,-2.063),.473,2.435,silver,48,.48)
            add('Window bounced from stone',(.692,.033,-1.345),(.425,.133,-2.036),.641,.195,skin,55,1.13)
        if n==35:
            d.dof.aperture_fstop=5.1;scale(d,'shift_y',1,-.002);scale(d,'shift_x',1,.007)
            add('High edge • follicles',(-.401,.439,-1.614),(.021,.115,-1.274),.314,1.14,silver,54,.559)
            add('White trace on the ear',(-.449,.113,-1.59),(-.06,.031,-1.29),.209,.58,silver,61,.457)
        if n==66:
            scale(d,'shift_x',1,-.009);scale(d,'shift_y',1,.0019)
            add('Highcut • temple',(.233,.207,-3.417),(.115,.058,-3.26),.085,.032,silver,46,.473)
            add('Return • grazing collar',(.601,.126,-3.653),(.291,.057,-3.4),.213,.327,cold,55,.47)
            add('Belled white • lip',(.29,-.004,-3.236),(.069,-.062,-3.235),.142,.015,skin,51,.64)
        if n==68:
            scale(d,'ortho_scale',.988);scale(d,'shift_y',1,-.0015)
            add('Day through dust',(.439,.173,-3.691),(.234,.038,-3.5),.187,.199,silver,47,.673)
            add('Shoulder • gold skip',(.569,.091,-3.165),(.266,-.042,-3.42),.181,.12,skin,51,1.18)
            add('Upper sideburn',(.236,.221,-3.576),(.123,.136,-3.364),.087,.033,cold,46,.875)
        if n in (66,68):
            bias=.083 if n==68 else 0.
            add('Soft return from shoulder',(.176,.056+bias,-2.805),(.053,-.055+bias,-3.258),.305,.152 if n==68 else .091,skin,45,1.2)
            add('Cool glint in the bridge',(.125,.114+bias,-3.062),(.033,-.014+bias,-3.21),.055,.021,silver,43,.82)
    run['additions']=len(group.objects)
    return run
