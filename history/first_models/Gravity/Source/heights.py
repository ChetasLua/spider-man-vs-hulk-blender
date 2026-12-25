"""Architectural sets for the aerial unit, built in metres. Entirely mesh or native procedural weather."""
from atelier import *
from flight import col,gate,shoot,key,unproject,wpoint,ranges,track,interp,nshot
from math import sqrt,exp
import numpy as np

def materials():
    global concrete,precast,sandstone,basalt,sill,alum,erosion,trim,glass,accent,rod,night,roof,brick,tree,road,line,skyline,roadcar,coolsteel
    concrete=substance('Piers    •    cement',(.199,.211,.205),.76,grain=.37,depth=.021,dirt=.79)
    precast=substance('Panels    •    lightly dressed',(.304,.302,.267),.72,grain=.54,depth=.0085,dirt=.71)
    sandstone=substance('Spalled beds    •    limestone',(.435,.396,.339),.82,grain=.67,depth=.018,dirt=.71)
    basalt=substance('Sooted concrete',(.06,.071,.074),.83,grain=.3,depth=.024,dirt=.89)
    erosion=substance('Grouted rim',(.123,.14,.128),.86,grain=1.2,depth=.024,dirt=.73)
    sill=solid('Weathered silver',(.227,.252,.235),.49,.74)
    rod=solid('Eroded rebar',(.044,.035,.029),.64,.58)
    trim=solid('Shadow line',(.013,.019,.021),.56,.19)
    alum=solid('Anodized mullions',(.124,.16,.152),.29,.82)
    coolsteel=solid('Rolled seam',(.097,.112,.14),.36,.75)
    night=solid('Dark void',(.014,.022,.026),.81,.0)
    glass=[solid('Slate glazing • %02d'%i,v,.152+.018*i,.36) for i,v in enumerate([(.009,.028,.034),(.016,.035,.044),(.054,.093,.132),(.056,.113,.14),(.111,.197,.203),(.126,.154,.174)])]
    accent=[glow('Interior • %02d'%i,c,k) for i,(c,k) in enumerate([((1.,.521,.28),1.24),((.48,.71,1.),.83),((1.,.56,.41),.71),((.29,.81,1.),1.42)])]
    roof=[solid('Rooftop • %02d'%i,c,.77) for i,c in enumerate([(.26,.274,.267),(.18,.203,.198),(.115,.14,.132),(.334,.354,.341),(.073,.087,.098),(.17,.163,.151)])]
    brick=solid('Brickwork',(.224,.138,.113))
    tree=[solid('Canopy • %02d'%i,c,.87) for i,c in enumerate([(.082,.12,.066),(.216,.147,.058),(.123,.143,.077),(.25,.128,.054),(.083,.094,.048)])]
    road=substance('Asphalt',(.059,.067,.071),.92,grain=.03,depth=.03,dirt=.89)
    line=solid('Road markings',(.412,.443,.41),.89)
    roadcar=[solid('Traffic • %d'%i,c,.45,.24) for i,c in enumerate([(.804,.807,.688),(.396,.044,.023),(.952,.44,.067),(.223,.267,.293),(.021,.054,.072)])]
    skyline=[glow('Skyline    •    %d'%i,c) for i,c in enumerate([(.349,.466,.544),(.418,.508,.561),(.274,.377,.446),(.226,.333,.411),(.51,.587,.596),(.561,.556,.489),(.336,.421,.493)])]
def world(s):
    s.world=bpy.data.worlds.new('After rain   /   daylight shafts');s.world.use_nodes=True
    t=s.world.node_tree;t.nodes.clear()
    coord=node(t,'TexCoord',-1260,190).outputs['Generated']
    ray=node(t,'SeparateXYZ',-1010,540,{0:coord})
    altitude=op(t,'MULTIPLY',-823,377,ray.outputs['Z'],-.62)
    alt=op(t,'ADD',-661,400,altitude,.25)
    sky=ramp(t,-448,474,[(0.,(.31,.49,.652)),(.221,(1.21,1.52,1.41)),(.264,(1.69,1.76,1.47)),(.33,(.991,1.42,1.48)),(.42,(.468,.734,.914)),(.655,(.327,.633,.775)),(.998,(.243,.487,.718))],alt,'EASE')
    flow=node(t,'VectorMath',-1070,90);flow.operation='MULTIPLY';flow.inputs[1].default_value=(1.6,1.3,4.1);t.links.new(coord,flow.inputs[0])
    haze=tex(t,-850,62,flow.outputs[0],3.24,8,.61)
    rain=ramp(t,-610,12,[(.27,(.096,.174,.201)),(.425,(.33,.475,.53)),(.563,(1.18,1.18,1.142)),(.75,(1.7,1.61,1.514))],haze,'EASE')
    picture=mix(t,'MULTIPLY',-121,285,.92,sky,rain)
    path=node(t,'LightPath',-214,-72)
    power=op(t,'ADD',278,-21,op(t,'MULTIPLY',70,-32,path.outputs['Is Camera Ray'],.748),.336)
    bg=node(t,'Background',472,341,{0:picture,1:power})
    out=t.nodes.new('ShaderNodeOutputWorld');out.location=(704,341);t.links.new(bg.outputs[0],out.inputs[0])
def light(col,n,type,loc,watts,rgb,size=.26,aim=None):
    d=bpy.data.lights.new(n,type);d.energy=watts;d.color=rgb;b=obj(n,d,col,loc)
    if type=='SUN':d.angle=radians(size)
    elif type=='AREA':d.size=size;d.shape='DISK'
    else:d.shadow_soft_size=size
    if aim:b.rotation_euler=(Vector(aim)-b.location).to_track_quat('-Z','Y').to_euler()
    return b
def location(n,master):
    c=bpy.data.collections.new(f'{n}    /    Architecture')
    ctrl=obj(f'{n}    /    Stage instance',None,master);ctrl.instance_type='COLLECTION';ctrl.instance_collection=c;ctrl.empty_display_size=.62
    gate(ctrl,*ranges[n])
    return c
def wall(c,title,loc,angle,rows,cols,fracture=None,theme=False,detail=True):
    # Each window is recessed; split panels and firebreaks cast actual contact shadow.
    walls=Batch(title+'   /   facing stone',c)
    shade=Batch(title+'   /   deep reveals',c)
    trimwork=Batch(title+'   /   glazing bars',c)
    glasswork=Batch(title+'   /   curtain wall',c)
    rubble=Batch(title+'   /   crumbled edge',c)
    width=2.69 if not theme else 1.86;height=3.47
    w=len(cols)*width;cx=width*(min(cols)+max(cols))/2
    def cut(x,z):
        if not fracture:return False
        u,v,a,b=fracture
        return ((x-u)/a)**2+((z-v)/b)**2<1.
    for row in rows:
        z=row*height
        for j in cols:
            x=width*j
            if cut(x,z):
                shade.box((x,3.51,z),(width+.02,.16,height),night)
                shade.box((x,1.75,z-height*.46),(width+.02,4.21,.37),erosion)
                shade.box((x+width*.472,2.,z),(.24,3.97,height),basalt)
                if R()<.83:
                    shade.box((x+.27,.08,z),(.13,.19,height*1.32),C([alum,rod]),(U(-.12,.11),U(-.33,.44),.09))
                for _ in range(24):
                    xx=x+U(-.47,.47)*width;zz=z-height*.46+U(-.19,.31)
                    rubble.chip((xx,U(-.52,.4),zz),(U(.17,.6),U(.29,.71),U(.21,.68)),C([basalt,sandstone,concrete]),(R(),R(),R()),5)
                for _ in range(5):
                    pt=Vector((x+U(-1.,1.),U(-.19,.0),z-height*.46+U(-.13,.13)))
                    shade.pole(pt,pt+Vector((U(-.64,.31),U(-1.5,-.29),U(-.93,.47))),.013,.011,rod,6)
                continue
            coat=C([precast,concrete,precast,precast]) if not theme else C([concrete,erosion,basalt])
            half=width*.303
            lip=width*.5-half
            later=U(-.023,.025)
            for d in (-1.,1.):
                walls.box((x+d*(half+lip/2),later+.146,z),(lip-.016,.536,height-.03),coat)
                walls.box((x+d*(half-.074),.11,z),(.13,.41,2.6),basalt)
                if not theme and detail:
                    trimwork.box((x+d*(width*.49-.061),-.158,z),(.132,.15,height),concrete)
            for h in (-1.,1.):
                walls.box((x,later+.06,z+h*1.512),(half*2-.019,.44,.43),coat)
                walls.box((x,.123,z+h*1.406),(width-.008,.166,.12),erosion)
            shade.box((x,.428,z),(width,.145,height),night)
            trimwork.box((x,-.079,z-1.256),(half*2+.041,.428,.088),precast)
            trimwork.box((x,.032,z),(half*2,.052,.067),sill)
            trimwork.box((x,.054,z),(.046,.048,2.47),alum)
            if detail:
                for dz in (-.978,-.591,.586,1.211):
                    trimwork.box((x,.065,z+dz),(half*2,.046,.027),sill)
                for i in (-1,1):trimwork.box((x+half*i*.953,.049,z),(.044,.091,2.5),trim)
            for l in (-1.,1.):
                tint=C(glass)
                if R()<.076:tint=C(accent)
                glasswork.box((x+half*.49*l,.14,z),(half-.016,.031,2.53),tint)
                if R()<.23:
                    dz=U(.33,.975);glasswork.box((x+half*.49*l,.095,z+1.233-dz*.5),(half-.032,.018,dz),C([sill,coolsteel,basalt]))
            if (j%5==1 and not theme) or j%3==0 and theme:
                walls.box((x+width*.495,-.26,z),(.264,.42,height+.003),precast if not theme else basalt)
                trimwork.box((x+width*.495,-.496,z),(.125,.07,height),C([concrete,sill]))
        if row%6==1:
            trimwork.box((cx,-.19,z-1.635),(w+.28,.402,.137),sandstone)
            trimwork.box((cx,-.214,z-1.533),(w+.25,.439,.035),erosion)
    for part in [walls,shade,trimwork,glasswork,rubble]:
        ob=part.finish()
        if ob:
            ob.location=loc;ob.rotation_euler.z=radians(angle)
def overcast(n,c):
    center=0 if n==45 else -240.
    if n==45:
        wall(c,'South wall',(0.,0.,0.),0,range(-9,13),range(-2,9),(0.,-1.2,6.6,8.2))
        wall(c,'Corner return',(-6.72,8.01,.01),-90,range(-9,13),range(-5,3),None,True,False)
        wall(c,'Parapet   /   east',(16.,-6.14,-2.3),-90,range(-8,10),range(-8,4),None,True,False)
    else:
        wall(c,'West wall',(-240.,0.,0.),0,range(-8,14),range(-10,11),(1.,-1.2,6.6,7.86))
        wall(c,'Right bay',(-230.41,-3.92,1.4),-90,range(-9,14),range(-1,4),None,False,False)
        wall(c,'Left bay',(-248.32,-3.17,1.37),90,range(-9,14),range(-3,1),None,True,False)
    light(c,'Bounce   /   east','AREA',(center-5.,-9.2,-4.),528.,(.613,.832,1.),7.,(center,-6.,-7.))
    light(c,'Bounce   /   northwest','AREA',(center+4.3,-4.3,2.),968.,(.874,.935,1.),5.,(center,-6.,-9.))
def asphalt(c):
    ground=Batch('Grid   /   streets and intersections',c)
    buildings=Batch('Grid   /   upper floors',c)
    trimwork=Batch('Grid   /   rooftop plant',c)
    trees=Batch('Grid   /   park',c)
    stripes=Batch('Grid   /   traffic',c)
    ground.box((254.,0,-18.),(438.,310.,2.),road)
    for i in range(-4,5):
        x=248.+35.*i
        for j in range(-3,4):
            y=12.+41.*j
            ground.box((x,y,-16.97),(28.,32.,.30),concrete)
            if -1<=i<=2 and j in [0,1] and (i+j)%4!=0:
                ground.box((x,y,-16.71),(26.72,30.4,.42),tree[4])
                for p in range(62):
                    a,b=x+U(-13.,13.),y+U(-14.2,14.2);t=U(-14.,-10.6)
                    trees.chip((a,b,t),(U(2.63,5.01),U(2.3,5.13),U(2.8,5.29)),C(tree),(R(),R(),R()),8,.16)
                continue
            for k in range(2):
                xx=x-6.49+12.98*k
                top=U(2.25,50.15) if abs(i)<3 and abs(j)<2 else U(6.21,68.)
                wx,wy=U(11.,12.42),U(17.8,29.1)
                buildings.box((xx,y,(top-17.)/2.),(wx,wy,top+17.),C([brick,basalt,concrete,sill]))
                buildings.box((xx,y,top+.19),(wx+.49,wy+.46,.42),C(roof))
                for side in (-1,1):
                    trimwork.box((xx+side*wx*.5,y,top+.565),(.21,wy+.32,.66),C(roof))
                    trimwork.box((xx,y+side*wy*.5,top+.565),(wx,.21,.66),C(roof))
                    for level in np.arange(-12.,top,3.61):
                        buildings.box((xx+side*(wx*.5+.057),y,level),(.134,wy,.86),C(glass))
                        buildings.box((xx,y+side*(wy*.5+.054),level),(wx,.123,.83),C(glass))
                for j2 in range(8):
                    p=xx+U(-4.25,4.25);q=y+U(-wy*.31,wy*.35)
                    dims=(U(.38,2.46),U(.68,2.86),U(.51,2.06))
                    trimwork.box((p,q,top+.41+dims[2]*.5),dims,C(roof))
                    trimwork.pole((p,q,top+.38+dims[2]),(p,q,top+.54+dims[2]),.36,.39,trim,8)
                if R()<.32:
                    trimwork.box((xx-1.49,y-.45,top+.46),(5.04,6.37,.13),C(accent))
                trimwork.box((xx+1.1,y-.08,top+.6),(.28,wy-.7,.27),alum)
            for l in range(6):
                co=(x-17.4+U(-1.7,1.7),y+U(-18.5,18.5),-16.34)
                stripes.box(co,(1.72,3.526,1.222),C(roadcar))
                stripes.box((co[0],co[1],co[2]+.66),(1.51,2.07,.25),trim)
                stripes.box((x-17.4,y-15.+l*5.5,-16.92),(.155,2.2,.041),line)
    for b in [ground,buildings,trimwork,trees,stripes]:b.finish()
    # Tower side and a perforated truss across the shaft; deliberately wide enough to read in a fast pan.
    wall(c,'South block',(206.,-12.,99.),90,range(-22,21),range(-7,15),None,True,False)
    wall(c,'East block',(294.,9.,106.),-90,range(-22,25),range(-7,16),None,False,False)
    tower=Batch('Gantry   /   wind bracing',c)
    for x,y,h in [(232.,5.,89.),(242.,-1.,75.),(261.,12.,71.)]:
        z0=h-45.
        for i in range(12):
            z=z0+4*i
            for branch in (-1,1):
                w=x+branch*1.42
                tower.box((w,y,z),(.399,6.71,4.04),concrete)
                for dy in (-3.2,3.2):
                    tower.box((w,y+dy,z),(.51,.39,4.05),coolsteel)
                tower.rail((w,y-3.,z-2.),(w,y+3.,z+2.),.23,.24,sill)
            tower.rail((x-1.44,y+3.,z-1.8),(x+1.44,y+3.,z+2.),.24,.26,alum)
    tower.finish()
    light(c,'High sun   /   cloud break','AREA',(243.,-5.,149.),16429.,(.655,.837,.991),76.,(247.,18.,0.))
    light(c,'Down    /    soft box','AREA',(252.,10.,112.),1128.,(.9,.947,1.),12.,(252.,11.,93.))
def horizon(c):
    skylinebody=Batch('Island   /   spires',c)
    for row in range(11):
        y=59.+16.*row;x=320.-7.*row
        while x<690.:
            w=U(2.8,11.)+row*.17
            top=U(-19.,-8.2)-.77*row
            if R()<.04:top+=U(3.,9.2)
            skylinebody.box((x,y,top-22.),(w,w,44.),C(skyline))
            for i in range(I(1,3)):
                w*=.674
                skylinebody.box((x,y,top+i*.594),(w,w,.87),C(skyline))
            if R()<.14:
                skylinebody.pole((x,y,top),(x,y,top+U(.22,3.9)),.135,.031,C(skyline),6)
            for j in range(6):
                skylinebody.box((x,y-w*.815,top-1.-j*.994),(w,.14,.274),C(skyline))
            x+=U(4.9,10.7)
    o=skylinebody.finish();o.visible_shadow=False;o.visible_diffuse=False
    wall(c,'Impact   /   curtainwall',(511.12,7.1,.0),-90,range(-8,12),range(-7,4),(6.81,-1.38,3.88,3.2),False,True)
    wall(c,'Impact   /   return',(519.2,-2.31,.21),0.,range(-9,12),range(-2,5),None,True,False)
    light(c,'Haze   /   bounce','AREA',(503.,1.,6.),468.,(.665,.886,.955),6.,(506.,-1.,1.))


def canopy(c):
    # Wind-scattered masses, stippled top leaves and live lanes below the dive.
    top=Batch('Grid   /   park • crown fragments',c,smooth=True)
    choices=[solid('Leaves   /   %02d'%i,col,.89) for i,col in enumerate([
        (.22,.292,.139),(.191,.179,.062),(.356,.232,.098),(.448,.328,.127),(.173,.211,.116),(.11,.188,.06),(.252,.267,.083),(.257,.148,.071)])]
    for i in range(-1,3):
        for j in [0,1]:
            if (i+j)%4==0:continue
            x=248.+i*35.;y=12.+41.*j
            for _ in range(75):
                a,b=x+U(-13.,13.),y+U(-14.6,14.7);t=U(-11.7,-8.45);sz=U(1.28,2.37);mat=C(choices)
                for k in range(9):
                    rad=sz*U(.47,1.38)
                    top.chip((a+U(-.72,.72)*sz,b+U(-.72,.72)*sz,t+U(-.52,.48)*sz),
                             (rad,rad*.88,rad*.86),mat if R()>.17 else C(choices),(R(),R(),R()),5,.392)
    top.finish()
    alerts=Batch('Grid   /   emergency response',c)
    red=glow('Strobe   /   red',(.963,.044,.018),12.)
    blue=glow('Strobe   /   blue',(.023,.158,.972),22.)
    clear=glow('Strobe   /   lamp',(.981,.941,.848),7.)
    reflective=solid('Grid   /   units',(.823,.841,.836),.32,.37)
    for i in range(15):
        p=Vector((211.+i*5.27+U(-.4,.4),-8.68+U(-2.,1.7),-16.41))
        spin=(.0,.0,U(-.245,.121))
        alerts.box(p,(3.78,1.93,1.1),reflective,spin)
        alerts.box(p+Vector((0,0,.64)),(1.93,1.62,.37),trim,spin)
        alerts.box(p+Vector((0,0,.84)),(1.7,1.435,.086),reflective,spin)
        for j in (-1,1):
            alerts.box(p+Vector((0.,j*.516,1.073)),(.349,.631,.168),red if j<0 else blue,spin)
            alerts.box(p+Vector((-1.934,j*.694,.12)),(.19,.35,.146),clear,spin)
        if i%2==0:
            lamp=light(c,'Emergency   /   %02d'%i,'POINT',p+Vector((.36,.08,2.94)),168.,(.048,.183,.998),.85)
            for f in range(2228,2296,3):
                lamp.data.energy=2268. if (f//3+i//2)%3==0 else 14.
                key(lamp.data,'energy',f)
    alerts.finish()

def islands(c):
    # Three-dimensional far banks, glass and miniature water tanks. All lines face the river.
    backdrop=Batch('Hudson   /   river, piers & distant boats',c)
    river=glow('River   /   wind',(.311,.52,.628),.76)
    pale=glow('Ferry   /   bright trim',(.724,.873,.92),1.083)
    facet=[glow('Rooftops   /   %02d'%i,rgb) for i,rgb in enumerate([
        (.2,.298,.382),(.295,.341,.378),(.323,.381,.418),(.275,.361,.426),(.231,.324,.405),
        (.36,.427,.484),(.372,.428,.482),(.301,.358,.412),(.309,.438,.517),(.303,.355,.416)])]
    tint=[glow('Glimmer   /   %02d'%i,rgb) for i,rgb in enumerate([
        (.402,.527,.581),(.459,.515,.547),(.475,.561,.594),(.409,.501,.566),(.143,.204,.255),(.24,.365,.468)])]
    steel=glow('Water tank   /   steel',(.159,.234,.29))
    backdrop.box((461.,151.,-24.),(614.,179.,1.16),river)
    for i in range(368):
        a,b=U(259.,661.),U(53.,215.)
        backdrop.box((a,b,-23.41),(U(.55,4.44),U(.019,.124),.02),C(tint))
        if i%23==0:
            backdrop.box((a,b,-23.29),(1.7,.51,.32),pale)
    backdrop.finish()
    for ri in range(7):
        batch=Batch('South bank   /   tier %02d'%ri,c)
        y=32.+4.63*ri;x=371.+U(-2.,.72)
        while x<583.:
            w=U(.91,2.134);d=U(1.8,3.97)
            top=U(-15.,-9.3)+.49*ri
            if R()<.08:top+=U(1.2,5.11)
            yy=y+U(-.18,.7)
            front=yy-d*.5;mat=C(facet)
            batch.box((x,yy,top-10.5),(w,d,21.),mat)
            batch.box((x,yy,top+.028),(w+.043,d+.066,.072),C(tint))
            batch.box((x+w*.221,yy,top+.219),(w*.397,d*.427,.454),C(facet))
            if R()<.431:batch.pole((x,yy,top),(x,yy,top+U(.56,3.012)),.029,.009,pale,5)
            if R()<.48:batch.pole((x-.391,yy-.43,top+.12),(x-.391,yy-.43,top+.564),.21,.23,steel,8)
            for j in range(17):
                if R()<.081:continue
                batch.box((x,front-.017,top-.21-j*.483),(w*.922,.033,.112),C(tint))
            for k in range(6):
                batch.box((x+w*(-.437+.166*k),front-.045,top-4.121),(.039,.054,8.224),mat)
            x+=w+U(.082,.613)
        o=batch.finish();o.visible_shadow=False;o.visible_diffuse=False

def atmosphere():
    # Baked-in aerial perspective on non-emissive set surfaces only. The actor rigs stay local.
    # View distance is measured at render time from the real lens, including in an orbit.
    for m in [concrete,precast,sandstone,basalt,erosion,alum,sill,coolsteel,rod,trim,night,brick,road,line,*tree,*glass,*roadcar,*roof]+[m for m in bpy.data.materials if m.name.startswith('Leaves   /')]:
        t=m.node_tree
        out=next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL')
        original=out.inputs[0].links[0].from_socket
        view=node(t,'CameraData',-212,-809)
        z=view.outputs['View Distance']
        factor=ramp(t,36,-845,[(0.,0.),(.025,.006),(.044,.027),(.089,.08),(.17,.117),(.355,.179),(.737,.259),(1.,.309)],
                 op(t,'MULTIPLY',-112,-638,z,1/156.),'EASE')
        haze=node(t,'Emission',346,-644,{0:(.394,.531,.621,1),1:.68})
        comb=node(t,'MixShader',674,-189,{0:factor,1:original,2:haze.outputs[0]})
        out.location=(977,72);t.links.new(comb.outputs[0],out.inputs['Surface'])
        m.cycles.emission_sampling='NONE'

