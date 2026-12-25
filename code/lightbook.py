"""Raking daylight, practical motivators and physically blocking pieces. Native Blender.
All lamps and set fittings remain editable geometry in world coordinates. No screens
contain photographs or text textures. There are no external image inputs.
"""
from keyring import scale,appearance,card
from lab import blocks,SHOTS
from mathutils import Vector,Matrix,Quaternion,Euler
from math import sin,cos,pi,radians
from random import Random
import bpy,math,numpy as np
def opower(m,amt,pins=('Strength','Emission Strength')):
    # Insert a gain on the existing surface or volumetric emitter.
    if not m or not m.use_nodes:return
    g=m.node_tree
    for n in list(g.nodes):
        if n.type not in ('EMISSION','BSDF_PRINCIPLED','PRINCIPLED_VOLUME','VOLUME_PRINCIPLED','VOLUME_SCATTER'):continue
        for i in n.inputs:
            if i.name not in pins:continue
            if i.is_linked:
                a=g.nodes.new('ShaderNodeMath');a.operation='MULTIPLY';a.location=n.location+Vector((-145,-259));a.label='R3 • attenuate'
                a.inputs[1].default_value=amt;g.links.new(i.links[0].from_socket,a.inputs[0]);g.links.new(a.outputs[0],i)
            elif i.default_value!=0.:
                if g.animation_data and g.animation_data.action:
                    for c in g.animation_data.action.fcurves:
                        if c.data_path==i.path_from_id('default_value'):
                            for k in c.keyframe_points:k.co.y*=amt;k.handle_left.y*=amt;k.handle_right.y*=amt
                i.default_value*=amt
def retire(o):
    o.hide_render=True
    if o.animation_data and o.animation_data.action:
        for f in o.animation_data.action.fcurves:
            if f.data_path in ('hide_render','hide_viewport'):f.mute=True
    o.hide_viewport=True
def material(n,c,w=.48,m=.0,power=0.,noise=0.):
    name='R3   /   '+n
    if bpy.data.materials.get(name):return bpy.data.materials[name]
    mat=bpy.data.materials.new(name);mat.use_nodes=True;mat.diffuse_color=(*c,1)
    g=mat.node_tree
    bs=next(x for x in g.nodes if x.type=='BSDF_PRINCIPLED')
    for k,v in [('Base Color',(*c,1)),('Metallic',m),('Roughness',w),('Emission Color',(*c,1)),('Emission Strength',power)]:bs.inputs[k].default_value=v
    if noise:
        tc=g.nodes.new('ShaderNodeTexCoord');tc.location=(-712,41)
        gr=g.nodes.new('ShaderNodeTexNoise');gr.location=(-539,31);gr.inputs['Scale'].default_value=noise;gr.inputs['Detail'].default_value=4.71;g.links.new(tc.outputs['Object'],gr.inputs[0])
        mix=g.nodes.new('ShaderNodeValToRGB');mix.location=(-315,171)
        mix.color_ramp.elements[0].position=.218;mix.color_ramp.elements[1].position=.736
        for elm,h in zip(mix.color_ramp.elements,[.331,1.51]):elm.color=(*(min(1.,z*h) for z in c),1.)
        g.links.new(gr.outputs[0],mix.inputs[0]);g.links.new(mix.outputs[0],bs.inputs['Base Color'])
        bp=g.nodes.new('ShaderNodeBump');bp.location=(-213,-257);bp.inputs['Distance'].default_value=.0017;bp.inputs['Strength'].default_value=.28
        g.links.new(gr.outputs[0],bp.inputs['Height']);g.links.new(bp.outputs[0],bs.inputs['Normal'])
    return mat
def mark(s,x,y,depth):
    # Place fitted props in front of a physical lens. X,Y are blocking marks.
    cam=s.camera;f=cam.data.view_frame(scene=s);x0,x1=min(v.x for v in f),max(v.x for v in f)
    y0,y1=min(v.y for v in f),max(v.y for v in f)
    y=.5+(.5-y)*1600/s.render.resolution_y
    v=Vector((x0+(x1-x0)*x,y0+(y1-y0)*y,f[0].z))
    if cam.data.type=='PERSP':v*=depth/-v.z
    else:v.z=-depth
    return cam.matrix_world.normalized()@v
class Build:
    def __init__(self,s,col,n,title):
        self.s=s;self.col=col;self.n=n;self.title=title;self.v=[];self.f=[];self.mi=[];self.mats=[]
    def mat(self,m):
        if m not in self.mats:self.mats.append(m)
        return self.mats.index(m)
    def box(self,pos,dim,mat,rot=None):
        rot=rot if rot is not None else Matrix.Identity(3)
        c=Vector(pos);w,d,h=[k*.5 for k in dim];p=len(self.v)
        self.v.extend([c+rot@Vector(x) for x in [(-w,-d,-h),(w,-d,-h),(w,d,-h),(-w,d,-h),(-w,-d,h),(w,-d,h),(w,d,h),(-w,d,h)]])
        self.f.extend([tuple(p+j for j in face) for face in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]])
        self.mi.extend([self.mat(mat)]*6)
    def rod(self,q,r,w,mat):
        q,r=Vector(q),Vector(r);v=r-q
        if v.length<1e-6:return
        self.box((q+r)/2,(w,w,v.length),mat,v.to_track_quat('Z','Y').to_matrix())
    def shard(self,pos,w,d,h,mat,rot):
        j=len(self.v);c=Vector(pos);v=[(-.71*w,-d,-h),(.55*w,-d,-h),(.17*w,d,-h),(-.38*w,-d,h),(.52*w,-d,h),(.02*w,d,h)]
        self.v.extend([c+rot@Vector(p) for p in v])
        self.f.extend([tuple(j+i for i in f) for f in [(0,2,1),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)]])
        self.mi.extend([self.mat(mat)]*5)
    def done(self,w=0):
        if not self.f:return None
        label='R3 | %02d  •  '%self.n+self.title
        m=bpy.data.meshes.new(label);m.from_pydata(self.v,[],self.f)
        for mat in self.mats:m.materials.append(mat)
        m.polygons.foreach_set('material_index',np.asarray(self.mi,dtype='i'));m.update()
        o=bpy.data.objects.new(label,m);self.col.objects.link(o)
        if w>0:
            v=o.modifiers.new('Broken edge • highlight','BEVEL');v.width=w;v.segments=2;v.limit_method='ANGLE';v.harden_normals=True
        sh=SHOTS[self.n-1];appearance(o,sh['start'],sh['end']);return o
def on_air(s,col,n,anchor,dims,count,wind,ratio=1.,warm=False):
    # Dust and glass chips with true thickness, split into 4 advected strata.
    R=Random(9102+n);u=R.uniform
    h=SHOTS[n-1]['hero'];a=SHOTS[n-1]['start'];b=SHOTS[n-1]['end']
    pin=mark(s,*anchor);base=s.camera.matrix_world.normalized().to_3x3()
    mats=[material('Oyster lime',(.368,.307,.241),.681,.06,.13),material('Silver dust',(.444,.582,.63),.35,.27,.39),material('Slate',(.098,.083,.071),.593,.031,.094),material('Refracted pin',(.874,.604,.297) if warm else (.68,.814,.916),.263,.43,.79)]
    for layer in range(4):
        batch=Build(s,col,n,'Suspension %d'%layer)
        for i in range(max(2,count//4)):
            p=Vector(tuple(R.gauss(0.,w*.42) for w in dims))
            z=ratio*u(.0005,.00232)*(1.782 if layer==3 else 1.)
            r=Euler((u(-3,3),u(-3,3),u(-3,3))).to_matrix()
            batch.shard(pin+base@p,z*u(.8,3.74),z*u(.22,1.7),z*.18,R.choice(mats[:3] if R.random()<.746 else mats[-1:]),r)
        o=batch.done();o.visible_shadow=False;o.visible_diffuse=False
        mtx=base@(Vector(wind)*u(.43,1.53));theta=u(-.03,.03)
        for f in sorted({a-1,h,b+1}):
            t=(f-h)/24
            o.location=mtx*t+Vector((theta*t,theta*t*.23,-.14*ratio*t*t));o.keyframe_insert('location',frame=f)
def consoles(s,col,n):
    # Depth-set switch rack, pair of hinged displays, frames and discrete indicators.
    case=material('Slate enamel',(.017,.022,.028),.306,.719,0.,107)
    rail=material('Blackened angle',(.076,.073,.061),.269,.803,0.,183)
    charcoal=material('Chassis',(.018,.017,.014),.427,.218)
    glass=material('Monitor glass',(.005,.024,.029),.204,.417,.197)
    mint=material('Trace • phosphorus',(.024,.283,.276),.294,.143,1.38)
    cyan=material('Trace • scope',(.032,.155,.182),.332,.131,.961)
    red=material('Bank select',(.566,.082,.009),.323,.131,1.37)
    marks=Build(s,col,n,'Monitoring station • amber and turquoise')
    R=Random(2149);u=R.uniform
    center=mark(s,.991,.641,3.687)
    P=s.camera.matrix_world.to_3x3().normalized()
    for j in range(2):
        K=P@Euler((radians(-8+j*14),radians(-13.-j*6),radians(-21+j*11))).to_matrix()
        home=center+P@Vector((.017-.048*j,-.411*j,.102*j))
        if not j:home+=P@Vector((.0,.126,0))
        def box(x,y,z,w,h,d,m):marks.box(home+K@Vector((x,y,z)),(w,h,d),m,K)
        box(.0,.0,-.058,.819,.474,.119,case)
        box(.0,.0,.008,.771,.414,.013,glass)
        for i in (-1,1):
            box(.394*i,0.,.012,.027,.451,.016,rail);box(0.,.218*i,.012,.817,.018,.019,rail)
        for i in range(28):
            line=.182-i*.0139
            box(-.329,line,.017,.053,.00144,.0015,cyan)
            if R.random()<.81:
                w=u(.029,.226)
                box(-.266+.5*w,line,.017,w,.00152,.0017,mint if i%4==0 else cyan)
                box(.12+.033*(i%4),line,.017,u(.011,.155),.00155,.00171,cyan)
        for i in range(27):
            box(.098+.0081*i,-.036+sin(i*.322)*.031,.018,.003,u(.008,.073),.002,mint if i%6==1 else cyan)
        for i in range(5):box(-.292+i*.041,-.221,.028,.011,.0048,.003,red if not i else cyan)
        box(.345,-.38,-.09,.065,.431,.08,charcoal)
    for j in range(4):
        p=center+P@Vector((.094*j-.21,-.417,.0))
        q=center+P@Vector((-.34+.128*j,-.702,-.08))
        marks.rod(p,q,.012,case)
    marks.done(.00047)
def ceiling(s,col,n):
    shell=material('Smoked chalk',(.029,.032,.033),.735,.091,0.,42.)
    slab=material('Oil steel',(.061,.067,.077),.39,.497,0.,82.)
    gold=material('Old conduit',(.12,.082,.032),.439,.614,0.,84.)
    vent=material('Slots',(.008,.009,.012),.641,.09)
    low=Build(s,col,n,'Blackout • louvred ceiling')
    R=s.camera.matrix_world.to_3x3().normalized()
    # A deep solid return underneath the existing boxed spotlight. Provides a
    # real back wall behind its spill; the moving arm crosses it in front.
    root=mark(s,.076,.706,5.56)
    m=R@Euler((.22,.067,-.062)).to_matrix()
    for i in range(10):
        low.box(root+m@Vector((-.222+i*.481,-.292,-.059)),(.466,3.63,.106),shell,m)
        low.box(root+m@Vector((-.438+i*.481,-.286,.018)),(.017,3.61,.021),vent,m)
    q=mark(s,.072,.251,3.602)
    u=R@Euler((-.3,.136,-.13)).to_matrix()
    for i in range(8):
        low.box(q+u@Vector((-.079,.181*i-.12,0)),(1.749,.147,.074),slab if i==1 else shell,u)
    for i in range(4):
        low.box(q+u@Vector((-.065,.151+.047*i,.048)),(1.76,.014,.023),gold if i%3==0 else vent,u)
    low.done(.003)

def thin(s,t):
    r=[]
    if t=='FirstStrike':
        for o in list(s.objects):
            if 'Booth • conic spill' in o.name or 'Booth • forearm spill' in o.name:
                retire(o);r.append(o.name)
            if 'High gallery • pair of light wells' in o.name or 'Divided casements • dark direction fins' in o.name or 'High gallery • waxed mullions' in o.name:
                # Preserve the frame, move its head jamb below the header.
                o.delta_location.z-=1.22
        for m in bpy.data.materials:
            if 'Booth • silver aureole' in m.name:opower(m,.78)
            elif 'Booth • cyan dust' in m.name:opower(m,.76)
            elif 'Booth • blue bloom' in m.name:opower(m,.738)
            elif 'Day well' in m.name:opower(m,.57)
        for o in s.objects:
            if o.type!='LIGHT':continue
            if 'Projector • cool bounce' in o.name:scale(o.data,'energy',.54)
            elif 'Projector • cool edge' in o.name:scale(o.data,'energy',.819)
            elif 'Web shot • warm edge' in o.name:scale(o.data,'energy',.36)
    if t=='Corridor':
        for m in bpy.data.materials:
            if 'Amber relay vapour' in m.name:opower(m,.085,('Density','Emission Strength'))
            if m.name.startswith('Spark • arc'):opower(m,.557)
            if 'Haze • conduit' in m.name:opower(m,.479,('Density','Emission Strength'))
        for o in s.objects:
            if o.type=='LIGHT' and 'Relay fan' in o.name:scale(o.data,'energy',.429)
    if t=='Rush':
        for m in bpy.data.materials:
            if 'Lamp haze' in m.name:opower(m,.72,('Emission Strength','Density'))
    if t=='Recovery':
        for m in bpy.data.materials:
            if any(k in m.name.lower() for k in ('diode','timer','indicator','register • light','led strip','phosphor')):
                opower(m,1.71)
    if t=='Collision':
        for m in bpy.data.materials:
            if m.name.startswith(('Hudson   /   facade','Hudson   /   sky')):opower(m,.724)
    if t=='Burst':
        for m in bpy.data.materials:
            if 'whiteout' in m.name.lower():opower(m,.65,('Emission Strength','Density'))
    if t in ('Lattice','Inversion'):
        for o in s.objects:
            if o.type=='LIGHT' and ('Honey   /   cloudbreak' in o.name or 'East sun' in o.name):scale(o.data,'energy',.86)
    return r
def apply(s,ctx):
    t=ctx['take'];retired=thin(s,t);col=bpy.data.collections.new('12  /  The practical unit • solids and light');s.collection.children.link(col)
    L=0
    for n,a,b,hero in blocks(ctx):
        f=max(a,min(b,hero));s.frame_set(f);bpy.context.view_layer.update()
        def lamp(*args,**kw):return card(s,col,n,*args,**kw)
        def dust(*args):return on_air(s,col,n,*args)
        sky=(.535,.764,1.);day=(.721,.846,1.);cream=(1.,.833,.602);gold=(1.,.526,.231);brass=(1.,.306,.071)
        if n==1:
            lamp('Window across ribcage',(3.198,1.157,-4.425),(1.137,-.037,-5.094),1.039,39.8,cream,51,1.57)
            lamp('Cool cut on suit',(-1.133,.491,-5.582),(-1.975,-.731,-5.082),.282,5.49,sky,56,1.41)
            lamp('Gallery rain',(.418,1.13,-6.537),(.852,.344,-5.108),.426,13.72,day,49,.257)
            dust((.58,.341,5.5),(3.1,2.35,1.84),235,(.146,-.043,.055),.77)
        if n==2:
            lamp('Left shoulder edge',(-.761,.613,-2.402),(-.103,-.141,-2.149),.309,2.59,day,51,.385)
            lamp('Filament over wrist',(.941,-.041,-1.533),(.221,-.199,-2.217),.247,2.414,gold,56,1.407)
            lamp('Aging concrete',(.316,.838,-2.654),(-.132,-.264,-3.014),.269,4.97,cream,56,1.284)
        if n==3:
            consoles(s,col,3)
            lamp('High venetian',(-1.143,1.818,-5.113),(.323,.298,-5.795),.455,11.72,day,42,.16)
            lamp('Collar bounce',(.918,.557,-5.866),(.043,.577,-4.495),.329,5.7,sky,63,.49)
            dust((.49,.35,5.24),(3.,1.78,2.31),135,(.054,.033,.043),.691)
        if n in (4,5):
            lamp('Cable rakes',(-1.382,.239,-1.414) if n==4 else (-1.76,1.567,-4.624),(-.183,-.032,-1.721) if n==4 else (.084,-.122,-4.133),.482,5.914 if n==4 else 18.52,day,55,.281)
            if n==5:dust((.44,.57,3.85),(2.09,2.26,2.1),241,(.216,-.116,.131),.81)
        if n==6:
            ceiling(s,col,6)
            lamp('Blue hit on triceps',(-.394,.198,-1.044),(-.037,-.114,-.894),.148,1.429,(.47,.803,1.),58,.49)
            lamp('Barrel • cold',(-.247,.137,-.818),(-.162,-.042,-.672),.127,.792,(.782,.923,1.),61,.46)
            lamp('Eye • blue source',(.54,.281,-.681),(.143,.055,-1.021),.335,1.417,day,47,.378)
            lamp('Camera-side booklight',(-.213,.197,-.371),(.163,-.115,-1.),.534,1.779,(.551,.83,1.),86,.753)
            dust((.332,.433,1.49),(1.4,.908,1.123),97,(.055,.017,.066),.471)
        if n==7:
            lamp('Scrape • leading edge',(-.37,.151,-.772),(-.016,.004,-.55),.274,.81,day,28,.13)
        if n==8:
            lamp('Hot edge over hand',(-.639,.343,-1.619),(-.16,.056,-1.63),.301,3.19,sky,39,.359)
        if n==9:
            lamp('Window on neck',(.073,.276,-.886),(-.034,.042,-.627),.113,1.462,day,44,.41)
            lamp('Finger return',(-.23,.21,-.712),(-.115,0.,-.557),.083,.333,cream,52,.463)
        if n==10:
            lamp('Door shaft',(.929,1.223,-5.08),(-.16,-.15,-4.181),.49,9.126,day,41,.41)
            dust((.55,.52,3.841),(3.514,2.34,1.89),215,(-.769,.176,.1),1.81)
        if n==11:
            lamp('Dry wall burning',(.926,.59,-5.54),(.121,.252,-4.69),.507,9.307,cream,58,1.31)
            dust((.578,.442,4.272),(2.78,1.49,1.93),296,(.693,.172,.622),2.219)
        if n==12:
            lamp('Relay • high side',(1.697,.353,-4.961),(.328,.677,-5.462),.531,42.13,(1.,.434,.173),63,1.372)
            lamp('Cold breach',(-.189,1.294,-6.527),(-.058,.226,-4.952),.387,19.2,day,63,.433)
            lamp('Under eye',(.675,-.73,-2.24),(-.078,-.19,-2.546),.309,5.89,brass,53,1.61)
        if n==13:
            lamp('Gallery • under boot',(.405,-.04,-1.39),(-.178,-.014,-.985),.15,1.436,gold,51,1.161)
        if n==14:
            lamp('Warm grazing light',(.821,.033,-1.097),(.225,.026,-1.439),.172,.782,(1.,.862,.631),38,.231)
            lamp('Binding spark',(-.291,.445,-2.061),(-.257,.197,-1.762),.126,.589,day,61,1.28)
            dust((.413,.17,2.37),(1.47,.623,.541),116,(.124,-.037,.287),.59)
        if n==15:
            lamp('Service hatch • side',(-.593,.271,-1.335),(-.073,.006,-1.057),.23,1.908,day,47,1.752)
        if n in (16,17,18):
            lamp('Door • oblique return',(-1.814,1.161,-3.931),(-.233,-.052,-3.37),.261,9.73,day,63,1.614)
            if n!=18:dust((.37,.586,3.41),(2.639,1.22,1.761),146,(.182,.145,.073),1.2)
        if n in (19,20,21):
            if n==21:lamp('Receiver • low cool edge',(.82,.123,-2.322),(.039,.004,-2.003),.184,1.84,(.451,.737,1.),55,.31)
        if n==22:
            dust((.55,.31,7.19),(5.52,3.81,4.61),390,(-1.651,-.453,.899),3.413)
        if n in (23,25):
            dust((.731,.427,4.06),(1.952,1.581,.963),166,(.435,-.571,.493),2.9)
            lamp('Facade return',(-1.97,1.623,-3.413),(.103,.148,-4.615),.832,19.6,day,61,.435)
        if n==26:
            lamp('Silk over bicep',(-.776,.713,-2.651),(-.356,.172,-2.16),.413,6.495,day,47,.729)
        if n==27:
            dust((.344,.32,8.471),(7.41,4.663,4.799),265,(1.021,-2.132,.962),5.372)
        if n==28:
            lamp('Rake across back',(-1.448,.794,-3.364),(.328,.266,-2.961),.691,13.7,cream,53,.433)
        if n==29:
            lamp('High pass • silver',(-.741,.676,-2.816),(-.122,.092,-2.348),.564,12.5,cream,52,.871)
        if n==30:
            dust((.49,.56,5.43),(2.971,1.51,2.61),149,(.316,-.041,.133),2.184)
        if n==33:
            lamp('Flute across crown',(-2.72,2.074,-10.61),(.041,.257,-9.761),1.321,31.71,day,44,.52)
        if n in (34,36,37):
            dust((.49,.519,6.743),(4.461,1.791,3.773),107,(.722,-.121,.28),1.817)
        if n in (38,40,42):
            if n==40:lamp('Dust glancing over suit',(.497,.237,-.701),(.039,.082,-.585),.164,.18,day,51,.35)
            else:lamp('Salt and lime',(-1.614,1.443,-3.6),(-.511,.121,-2.821),.667,8.14,day,61,.37)
        if n in (43,44):
            pos=(.661,.522,8.71) if n==43 else (.569,.557,88.1)
            dust(pos,(1.702,1.711,2.371) if n==43 else (9.73,12.14,12.47),263 if n==43 else 541,(1.97,-1.114,-.721),5.82 if n==43 else 22.61)
        if n in (45,46,48):
            dust((.57,.48,7.23 if n==45 else 9.58),(5.27,3.14,5.09),198,(.816,-1.123,-.881),3.373)
        if n==47:
            lamp('Lightning on the hip',(-.661,.02,-1.821),(-.083,-.133,-2.07),.194,1.991,(.197,.727,1.),59,1.15)
        if n in (49,50,51):
            if n==49:lamp('Welcome • floor chase',(2.15,1.649,-7.062),(.41,.181,-6.211),.648,21.83,cream,41,.26)
            if n==50:lamp('Dust • heel strike',(-2.134,-.191,-4.927),(-.09,.041,-4.374),.441,13.18,day,47,.61)
            if n==51:lamp('Line skips',(-.551,.291,-1.59),(.027,-.12,-1.301),.172,1.21,cream,43,.376)
        if n==52:
            dust((.542,.426,26.619),(5.141,7.415,4.279),624,(1.063,-1.261,.816),13.81)
            lamp('Lip of chamber',(-5.97,7.34,-27.64),(.08,3.107,-26.816),2.14,192.6,day,56,.72)
        if n==53:
            lamp('Back of shoulder',(.518,.355,-1.891),(.164,.046,-1.569),.213,.904,cream,43,.47)
        if n==54:
            dust((.54,.574,4.426),(3.1,2.371,2.163),176,(.54,-.16,-.229),1.52,True)
        if n==55:
            lamp('Spill on glove',(-1.92,.657,-6.52),(-.691,.052,-7.169),.499,5.732,sky,41,1.19)
        if n in (56,57,58):
            lamp('Discharge bounced on textile',(-.54,.192,-.713),(-.108,-.06,-1.061),.175,.88 if n==56 else .49,(.172,.713,1.),56,1.161)
        if n in (59,60,61,62):
            depth={59:1.88,60:4.26,61:1.417,62:4.28}[n]
            dust((.516,.421,depth),(depth*.716,depth*.447,depth*.341),163,(.314,-.179,.226),depth*.532)
        if n==63:
            lamp('A thread of tungsten',(.826,.631,-1.824),(.003,-.032,-1.454),.196,1.16,cream,41,.341)
        if n==64:
            lamp('Raised knuckles',(-1.171,.792,-3.714),(-.341,.143,-3.477),.351,3.737,day,64,.342)
        if n==65:
            lamp('Ortho cuff gleam',(-.461,.238,-1.397),(-.154,.143,-1.324),.093,.274,day,41,.36)
            lamp('Stone • lifted grit',(.621,.39,-1.471),(.276,.092,-1.543),.416,.872,cream,53,1.68)
        if n==69:
            lamp('Curtain • reserve',(.814,.414,-4.461),(.156,.103,-4.151),.326,.17,day,68,.435)
    return {'lights':sum(o.type=='LIGHT' for o in col.objects),'solids':sum(o.type=='MESH' for o in col.objects),'extinguished':retired}
