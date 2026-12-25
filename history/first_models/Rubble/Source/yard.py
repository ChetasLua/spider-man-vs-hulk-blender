"""Countershot / daylight coming through the west wall. Absolute scale in metres."""
from atelier import *
from frustum import *
from math import atan,atan2,sqrt,exp
from mathutils import Matrix,Vector,Quaternion,Euler
from pathlib import Path
def group(title,par):
    c=bpy.data.collections.new(title);par.children.link(c);return c
def key(o,path,f):o.keyframe_insert(data_path=path,frame=f)
def native(o,path,keys,step=False,channel=0):
    if not o.animation_data:o.animation_data_create()
    a=o.animation_data
    if a.action is None:a.action=bpy.data.actions.new('Take   /   '+o.name)
    f=a.action.fcurves.new(path,index=channel)
    if not a.action_slot:a.action_slot=a.action.slots[0]
    f.keyframe_points.add(len(keys));f.keyframe_points.foreach_set('co',np.asarray(keys,dtype='f').ravel())
    for q in f.keyframe_points:q.interpolation='CONSTANT' if step else 'LINEAR'
    f.update()
def gate(o,ranges):
    seq=[(ranges[0][0]-1,1.)]
    for a,b in ranges:seq.extend([(a,0.),(b+1,1.)])
    for prop in ('hide_render','hide_viewport'):native(o,prop,seq,True)
def branch(c,label,appear=None):
    if not appear:return group(label,c)
    col=bpy.data.collections.new(label+'   /   model')
    ob=obj(label,None,c);ob.instance_type='COLLECTION';ob.instance_collection=col;ob.empty_display_size=.14
    gate(ob,[ (D[j]['start'],D[j]['end']) for j in appear ])
    return col
def lights(c,title,typ,where,amount,color,rad=1.,target=None):
    lamp=bpy.data.lights.new(title,typ)
    lamp.energy=amount;lamp.color=color
    if typ=='AREA':
        if isinstance(rad,tuple):lamp.shape='RECTANGLE';lamp.size=rad[0];lamp.size_y=rad[1]
        else:lamp.shape='DISK';lamp.size=rad
    elif typ=='POINT':lamp.shadow_soft_size=rad
    elif typ=='SUN':lamp.angle=radians(rad)
    result=obj(title,lamp,c,where)
    if target is not None:result.rotation_euler=(Vector(target)-result.location).to_track_quat('-Z','Y').to_euler()
    return result
def window(s,c,shots):
    cams=[]
    for j in shots:
        q=D[j];a=q['start'];b=q['end'];t=q['track']
        caption={59:'Disarmed',61:'Shelter',62:'Hammer',63:'Pressure',64:'The raised fist',65:'Breath'}[j]
        d=bpy.data.cameras.new(f'{j}   /   '+caption)
        d.clip_start=.017;d.clip_end=280.;d.lens=q['lens'];d.sensor_fit='HORIZONTAL';d.sensor_width=36.
        d.display_size=.154;d.passepartout_alpha=1.
        v=obj(d.name,d,c,q['eye']);v.rotation_mode='QUATERNION'
        Q=Matrix(q['matrix']).to_quaternion()
        for r in t:
            f=r['frame']
            d.lens=q['lens']*r['scale'];d.shift_x=-r['x']/960;d.shift_y=r['y']/960
            v.rotation_quaternion=Q@Quaternion((0,0,1),r['angle']);key(v,'rotation_quaternion',f)
            for prop in ('lens','shift_x','shift_y'):key(d,prop,f)
        focus={59:(.23,0,.72),61:(.311,-.054,.684),62:(-.914,0,1.39),63:(.243,0,.761),64:(.11,-.056,.75),65:(.342,0,.788)}[j]
        dof=d.dof;dof.use_dof=True
        dof.focus_distance=(Vector(focus)-v.location).dot(Q@Vector((0,0,-1)))
        dof.aperture_fstop={59:3.61,61:1.91,62:5.61,63:4.12,64:3.61,65:4.31}[j]
        dof.aperture_blades=8
        mark=s.timeline_markers.new(d.name,frame=a);mark.camera=v;v.hide_set(True)
        cams.append(v)
    s.camera=cams[0]
def surface_mat():
    # Cast limestone. Vertex paint measures the distance to the chipped edges,
    # while the eight-octave aggregate continues over the masked contact patch.
    m,t,out=ntmat('Tuff   /   flaked honey plaster');m.diffuse_color=(.352,.268,.163,1.)
    pos=node(t,'NewGeometry',-1532,260).outputs['Position']
    crust=tex(t,-1295,338,pos,11.,7,.652)
    talc=tex(t,-1283,74,pos,63.,7,.73)
    sand=tex(t,-1296,-256,pos,349.,4,.73)
    dust=tex(t,-1303,-614,pos,1473.,3,.614)
    rim=node(t,'Attribute',-1225,684);rim.attribute_name='erosion'
    sig=mix(t,'MIX',-857,482,.4,crust,talc)
    sig=mix(t,'MIX',-631,442,.294,sig,sand)
    key0=op(t,'MULTIPLY',-795,711,rim.outputs['Fac'],.134)
    weather=op(t,'SUBTRACT',-413,494,sig,key0)
    color=ramp(t,-190,521,[(.197,(.022,.027,.026)),(.272,(.079,.081,.08)),(.338,(.146,.137,.098)),
        (.381,(.137,.152,.16)),(.412,(.179,.184,.161)),(.458,(.204,.165,.113)),(.545,(.327,.239,.148)),
        (.59,(.369,.283,.185)),(.682,(.373,.328,.255)),(.746,(.437,.445,.412))],weather,'EASE')
    damp=mix(t,'MULTIPLY',95,318,.48,color,ramp(t,-346,178,[(.33,.53),(.6,1.21)],dust))
    soft=node(t,'Bump',-868,-194,{'Strength':.61,'Distance':.011,'Height':talc})
    med=node(t,'Bump',-580,-247,{'Strength':.43,'Distance':.00196,'Height':sand,'Normal':soft.outputs[0]})
    fine=node(t,'Bump',-279,-403,{'Strength':.48,'Distance':.00039,'Height':dust,'Normal':med.outputs[0]})
    finish(t,out,node(t,'BsdfPrincipled',360,243,{'Base Color':damp,'Normal':fine.outputs[0],'Roughness':.821}))
    return m
def wiremat():
    m,t,out=ntmat('Wire   /   black iron and ochre');m.diffuse_color=(.197,.102,.033,1.)
    coord=node(t,'NewGeometry',-936,291).outputs[0]
    wear=tex(t,-690,272,coord,35,7,.61);fine=tex(t,-680,-61,coord,244.,5,.65)
    color=ramp(t,-365,381,[(.273,(.022,.029,.031)),(.474,(.104,.074,.05)),(.548,(.247,.108,.049)),(.624,(.376,.159,.062))],wear)
    n=node(t,'Bump',-190,-179,{'Height':fine,'Distance':.0012,'Strength':.43})
    finish(t,out,node(t,'BsdfPrincipled',257,197,{'Base Color':color,'Metallic':.693,'Roughness':.486,'Normal':n.outputs[0]}))
    return m
def glass_mat(label,metallic=False):
    m,t,out=ntmat(label);m.diffuse_color=(.182,.268,.297,1.)
    co=node(t,'NewGeometry',-923,92).outputs[0]
    oxide=tex(t,-675,87,co,9.,6,.63);wear=tex(t,-648,-193,co,270,4,.62)
    n=node(t,'Bump',-219,-181,{'Height':wear,'Distance':.00026,'Strength':.071})
    if metallic:
        rough=ramp(t,-325,294,[(.16,.79),(.36,.24),(.57,.126),(.69,.43)],oxide)
        result=node(t,'BsdfPrincipled',319,148,{'Base Color':(.107,.139,.146,1.),'Metallic':.933,'Roughness':rough,'Normal':n.outputs[0]})
    else:
        result=node(t,'BsdfGlass',91,63,{'Color':(.935,.968,.979,1),'IOR':1.494,'Roughness':.067,'Normal':n.outputs[0]})
        # Single thickness at shallow incidence becomes semi-transparent.
        tran=node(t,'BsdfTransparent',256,-303,{'Color':(.924,.942,.916,1)})
        result=node(t,'MixShader',484,64,{0:.822,1:result.outputs[0],2:tran.outputs[0]})
    finish(t,out,result);return m
def materials():
    global plaster,cement,blocks,mortar,grit,oxide,iron,alloy,silver,bronze,brass,clay,soot,tar,paint,door,void,shard,mirror,glassedge,amber,teal,dawn
    plaster=surface_mat()
    cement=substance('Calcite   /   concrete',(.102,.096,.09),.82,grain=2.,depth=.009,dirt=.817)
    blocks=substance('Pavers   /   ash',(.201,.185,.156),.86,grain=.68,depth=.01,dirt=.671)
    mortar=substance('Mortar   /   surface',(.093,.103,.106),.841,grain=2.84,depth=.009,dirt=.836)
    grit=substance('Burnt aggregate   /   flakes',(.059,.066,.068),.838,grain=1.41,depth=.008,dirt=.981)
    clay=substance('Bricks   /   terra rossa',(.229,.087,.053),.84,grain=1.71,depth=.0065,dirt=.883)
    soot=substance('Char   /   ash grit',(.028,.033,.033),.77,grain=.742,depth=.011,dirt=.837)
    paint=substance('Colonnade   /   eggshell',(.139,.138,.136),.71,grain=.376,depth=.003,dirt=.347)
    door=substance('Panelling   /   fluted',(.061,.059,.053),.734,grain=.327,depth=.003,dirt=.517)
    oxide=wiremat();iron=solid('Iron   /   blued',(.032,.045,.049),.514,.744)
    alloy=solid('Steel   /   anodized',(.141,.162,.164),.407,.833)
    silver=solid('Steel   /   fresh break',(.373,.418,.432),.312,.81)
    bronze=solid('Frame   /   blackened bronze',(.137,.094,.061),.571,.742)
    brass=solid('Frame   /   gilding',(.315,.183,.091),.346,.768)
    tar=solid('Rail   /   inset',(.022,.028,.033),.321,.84)
    void=solid('Occlusion   /   deep',(.009,.012,.011),.845)
    mirror=glass_mat('Mirror   /   hand silvered',True)
    shard=glass_mat('Glass   /   cut edge')
    glassedge=solid('Edge   /   tempered green',(.311,.494,.503),.11,.44)
    amber=glow('Sconce   /   filament',(1.,.386,.107),7.2);teal=glow('Sparks   /   blue',(.154,.891,1.),21.4)
    dawn=glow('Light   /   reflected daylight',(.772,.911,.941),.561)


def cap(c,early=False):
    # Local coordinates in the common rest plane. Keep the load-bearing patch perfectly flat.
    # The corner opens on the first impact; reverse angles use the deeper rear coping.
    n,m=177,133
    x0,x1=-1.138,.787
    ya,yb=-.55,.64
    def width(v):
        if early:return min(.188-.641*abs(v),.176-.61*abs(v))+.0058*sin(v*137.)+.0074*sin(v*53.)
        return .297+.137*v+.0041*sin(47.*v)+.0032*sin(164.*v)
    def point(u,v,h=0.):return tuple(slab(u,v,h))
    g=Batch('Dais   /   slab core',c)
    g.box(point(-.173,.045,-.16),(1.896,1.19,.163),mortar,Matrix(B.tolist()))
    for k in range(31):
        u=U(-.68,.77);v=C([-1,1])*U(.481,.604)
        g.chip(point(u,v,-.133),(U(.071,.23),U(.126,.32),U(.097,.267)),C([cement,grit,blocks,soot]),(R(),R(),R()),7)
    g.finish()
    mass=Batch('Spall   /   chipped rim',c);face=Batch('Dais   /   contact layer',c)
    verts=[];faces=[];edge=[]
    for j in range(m):
        v=ya+(yb-ya)*j/(m-1)
        xhi=width(v)
        for i in range(n):
            u=x0+(xhi-x0)*i/(n-1)
            d=min(xhi-u,v-ya,yb-v,u-x0)
            fall=max(0.,1.-max(0.,d)/.058)**2
            wear=(max(0.,min(1.,(-u-.29)*4.)))**1.3
            eps=-fall*(.025+U(-.017,.017)+.0113*sin(v*85.))
            h=eps + (R()-.62)*wear*.006
            verts.append(point(u,v,h));edge.append(min(1.,fall+.931*wear+.142*R()))
            if i and j:
                k=j*n+i
                faces.extend(((k-n-1,k-n,k),(k-n-1,k,k-1)))
            if fall>.315 and R()<.323:
                sz=U(.003,.024)
                mass.chip(point(u+U(-.009,.022),v,h-U(.003,.022)),(sz*1.38,sz*.94,sz),C([mortar,grit,blocks,cement]),(R(),R(),R()),5)
    order=list(range(n))+list(range(2*n-1,m*n,n))+list(range(n*m-2,(m-1)*n-1,-1))+list(range((m-2)*n,0,-n))
    for idx in order:
        p=Vector(verts[idx])-Vector(N)*U(.097,.135)
        verts.append(tuple(p));edge.append(.947)
    b=m*n
    for ii,i in enumerate(order):
        kk=(ii+1)%len(order)
        faces.append((i,b+ii,b+kk,order[kk]))
    faces.append(tuple(reversed(range(b,b+len(order)))))
    face.mesh(verts,faces,plaster)
    rock=face.finish();data=rock.data.attributes.new('erosion','FLOAT','POINT')
    data.data.foreach_set('value',np.array(edge,'f'))
    mass.finish()
    # Small cut fragments are separate solids; their offsets give real specular parallax.
    dust=Batch('Dais   /   cut glass',c)
    for i in range(22):
        u,v=U(.051,.231),U(-.452,-.156)
        if i<4:u,v=[(.166,-.228),(.123,-.185),(.14,-.341),(.106,-.408)][i]
        if u>width(v)-.017 or (u*u+v*v)<.027:continue
        radius=U(.0032,.0238)
        if i<4:radius=.021
        a=U(0.,pi);shape=I(3,6)
        outline=[]
        for k in range(shape):
            a+=2.*pi/shape
            outline.append((u+cos(a)*radius*U(1.,1.6),v+sin(a)*radius*U(.64,.86)))
        verts=[point(x,y,h) for h in [.0014,.0032] for x,y in outline]
        faces=[tuple(reversed(range(shape))),tuple(range(shape,shape*2))]
        faces+=[(j,(j+1)%shape,shape+(j+1)%shape,shape+j) for j in range(shape)]
        dust.mesh(verts,faces,shard)
    splinters=dust.finish()
    if splinters:splinters.visible_shadow=False
    gran=Batch('Dais   /   granular bedding',c)
    for i in range(1603):
        u,v=U(-1.14,.313),U(-.57,.643)
        border=width(v)-u
        if border<.006 or (border>.04 and -.295<u and -.382<v<.375):continue
        sz=U(.001,.0098) if i>243 else U(.009,.039)
        if abs(v)<.185:sz*=.66
        gran.chip(point(u,v,-.03 if border<.022 else .0),(sz*1.23,sz*.66,sz*.82),C([grit,mortar,blocks,cement]),
                  (R(),R(),R()),5)
    gran.finish()
    if not early:
        # Timber insert catching the top-left of the macro.
        beam=Batch('Dais   /   trim scrap',c,.0036)
        beam.rail(point(-.193,.38,.03),point(.396,.54,.015),.089,.068,cement,.141)
        beam.rail(point(-.193,.361,.068),point(.396,.517,.048),.05,.0094,bronze,.141)
        beam.finish()
    else:
        b=Batch('Dais   /   red brick',c,.011)
        b.box(surface(2814,183,109,.051),(.181,.082,.074),clay,Matrix(B.tolist())@Matrix.Rotation(-.521,3,'Z'))
        b.finish()
        # Loosened pebbles, disturbed by the impact.
        for i in range(54):
            u,v=U(-.659,-.411),U(-.211,.279)
            d=U(.016,.069)
            part=Batch('Aggregate   /   %03d'%i,c)
            part.chip((0,0,0),(d,d*.872,d*.771),C([cement,grit,blocks,mortar]),None,I(5,8))
            item=part.finish()
            vel=Vector((U(-.79,.044),(-1 if v<0 else 1)*U(.19,1.18),U(.7,2.15)))
            onset=2809+I(0,4)
            for f in [2805,onset,onset+4,onset+7,onset+10,2828]:
                dt=max(0.,f-onset)/23.976
                h=max(.0,vel.z*dt-4.903*dt*dt)
                item.location=slab(u+vel.x*dt,v+vel.y*dt,h+d*.343)
                item.rotation_euler=(i*.261+.763*dt,i*.036+4.646*dt,i+dt*2.6)
                key(item,'location',f);key(item,'rotation_euler',f)
def arch(c):
    floor=Batch('Penthouse   /   flooring',c)
    floor.box((.0,2.1,-.192),(9.55,12.63,.218),soot)
    for i in range(-5,9):
        for j in range(-6,13):
            x,y=.754*i,.69*j
            if x< -2.98 and R()<.208:continue
            floor.box((x,y,-.043),(.75,.686,.085),C([grit,cement,mortar,grit]))
    floor.finish()
    doors=Batch('Penthouse   /   panels and doors',c,.005)
    roof=Batch('Penthouse   /   coffered ceiling',c)
    frame=Batch('Penthouse   /   piers',c,.006)
    # Recessed bays, arranged for the near-level view back along the hall.
    for j in range(-2,6):
        x=j*1.477
        doors.box((x,7.92,1.711),(1.479,.215,3.433),door)
        doors.box((x,7.782,1.644),(1.21,.06,2.46),soot)
        for i in range(13):
            doors.box((x-.571+.097*i,7.727,1.64),(.078,.08,2.43),door)
        for x0 in (x-.654,x+.654):doors.box((x0,7.706,1.695),(.099,.136,3.417),paint)
        for h in (.153,3.03,3.124,3.287):doors.box((x,7.661,h),(1.449,.201,.087),door)
    for cx,cy in [(-1.91,3.214),(-1.652,6.71),(1.397,4.121),(4.32,4.37),(4.21,1.003),(3.56,-2.461)]:
        frame.box((cx,cy,1.72),(.631,.636,3.47),door)
        for sign in (-1,1):
            for i in range(9):
                dim=(.046,.111,3.382);a=-.281+i*.07
                frame.box((cx+a,cy+sign*.327,1.72),dim,paint)
                frame.box((cx+sign*.327,cy+a,1.72),(dim[1],dim[0],dim[2]),paint)
        for h,d,w in [(.130,.249,.77),(.299,.089,.721),(3.21,.171,.764),(3.386,.144,.826)]:
            frame.box((cx,cy,h),(w,w,d),door)
    roof.box((2.11,2.4,3.609),(12.5,12.34,.23),soot)
    for i in range(-3,9):
        for j in range(-4,8):
            x,y=i*1.14,j*1.145
            roof.box((x,y,3.44),(1.14,.162,.165),door)
            roof.box((x-.57,y,3.43),(.153,1.145,.155),door)
            roof.box((x,y+.5,3.341),(1.011,.082,.042),paint)
            roof.box((x,y-.5,3.341),(1.011,.082,.042),paint)
    doors.box((5.016,1.158,1.75),(.162,13.805,3.58),door)
    for j in range(9):
        doors.box((4.922,-3.86+j*1.36,1.65),(.184,.098,3.418),paint)
    doors.finish();roof.finish();frame.finish()
    practical=Batch('Penthouse   /   sconce caps',c)
    for i,(x,y,z) in enumerate([(2.435,3.38,1.183),(4.719,2.223,1.878),(1.921,7.298,1.764),(-2.61,5.21,2.138)]):
        practical.box((x,y+.078,z+.18),(.236,.106,.543),bronze)
        practical.pole((x,y-.018,z),(x,y-.104,z+.221),.038,.133,amber,12)
        practical.pole((x,y-.104,z+.215),(x,y-.111,z+.282),.138,.154,iron,12)
        lights(c,'Wall   /   practical %d'%i,'POINT',(x,y-.241,z+.247),11.67,(1.,.414,.209),.178)
    practical.finish()


def sky_material():
    m,t,out=ntmat('Low cloud   /   haze')
    coord=node(t,'TexCoord',-1120,160).outputs['Generated']
    sep=node(t,'SeparateXYZ',-880,453,{0:coord})
    vec=node(t,'VectorMath',-893,-40);vec.operation='MULTIPLY';t.links.new(coord,vec.inputs[0]);vec.inputs[1].default_value=(5.26,1.,22.)
    noise=tex(t,-656,-96,vec.outputs[0],1.14,7,.57)
    var=op(t,'MULTIPLY',-450,-67,op(t,'SUBTRACT',-650,-370,noise,.5),.089)
    alt=op(t,'ADD',-232,158,sep.outputs[2],var)
    hue=ramp(t,60,366,[(.0,(.68,1.19,1.41)),(.42,(.72,1.06,1.26)),(.443,(1.88,1.91,1.26)),(.458,(1.66,1.872,1.29)),(.482,(.655,1.24,1.269)),(.546,(1.31,1.77,1.394)),(.611,(.30,.697,.771)),(.69,(.33,.706,.786)),(.816,(.307,.543,.67)),(1.,(.267,.523,.683))],alt,'EASE')
    detail=tex(t,-425,-613,vec.outputs[0],7.34,6,.73)
    detail=op(t,'MULTIPLY',-199,-501,detail,.467)
    hue=mix(t,'MULTIPLY',90,-93,1.,hue,op(t,'ADD',-55,-526,detail,.748))
    strip=ramp(t,-202,-261,[(.1,(.584,1.,1.17)),(.425,(.721,1.17,1.12)),(.44,(.325,.793,1.07)),(.4465,(.389,.935,1.26)),(.448,(.604,.993,1.15))],sep.outputs[2])
    shore=op(t,'LESS_THAN',94,-209,sep.outputs[2],.4484)
    hue=mix(t,'MIX',344,225,shore,hue,strip)
    finish(t,out,node(t,'Emission',547,122,{0:hue,1:.96}))
    m.cycles.emission_sampling='NONE';return m

def town_mat():
    m,t,out=ntmat('City   /   gridded windows')
    pos=node(t,'NewGeometry',-1400,117)
    separate=node(t,'SeparateXYZ',-1160,470,{0:pos.outputs[0]})
    i=op(t,'ADD',-960,490,separate.outputs[0],separate.outputs[1])
    def bands(x,y,v,f,width):
        frac=op(t,'FRACT',x+190,y,op(t,'MULTIPLY',x,y,v,f))
        return op(t,'LESS_THAN',x+390,y,frac,width)
    on=op(t,'MULTIPLY',-330,354,bands(-870,560,i,9.7,.69),bands(-870,400,separate.outputs[2],7.31,.74))
    normal=node(t,'SeparateXYZ',-1170,-50,{0:pos.outputs['True Normal']})
    intensity=op(t,'MULTIPLY',-661,-100,normal.outputs[1],.12)
    texa=tex(t,-902,117,pos.outputs[0],5.2,3,.75)
    # Stable noise per city facade via vertex color, procedural illuminated floors.
    tint=node(t,'VertexColor',-549,-344);tint.layer_name='Masonry'
    var=op(t,'ADD',-324,-60,op(t,'MULTIPLY',-514,62,texa,.61),intensity)
    a=op(t,'ADD',-143,-63,var,.88)
    amplitude=op(t,'SUBTRACT',47,-22,a,op(t,'MULTIPLY',-127,337,on,.469))
    wall=mix(t,'MULTIPLY',219,219,1.,tint.outputs['Color'],op(t,'MULTIPLY',.4,-260,amplitude,.464))
    finish(t,out,node(t,'Emission',466,165,{0:wall,1:1.}))
    m.cycles.emission_sampling='NONE';return m

def island(c):
    weather=Batch('The island   /   a clearing front',c)
    weather.box(world(2933,480.,-10.,146.),(.142,294.,206.74),sky_material())
    o=weather.finish();o.visible_shadow=False;o.visible_diffuse=False
    m=town_mat()
    for j,(y1,y2,step,d,fade) in enumerate([(89,108,3.11,126.,.858),(111,161,6.39,102.,.778),(147,225,8.65,89.,.68),(195,301,10.41,73.,.43),(278,375,15.81,55.,.34)]):
        fac=37.*960/36
        colors=[];b=Batch('The island   /   bank %02d'%j,c)
        for row in range(5):
            x=-288.
            while x<1237:
                w=U(.58,1.49)*step
                h=U(y1-5.,y2)+4.73*(2-row)
                if R()<.074:h-=U(1.4,3.6)*w
                dist=d+row*4.317+U(-1.2,1.2)
                p=Vector(world(2933,x,h,dist));width=dist*w/fac
                tall=dist*(y2+64.-h)/fac
                start=len(b.v)
                b.box(p-Vector((0.,0.,tall*.5)),(width*U(.61,1.38),width,tall),m)
                if R()<.51:b.box(p+Vector((0,0,.215*width)),(.631*width,.752*width,.566*width),m)
                if R()<.21:b.pole(p,p+Vector((0,0,width*U(.63,1.817))),.021*width,.011*width,m,6)
                pigment=C([(.39,.544,.571),(.637,.734,.731),(1.17,1.116,.917),(.916,1.042,1.169),(.294,.56,.91),(.781,.906,.991)])
                tint=[(a*fade+b1*(1.-fade))*U(.915,1.12) for a,b1 in zip((1.63,1.882,1.641),pigment)]
                if R()<.168:tint=[v*.609 for v in tint]
                colors.extend([(*tint,1.)]*(len(b.v)-start))
                x+=w*U(1.02,1.218)
        o=b.finish()
        co=o.data.color_attributes.new(name='Masonry',type='FLOAT_COLOR',domain='POINT')
        co.data.foreach_set('color',np.asarray(colors,'f').ravel())
        o.visible_shadow=False;o.visible_diffuse=False


def gilded(c,bl,br,tl,tr,flip=1.):
    # Continuous inset, cast bead chain, broken black-silver backing and shattered mirror.
    bl,br,tl,tr=map(Vector,(bl,br,tl,tr))
    top=(tr-tl).normalized();up=(tl-bl).normalized()
    face=top.cross(up).normalized()*flip
    s=Batch('Looking glass   /   milled trim',c,.00057)
    buttons=Batch('Looking glass   /   beadwork',c)
    glass=Batch('Looking glass   /   planes',c)
    def uv(x,y,d=0.):
        return bl.lerp(br,x).lerp(tl.lerp(tr,x),y)+face*d
    for a,b,ortho,full in [(tl,tr,up,True),(bl,br,-up,True),(bl,tl,-top,False),(br,tr,top,False)]:
        s.rail(a,b,.047,.048,bronze)
        s.rail(a+face*.029,b+face*.029,.034,.015,tar)
        for sign in (-1,1):
            u=ortho*(.018*sign)+face*.033
            s.rail(a+u,b+u,.0046,.0067,brass)
            u=ortho*(.026*sign)+face*.024
            s.rail(a+u,b+u,.0047,.007,alloy)
        n=max(3,round((a-b).length/.024))
        for j in range(n):
            p=a.lerp(b,(j+.5)/n)
            buttons.pole(p+face*.031,p+face*.041,.0098,.007,brass if R()<.77 else bronze,10)
            buttons.pole(p+face*.041,p+face*.043,.0067,.003,alloy,8)
    # Breaks radiate outward in independently oriented, reflective facets.
    def tile(vertices,mat,off=0.,thick=.007):
        n=len(vertices)
        v=[uv(x,y,off) for x,y in vertices]+[uv(x,y,off-thick) for x,y in vertices]
        faces=[tuple(range(n)),tuple(reversed(range(n,n+n)))]
        faces.extend((i,i+n,n+(i+1)%n,(i+1)%n) for i in range(n))
        glass.mesh(v,faces,mat)
    tile([(0,0),(1,0),(1,1),(0,1)],iron,-.023)
    origin=(.291,.721)
    corners=[(0.,0.),(.184,0.),(.313,0.),(.47,0.),(.79,0.),(1.,0.),(1.,.336),(1.,.7),(1.,1.),(.617,1.),(.389,1.),(.323,1.),(.2,1.),(0.,1.),(0.,.56),(0.,.32)]
    inner=[(.318+.031*cos(i/len(corners)*2*pi),.698+.068*sin(i/len(corners)*2*pi)) for i in range(len(corners))]
    junctions=[]
    for x,y in corners:
        w=U(.215,.402)
        junctions.append((x*w+origin[0]*(1.-w)+U(-.021,.021),y*w+origin[1]*(1.-w)+U(-.062,.062)))
    for i,v in enumerate(corners):
        j=(i+1)%len(corners);u=corners[j];mid=junctions[i];adj=junctions[j]
        a=[v,u,adj,mid]
        if i not in [2,3,8]:tile(a,mirror,U(-.0029,.003))
        if i%6:tile([origin,mid,adj],mirror,U(-.008,.003))
        for p,q in [(v,mid),(mid,origin),(mid,adj)]:
            if R()>.17:glass.pole(uv(*p,.004),uv(*q,.004),U(.0001,.0008),U(.0002,.0009),glassedge,4)
    # A dark backing, broken silver chips and fractured daylight glimpses.
    for x,y,w,h in [(.204,.061,.094,.283),(.812,.21,.03,.37),(.412,.126,.119,.176)]:
        tile([(x,y),(x+w,y+.037),(x+w*1.18,y+h),(x+w*.334,y+h)],dawn,-.012)
    for k in range(18):
        p=(origin[0]+U(-.093,.086),origin[1]+U(-.274,.205));q=uv(*p,U(.003,.016))
        glass.chip(q,(U(.011,.052),.004,U(.002,.041)),C([mirror,glassedge,shard]),(R(),R(),R()),4)
    s.finish();buttons.finish();glass.finish()
def broken_mirror(c,j):
    supports=Batch('Rail   /   trapped glazing',c,.0011)
    if j==64:
        gilded(c,(.391,.605,.735),(.941,-.542,.965),(.452,.596,1.127),(1.047,-.572,1.317))
        for a,b,r,m in [((.35,.56,1.1),(.807,-.616,1.12),.026,iron),
                        ((.807,-.616,1.12),(.754,-.636,.395),.044,iron),
                        ((.897,-.694,.23),(.983,-.633,1.513),.051,alloy),
                        ((.793,-.527,1.392),(1.966,-.538,1.261),.057,tar),
                        ((.571,-.344,.531),(.347,.36,1.04),.014,oxide)]:
            supports.rail(a,b,r,r,m)
        supports.rail((.991,-.663,.901),(.942,-.649,1.514),.012,.018,silver)
    elif j==62:
        for y in (-.551,-.182,.496,.644):
            supports.rail((.91,y,.317),(.827,y,.942),.033,.035,iron)
        supports.rail((.816,-.559,.989),(.821,.643,.923),.036,.051,tar)
        supports.rail((.822,-.517,.934),(.81,.632,.97),.031,.041,alloy)
        for edge in [(-.341,.83,.773),(-.122,.862,.677),(.1,.787,.745)]:
            y,x,z=edge
            poly=[(x,y-.094,.565),(x-.009,y+.029,.567),(x-.004,y+.082,z+.034),(x-.01,y+.071,z+.088),(x-.003,y-.081,z+.105)]
            supports.mesh(poly,[(0,1,2,3,4)],shard)
    elif j==59:
        def pt(x,y,z):return world(2814,x*960/920,y*960/920,z)
        # Laid face-up against the raised edge; the outer strut crosses the visible cracked pane.
        gilded(c,pt(334,246,2.21),pt(889,516,2.026),pt(557,-17,2.118),pt(1062,234,1.963))
        supports.rail(pt(971,-16,2.067),pt(741,326,1.984),.029,.024,alloy)
        supports.rail(pt(943,158,1.981),pt(726,471,1.961),.023,.017,iron)
        for a in [.15,.27,.68,.848]:
            p=pt(589+a*312,93+a*172,2.018)
            lights(c,'Mirror   /   arc fragment','POINT',p,.39,(.11,.671,.958),.094)
    supports.finish()
def spoil(c,early=False):
    base=Batch('Debris   /   step cuts',c)
    mottled=Batch('Debris   /   roof fall',c)
    pebbles=Batch('Debris   /   dry gravel',c)
    ironwork=Batch('Debris   /   scraps of angle iron',c)
    def berm(x,y):
        if x<-.59 and -1.14<y<1.14:return 0.
        return max(.0,.024+.397*exp(-((x-.943)/.689)**2)*exp(-((y+.802)/.813)**2)
            +.29*exp(-((x+.42)/1.77)**2-((y-2.038)/.621)**2)
            +.362*exp(-((x+3.13)/1.31)**2-((abs(y)-2.15)/1.15)**2)
            +.069*sin(y*4.3+x*2.1)*cos(x*5.6-y*3.6))
    def clearance(x,y):
        return (x>-.719 and x<1.19 and abs(y)<.67 or -2.521<x<-.55 and abs(y)<1.23 or
               .69<x<4.79 and abs(y)<.784 or -.47<x<.383 and -4.<y<-.661)
    for k in range(1681):
        x,y=U(-3.877,3.216),U(-2.14,3.211)
        if clearance(x,y):continue
        z=berm(x,y);size=(.044+.402*z+R()*.153)*U(.52,1.764)
        if y<-.697 and x<.442:size*=.521
        if k%7==2 and abs(y)>1.13:
            base.box((x,y,z*.82),(1.728*size,.674*size,size*.631),C([cement,grit,soot,clay]),(U(-.36,.36),U(-.43,.43),U(-1.571,1.57)))
        else:
            mottled.chip((x,y,z*U(.031,1.117)),(size,U(.42,1.43)*size,U(.56,1.43)*size),C([mortar,cement,grit,blocks,soot]),(R(),R(),R()),I(4,8))
    for i in range(6049):
        x,y=U(-3.961,3.16),U(-1.99,3.033)
        z=berm(x,y)
        if clearance(x,y):
            if R()<.89:continue
            z=.001
        w=U(.007,.057)*(1.+z*1.72)
        pebbles.chip((x,y,z*U(.43,1.417)+w*.128),(w,w*U(.57,1.49),w*.581),C([soot,grit,cement,mortar]),(R(),R(),R()),5)
    for x,y,k,w,h,rot in [(-3.,-2.31,.42,.73,.681,.281),(-3.14,2.21,.215,.842,.49,-.105),(.816,-.713,.517,.326,.502,-.314),
                              (.647,-.827,.373,.472,.374,.357),(1.091,-.916,.611,.472,.766,-.775),(.54,-.643,.327,.219,.71,.184)]:
        if early and x>.548 and y<-.55:k*=.33;w*=.53;h*=.38
        base.box((x,y,k),(w,w*.91,h),C([cement,grit,mortar]),(U(-.38,.52),rot,U(-.6,.6)))
        for i in range(18):
            d=w*U(.06,.47)
            mottled.chip((x+U(-.55,.55)*w,y+U(-.52,.52)*w,k+h*U(.32,.446)),(d,d*.78,d*.46),C([grit,cement,soot]),(R(),R(),R()),5)
    for k in range(13 if early else 39):
        p=Vector((U(.696,1.246),U(-1.18,-.654),U(.016,.219 if early else .571)))
        q=p+Vector((U(-.477,.599),U(-.08,.277),U(.243,.757)))
        if k%3==0:ironwork.rail(p,q,.037,.045,C([alloy,iron,oxide]))
        else:
            r=p.lerp(q,.511)+Vector((U(-.136,.136),U(-.185,.185),U(.014,.136)))
            end=q+Vector((U(-.133,.141),U(-.064,.083),U(-.148,.024)))
            cable('Armature   /   tie %02d'%k,[p,r,q,end],U(.002,.0053),oxide,c)
    for g in [mottled,pebbles,base,ironwork]:g.finish()
    # Cracked silhouettes and chips sit independently over the larger planes.
    for ob in [mottled.ob,base.ob]:
        edge=ob.modifiers.new('Rounded breaks','BEVEL');edge.width=.0037;edge.segments=1;edge.limit_method='ANGLE';edge.angle_limit=.612
    rubble=Batch('Debris   /   crushed layer',c)
    for k in range(5142):
        x,y=U(-3.77,2.739),U(-1.224,2.935)
        if clearance(x,y):continue
        z=berm(x,y);w=U(.009,.059)*(1.+z*.883)
        rubble.chip((x,y,z*U(.971,1.61)+w*.416),(w*1.268,w*.898,w*.674),C([soot,grit,mortar,cement,blocks]),(R(),R(),R()),5)
    rubble.finish()


def hang(c):
    # Low, blue-green bounce in the hall. The strongest source is the opening due west.
    lights(c,'Rake   /   west sun','AREA',(-5.673,-1.277,3.861),411.,(.99,.941,.809),(4.691,3.06),(.117,.071,.64))
    lights(c,'Back   /   sky','AREA',(-1.811,2.181,2.66),193.,(.617,.863,1.),(2.86,2.19),(-.38,0,.86))
    lights(c,'Cut   /   overhead','AREA',(.384,1.296,3.021),47.,(.718,.894,1.),(2.13,1.111),(.421,0,.511))
    lights(c,'Bounce   /   aperture','AREA',(-.13,-3.07,1.624),14.,(.508,.738,.935),(4.16,1.5),(.121,.1,.731))
    lights(c,'Return   /   west','AREA',(3.366,.686,2.308),23.,(.382,.743,.917),2.8,(-1.257,.041,1.592))
    lights(c,'Skylight   /   cracked trim','AREA',(1.963,2.338,2.872),36.,(.614,.835,.973),(.385,1.65),(.758,-.122,.937))
def mist(c):
    # Two finite scatter volumes. Leave the socket and the rim out of dense dust.
    m,t,out=ntmat('Air   /   in suspension')
    co=node(t,'TexCoord',-929,266).outputs['Generated']
    noise=tex(t,-651,147,co,3.6,6,.72)
    thick=op(t,'MULTIPLY',-414,219,noise,.099)
    fog=node(t,'VolumeScatter',47,224,{'Density':thick,'Anisotropy':.233,'Color':(.481,.685,.721,1)})
    t.links.new(fog.outputs[0],out.inputs['Volume'])
    a=Batch('Volume   /   dust',c)
    a.box((-.553,3.61,1.764),(9.,5.053,3.543),m)
    a.box((-3.152,-.313,1.57),(2.451,2.792,3.16),m)
    b=a.finish();b.display_type='WIRE';b.hide_select=True
def visibility_gate(scene,shots,early,fx=True):
    frame_band=group('00   /   Camera marks',scene.collection)
    window(scene,frame_band,shots)
    m=group('Rubble   /   Aftershock' if early else 'Rubble   /   Hold',scene.collection)
    cap(branch(m,'01   /   Slab · fracture',[59]) if early else group('01   /   Slab',m),early)
    if early:cap(branch(m,'01   /   Slab · turn',[61]),False)
    arch(group('02   /   The south hall',m))
    spoil(group('03   /   Wreckage',m),early)
    if not early:island(group('04   /   The west opening',m))
    for j in shots:
        if j in (59,62,64):broken_mirror(branch(m,f'05   /   Looking glass {j}',[j]),j)
    glights=group('06   /   Window light',m)
    hang(glights);custom_light(glights,early)
    if not early:waterfront(group('04   /   Hudson',m))
    if fx:mist(group('07   /   Dust',m))
    return m


def custom_light(c,early):
    def value(lamp,table):
        active=[59,61] if early else [62,63,64,65]
        native(lamp.data,'energy',[(D[j]['start'],table[j]) for j in active],True)
    sun={'Rake':(99.,578.,161.,7.,282.,8.),'Back':(148.,271.,74.,69.,217.,54.),
        'Cut':(7.,29.,5.,2.,47.,3.),'Bounce':(4.,18.,7.,1.,24.,1.),
        'Return':(13.,15.,2.,14.,36.,14.),'Skylight':(13.,13.,7.,4.,36.,4.)}
    for o in c.objects:
        role=o.name.split(' ')[0]
        if o.type!='LIGHT' or role not in sun:continue
        if early and role in ('Bounce','Return','Cut'):
            normal=sun[role][1];fall=.363*normal
            native(o.data,'energy',[(2806,sun[role][0]),(2848,sun[role][0]),(2849,normal),(2882,normal),(2885,fall),(2895,fall),(2899,normal),(2904,fall),(2918,fall)],False)
        else:value(o,dict(zip([59,61,62,63,64,65],sun[role])))
    if early:
        v=lights(c,'59   /   warm skylight','AREA',(-.963,1.15,2.184),42.,(.861,.959,1.),(.876,.942),(.152,.207,.913))
        value(v,{59:19.,61:0.})
        v=lights(c,'61   /   bounce to visor','AREA',(.089,-.927,.974),18.,(.438,.862,1.),(1.342,.961),(.119,.0,.673))
        native(v.data,'energy',[(2806,0.),(2848,0.),(2849,6.36),(2880,6.36),(2885,2.31),(2896,2.31),(2899,6.16),(2904,2.21),(2918,1.87)])
        v=lights(c,'61   /   silk rake','AREA',(-1.803,.016,.693),13.,(.433,.752,1.),(.647,.718),(-.403,.035,.387))
        native(v.data,'energy',[(2806,0.),(2848,0.),(2849,16.94),(2880,16.942),(2886,13.64),(2903,14.721),(2918,15.16)])
        v=lights(c,'61   /   shoulder edge','AREA',(-1.28,.271,1.347),24.,(.552,.825,.979),(.433,.924),(-.03,.0,.648))
        native(v.data,'energy',[(2806,0.),(2848,0.),(2849,48.39),(2877,48.39),(2884,19.22),(2897,16.68),(2899,28.38),(2904,16.911),(2918,14.128)])
        return
    v=lights(c,'Looking glass   /   edge','AREA',(.912,.618,2.201),28.,(.886,.994,1.),(.412,1.037),(.317,-.074,.698))
    value(v,{62:1.14,63:40.38,64:12.41,65:49.86})
    v=lights(c,'Hold   /   knuckle','AREA',(.69,-.25,1.387),27.,(.557,.812,.987),(.362,.461),(.168,.094,.717))
    value(v,{62:0.,63:7.841,64:0.,65:8.11})
    v=lights(c,'Pressure   /   hair edge','AREA',(-.671,1.399,2.632),22.,(.536,.833,.981),(.571,1.23),(-.318,.015,1.215))
    value(v,{62:19.,63:0.,64:82.481,65:0.})
    v=lights(c,'Cheek   /   reflected sky','AREA',(.627,-1.322,2.317),22.,(.532,.848,.947),(.851,1.12),(-.527,.011,1.184))
    value(v,{62:0.,63:0.,64:37.,65:0.})
    # Negative fill for the near side of the armature, outside the macro aperture.
    blocker=Batch('Lighting   /   flag',c);blocker.box((-1.261,-.608,1.271),(.225,1.006,1.852),void)
    o=blocker.finish();o.visible_camera=False;o.display_type='WIRE';gate(o,[(2955,3012),(3060,3131)])
def waterfront(c):
    # Close blocks show setbacks, street gaps, alternating fenestration and stepped roofs.
    rng=np.random.default_rng(9353)
    def U(a,b):return rng.uniform(a,b)
    swatch=[glow('City   /   block %02d'%i,m) for i,m in enumerate([
        (.421,.571,.618),(.599,.767,.827),(.492,.592,.607),(.841,.861,.764),(.727,.769,.751),(.477,.525,.524),
        (.539,.704,.721),(.718,.694,.644),(.918,1.046,1.089),(.824,.926,.897),(.919,.869,.817),(.861,.956,.981),
        (.595,.648,.655),(.382,.492,.566),(.421,.496,.539),(.718,.849,.958)])]
    for j,(y,d,w,step) in enumerate([(132,81.,6.,27.),(149,76.,11.,51.),(189,62.,16.,74.),(236,47.,18.,83.)]):
        b=Batch('West side   /   district %d'%j,c)
        x=-88.
        while x<=1082.:
            span=U(w*.47,w*1.53);depth=d+U(-1.,1.)
            top=y+U(-step*.412,step*.523)
            if U(0.,1.)<.088:top-=span*U(1.,2.736)
            p=Vector(world(2933,x,top,depth))
            m=swatch[int(U(1.,12.))];width=span*depth/(37.*960/36.);h=depth*206./986.67;u=width*U(.846,1.137)
            b.box(p-Vector((0.,0.,.5*h)),(u,width,h),m)
            b.box(p+Vector((0.,0.,.041*width)),(u*1.06,width*1.043,.115*width),swatch[int(U(8.,13.))])
            for i in range(2):
                q=p+Vector((U(-.24,.29)*width,U(-.32,.32)*width,U(.096,.152)*width))
                b.box(q,(width*.24,width*.321,width*.121),swatch[int(U(3.,11.))])
            if U(0,1)<.22:
                b.pole(p,p+Vector((0.,0.,width*U(.31,.88))),.022*width,.0071*width,swatch[5],6)
            col=swatch[int(U(.0,8.))]
            for k2 in range(20):
                if U(0,1)<.062:continue
                v=p+Vector((u*.502,0.,width*(-.193-.199*k2)))
                b.box(v,(u*.031,width*.878,width*.098),col)
            for sign in (-1,1):
                v=p+Vector((u*.526,width*.313*sign,-1.942*width))
                b.box(v,(u*.018,width*.063,width*4.),m)
            x+=span*U(1.009,1.364)
        o=b.finish();o.visible_shadow=False;o.visible_diffuse=False

