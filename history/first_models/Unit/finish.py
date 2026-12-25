"""Physical swatches and set-dressing distributions for the Regency lobby, Burst and Rush stages.
All distances are metres. Textures are generated entirely by Blender shader nodes.
"""
from atelier import *
from math import sqrt
def pigment(label,c0,c1,wavelength=.41,crazing=.011,gloss=.53,spec=.316,metal=.0,coat=.0,wet=False,vein=False,dust=.3):
    mat,t,out=ntmat(label);mat.diffuse_color=rgba(c1)
    p=node(t,'NewGeometry',-2280,186).outputs['Position']
    coarse=tex(t,-2009,383,p,1./wavelength,6,.68)
    grain=tex(t,-2009,18,p,28./wavelength**.6,7,.748)
    grit=tex(t,-2009,-356,p,218.,4,.721)
    sand=tex(t,-2011,-716,p,518.,3,.654)
    base=mix(t,'MIX',-1661,369,.33,coarse,grain)
    veins=node(t,'TexVoronoi',-1613,-806,{'Vector':p,'Scale':4.7,'Randomness':1.})
    veins.feature='DISTANCE_TO_EDGE'
    scratched=op(t,'ADD',-1314,-386,veins.outputs['Distance'],op(t,'MULTIPLY',-1389,-158,.081,grit))
    image=mix(t,'MIX',-1394,423,.27,base,grit)
    stone=ramp(t,-1026,662,[(.25,mult(c0,.683)),(.384,c0),(.474,mult(c1,.591)),(.54,mult(c1,.877)),(.613,c1),(.692,mult(c1,1.36)),(.81,mult(c1,1.53))],image,'EASE')
    fissure=ramp(t,-988,-727,[(.021,.031),(.044,.44),(.051,.96),(.056,.611),(.077,1.)],scratched)
    flecks=ramp(t,-1081,-13,[(.22,.216),(.34,.489),(.409,.738),(.541,1.048),(.63,1.368),(.74,1.472)],grit)
    coatfield=tex(t,-1531,1008,p,1.593,7,.76)
    rub=op(t,'ADD',-911,1221,op(t,'MULTIPLY',-1139,1214,coatfield,.77),op(t,'MULTIPLY',-1139,1401,coarse,.23))
    rough=ramp(t,-633,918,[(.186,.88),(.364,.673),(.427,.492),(.489,.263),(.535,.117),(.599,.051),(.784,.036)] if wet else [(.25,min(1.,gloss+.241)),(.427,min(1.,gloss+.083)),(.514,gloss),(.641,max(.011,gloss-.136)),(.82,max(.026,gloss-.243))],rub,'EASE')
    intensity=ramp(t,-625,1265,[(.28,.045),(.452,.211),(.511,.482),(.592,.791),(.681,.912)],rub)
    if vein:stone=mix(t,'MULTIPLY',-562,482,.887,stone,fissure)
    color=mix(t,'MULTIPLY',-331,456,dust,stone,flecks)
    if wet:color=mix(t,'MULTIPLY',-94,456,.51,color,ramp(t,-353,673,[(.361,1.13),(.531,.83),(.628,.46)],rub))
    b1=node(t,'Bump',-741,-327,{'Distance':crazing*1.513,'Strength':.271,'Height':grain})
    b2=node(t,'Bump',-507,-312,{'Distance':crazing*.387,'Strength':.419,'Height':grit,'Normal':b1.outputs[0]})
    b3=node(t,'Bump',-241,-318,{'Distance':crazing*.151,'Strength':.411,'Height':sand,'Normal':b2.outputs[0]})
    if vein:b3=node(t,'Bump',-66,-318,{'Distance':crazing*.21,'Strength':.16,'Height':fissure,'Normal':b3.outputs[0]})
    pr=node(t,'BsdfPrincipled',302,305,{'Base Color':color,'Metallic':metal,'Roughness':rough,'Normal':b3.outputs[0],
        'Specular IOR Level':spec,'Coat Weight':intensity if wet else coat,'Coat Roughness':.123 if wet else .203})
    finish(t,out,pr)
    return mat
def wood(label,c0,c1,vertical=True):
    mat,t,out=ntmat(label);mat.diffuse_color=rgba(c1)
    p=node(t,'NewGeometry',-1555,142).outputs['Position']
    pos=node(t,'VectorMath',-1317,263,{0:p,1:(36.,28.,2.47) if vertical else (2.176,32.,26.)})
    pos.operation='MULTIPLY'
    grain=tex(t,-1072,303,pos.outputs[0],1.876,5,.592)
    hi=tex(t,-1072,-54,p,4.118,6,.63)
    band=mix(t,'MIX',-817,280,.231,grain,hi)
    stripe=ramp(t,-564,318,[(.278,mult(c0,.444)),(.371,c0),(.434,mult(c1,.495)),(.485,mult(c1,.736)),(.5,mult(c1,.616)),(.537,mult(c1,.923)),(.593,c1),(.639,mult(c1,.731)),(.721,mult(c1,1.346))],band)
    gloss=ramp(t,-568,-38,[(.161,.711),(.421,.467),(.574,.276),(.811,.147)],hi,'EASE')
    b=node(t,'Bump',-258,-272,{'Distance':.000857,'Strength':.336,'Height':grain})
    finish(t,out,node(t,'BsdfPrincipled',202,314,{'Base Color':stripe,'Roughness':gloss,'Normal':b.outputs[0],'Specular IOR Level':.401,'Coat Weight':.316,'Coat Roughness':.273}))
    return mat
class Inventory:
    def __init__(self):
        self.black=solid('Blackened steel',(.014,.019,.022),.322,.719)
        self.dark=solid('Shadow gap',(.003,.005,.006),.746)
        self.rubber=solid('Rubber   /   soft grip',(.013,.016,.021),.716)
        self.pale=solid('Chalked plastic',(.281,.331,.32),.671)
        self.white=solid('Bone porcelain',(.713,.668,.555),.317,.064)
        self.steel=solid('Galvanised steel',(.148,.18,.184),.374,.532)
        self.silver=solid('Architectural chrome',(.457,.481,.49),.226,.903)
        self.high=solid('Chrome    /    exposed edges',(.618,.647,.638),.118,.861)
        self.copper=pigment('Heating pipe    /    gunmetal',(.113,.058,.032),(.481,.259,.144),.09,.0021,.361,.41,.856)
        self.brass=pigment('Door trim    /    burnished brass',(.211,.098,.048),(.594,.389,.181),.137,.00115,.294,.46,.789,.14)
        self.iron=pigment('Cast iron   /   distressed',(.011,.014,.017),(.101,.133,.147),.2,.0023,.419,.43,.643)
        self.bronze=pigment('Reception    /    antiqued bronze',(.048,.029,.021),(.168,.091,.053),.15,.0018,.337,.43,.714)
        self.patina=pigment('Painted steel   /   olive blue',(.082,.11,.119),(.164,.212,.231),.28,.00238,.42,.362,.247,.22)
        self.teal=pigment('Wainscot   /   bottle',(.019,.032,.043),(.071,.129,.167),.54,.00221,.396,.352,.07,.146)
        self.celadon=pigment('Enamel    /    sea green',(.083,.134,.152),(.252,.39,.414),.483,.00223,.438,.541,.011,.247)
        self.plaster=pigment('Calcimine   /   yellowed',(.291,.252,.192),(.656,.581,.483),.917,.00732,.769,.37,.0,.036,vein=True)
        self.tan=pigment('Gypsum   /   plain',(.266,.238,.176),(.516,.467,.397),.16,.0068,.843,.297)
        self.school=pigment('Tile   /   pale limestone',(.13,.138,.122),(.397,.387,.343),.53,.003,.543,.471,.0,.27,True,True,.618)
        self.idle=pigment('Tile   /   old water',(.058,.063,.061),(.226,.244,.218),.417,.00287,.454,.527,.0,.238,True,True,.681)
        self.algae=pigment('Tile   /   blue border',(.018,.026,.031),(.041,.054,.064),.316,.0021,.38,.39,.164,.31,True,True,.661)
        self.tread=pigment('Stairs   /   worn limestone',(.121,.113,.098),(.328,.314,.281),.314,.00378,.421,.481,.0,.139,False,True)
        self.walnut=wood('Walnut   /   quarter cut',(.044,.023,.011),(.192,.073,.032))
        self.grain=wood('Walnut   /   frieze',(.047,.021,.011),(.184,.084,.041),False)
        self.rose=wood('Mahogany   /   marquetry',(.026,.009,.007),(.084,.031,.022))
        self.paper=solid('Letterhead',(.681,.632,.541),.842)
        self.glass=solid('Window shard   /   smoked silver',(.287,.452,.481),.106,.879)
        self.clear=solid('Window shard   /   ice',(.486,.637,.682),.057,.934)
        self.sand=solid('Carbon   /   dust',(.103,.109,.102),.749)
        self.aggregate=[substance('Shear   /   '+str(i),col,.767,0.,1.34,.012,.804) for i,col in enumerate([(.271,.272,.243),(.101,.128,.134),(.373,.321,.241),(.161,.193,.202),(.067,.072,.076),(.264,.205,.164)])]
        self.portland=self.aggregate[0]
        self.grit=self.aggregate+[self.tan,self.sand,self.dark,self.black]
        self.bulb=glow('Tungsten filament',(.997,.442,.127),28.)
        self.led=glow('Elevator switch   /   pearl',(.648,.831,1.),2.712)
        self.dim=glow('Dial   /   smoked glass',(.931,.492,.23),.528)
def rubble(c,k,tag,n,xlim,ylim,rad,z=.008,lo=0.,mat=None,glass=False,grain=.0,exclude=None):
    group=Batch(tag,c)
    for i in range(n):
        x=U(*xlim);y=U(*ylim)
        if exclude and exclude(x,y):continue
        r=U(lo,rad)
        if grain:r=lo+(r-lo)*R()**grain
        w=r*U(.41,1.571);h=U(.037,.264)*r if glass else U(.3,.978)*r
        tilt=(U(-.111,.112),U(-.176,.098),U(-pi,pi)) if glass else (U(-.4,.4),U(-.511,.613),U(-pi,pi))
        group.chip((x,y,z+.35*h),(r,w,h),C(mat or ([k.glass,k.clear,k.clear,k.high] if glass else k.grit)),tilt,3 if glass else I(4,6))
    return group.finish()
def metal_fan(c,label,bottom,radius,sheight,metal,slats=18,rails=3,top=1.,wire=.007,axis=None):
    b=Batch(label,c)
    p=Vector(bottom)
    axis=axis or Matrix.Identity(3)
    for i in range(rails):
        z=sheight*(i/(rails-1.));r=radius*(1.+(top-1.)*i/(rails-1.))
        for j in range(48):
            def pt(q):return p+axis@Vector((r*cos(q*pi/24),r*sin(q*pi/24),z))
            b.pole(pt(j),pt(j+1),wire,wire,metal,6)
    for i in range(slats):
        angle=2*pi*i/slats;d=Vector((cos(angle),sin(angle),0.))*radius
        b.pole(p+axis@d,p+axis@(d*top+Vector((0,0,sheight))),wire,wire,metal,6)
    b.pole(p,p+axis@Vector((0,0,.015)),radius,radius,metal,36)
    return b.finish()
def sign(c,tag,string,loc,size,mat,rot=(pi/2.,0.,0.),extrude=.00026):
    curve=bpy.data.curves.new(tag,'FONT');curve.body=string
    curve.align_x='CENTER';curve.align_y='CENTER';curve.size=size;curve.extrude=extrude
    curve.materials.append(mat)
    ob=obj(tag,curve,c,loc);ob.rotation_euler=rot
    return ob
def glaze(c,tag,center,w,h,k,mat,cols=4,rows=7,rot=.0):
    b=Batch(tag,c);p=Vector(center);q=Matrix.Rotation(rot,3,'Z')
    b.box(p,(w,.018,h),mat,q)
    for i in range(2):
        width=.061 if i==0 else .027
        for j in [-1,1]:
            b.box(p+q@Vector((j*(w*.5-i*.052),-.033-i*.042,0)),(width,.112-i*.057,h-.04*i),k.black if i==0 else k.silver,q)
            b.box(p+q@Vector((0.,-.033-i*.042,j*(h*.5-i*.052))),(w-.04*i,.112-i*.057,width),k.black if i==0 else k.silver,q)
    for j in range(1,cols):
        b.box(p+q@Vector((-w*.5+w*j/cols,-.032,0)),(.021,.066,h),k.steel,q)
    for j in range(1,rows):
        b.box(p+q@Vector((0.,-.031,-h*.5+h*j/rows)),(w,.071,.017),k.steel,q)
    return b.finish()

