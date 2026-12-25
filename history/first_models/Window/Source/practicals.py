"""Film lighting: wall practicals, ceiling projector, falloff volumes, window key and tipped console lamp."""
from kit import *
def atmosphere(key,color,power,taper=False,exponent=2.5):
 m=bpy.data.materials.new('P03   •   '+key);m.use_nodes=True
 nt=m.node_tree;nt.nodes.clear();out=node(nt,'ShaderNodeOutputMaterial','Atmosphere',980,180)
 pv=node(nt,'ShaderNodeVolumePrincipled','Light through suspended dust',669,145)
 pv.inputs['Density'].default_value=0.;pv.inputs['Color'].default_value=(.1,.15,.18,1.)
 pv.inputs['Emission Color'].default_value=srgb(color)
 if 'Density Attribute' in pv.inputs:pv.inputs['Density Attribute'].default_value=''
 tex=node(nt,'ShaderNodeTexCoord','Volume domain',-1070,120)
 offset=node(nt,'ShaderNodeVectorMath','Center',-865,120);offset.operation='SUBTRACT';offset.inputs[1].default_value=(.5,.5,0. if taper else .5)
 wire(nt,tex,'Generated',offset,0)
 use=offset
 if taper:
  flat=node(nt,'ShaderNodeVectorMath','Cross section',-660,120);flat.operation='MULTIPLY';flat.inputs[1].default_value=(1.,1.,0.)
  wire(nt,offset,0,flat,0);use=flat
 length=node(nt,'ShaderNodeVectorMath','Radial distance',-460,120);length.operation='LENGTH';wire(nt,use,0,length,0)
 val=length;socket='Value'
 if taper:
  split=node(nt,'ShaderNodeSeparateXYZ','Axial station',-848,-151);wire(nt,tex,0,split,0)
  width=node(nt,'ShaderNodeMath','Emitter throat',-620,-155);width.operation='ADD';width.inputs[1].default_value=.032
  wire(nt,split,2,width,0)
  ratio=node(nt,'ShaderNodeMath','Beam opening',-243,115);ratio.operation='DIVIDE'
  wire(nt,length,'Value',ratio,0);wire(nt,width,0,ratio,1)
  val=ratio;socket=0
 fade=node(nt,'ShaderNodeMapRange','Falloff',-18,143);fade.inputs[1].default_value=.0;fade.inputs[2].default_value=.5;fade.inputs[3].default_value=1.;fade.inputs[4].default_value=0.;fade.clamp=True
 wire(nt,val,socket,fade,0)
 curve=node(nt,'ShaderNodeMath','Photometric shoulder',183,133);curve.operation='POWER';curve.inputs[1].default_value=exponent;wire(nt,fade,0,curve,0)
 gain=node(nt,'ShaderNodeMath','Radiance',393,127);gain.operation='MULTIPLY';gain.inputs[1].default_value=power;wire(nt,curve,0,gain,0)
 wire(nt,gain,0,pv,'Emission Strength');wire(nt,pv,0,out,'Volume')
 LIB[key]=m
 return m
def fog_shape(col,label,center,radii,mat,direction=None):
 b=Batch(label,col)
 if direction is None:b.ball((0,0,0),radii,mat,24,16)
 else:b.rod((0,0,0),(0,0,V(direction).length),.013,mat,32,r2=radii)
 o=b.publish();o.location=V(center)
 if direction is not None:o.rotation_euler=V(direction).to_track_quat('Z','Y').to_euler()
 o.display_type='WIRE';o.visible_shadow=False;o.visible_diffuse=False;o.visible_glossy=False
 return o
def wall_sconce(col,x,label):
 p=ray(x,225,DEPTH-.132)
 brass=Batch(label+'   /   Brushed frame',col,.003)
 glow=Batch(label+'   /   Amber cast glass',col)
 brass.box(p,(.242,.067,.315),'Frame')
 brass.box(p+(V((0,-.036,0))),(.212,.021,.281),'Old brass')
 brass.box(p+V((0,-.06,0)),(.191,.022,.248),'Lamp gold')
 for u in (-1,1):
  brass.box(p+V((u*.096,-.081,0)),(.013,.042,.28),'Old brass')
  brass.box(p+V((0,-.077,u*.137)),(.21,.051,.013),'Old brass')
  glow.box(p+V((0,-.075,u*.066)),(.18,.044,.104),'Warm glass')
  for k in range(19):
   glow.rod(p+V(((k-9)*.0095,-.099,.066*u-.05)),p+V(((k-9)*.0095,-.099,.066*u+.05)),.0024,'Shade seam' if k%4 else 'Lamp gold',5)
  for side in (-1,1):
   brass.rod(p+V((.078*side,-.102,u*.023)),p+V((.078*side,-.102,u*.122)),.0052,'Old brass',8)
   brass.rod(p+V((.064*side,-.103,u*.03)),p+V((.064*side,-.103,u*.126)),.0021,'Lamp gold',6)
   brass.ball(p+V((.079*side,-.107,u*.127)),.0067,'Lamp gold',10,6)
 brass.box(p+V((0,-.119,.0)),(.204,.04,.038),'Frame')
 brass.box(p+V((0,-.143,.0)),(.171,.01,.018),'Old brass')
 brass.publish();glow.publish()
 light(col,label+' • filament',p+V((0,-.21,.0)),kind='POINT',energy=12.7,size=.099,color='ff8338')
 for q in (-1,1):
  light(col,label+' • pool',p+V((0,-.205,.125*q)),p+V((0,.02,.58*q)),kind='SPOT',energy=7.3,size=.048,spot=94,color='ffad5e')
 fog_shape(col,label+' • warmth',p+V((0,-.19,0)),(.44,.24,.394),'Warm halo')
def projector(col):
 p=ray(488.,95.8,9.49)
 chrome=Batch('F03   /   Ceiling projector • barrel and gimbal',col,.003)
 chrome.box(p+V((0.,.043,.018)),(.258,.225,.087),'Anodized')
 chrome.rod(p+V((0,.054,.026)),p+V((0,.054,ceil_height(p.y)-p.z)),.018,'Anodized')
 chrome.rod(p,p+V((0,-.124,.0)),.044,'Alloy')
 chrome.rod(p+V((0,-.127,0)),p+V((0,-.138,0)),.037,'Signal')
 chrome.rod(p+V((0,-.138,0)),p+V((0,-.143,0)),.026,'Filament')
 chrome.publish()
 light(col,'Projector • cool spill',p+V((0,-.221,-.042)),kind='POINT',energy=4.,color='abdce7',size=.154)
 light(col,'Projector • lens spot',p+V((0,-.211,.0)),(.05,-2.4,2.9),kind='SPOT',energy=17,size=.025,spot=18,color='d4fff3')
 # True localised volume closures. No screen effects or cards.
 atmosphere('Light field','9edbdc',.51,exponent=2.69)
 atmosphere('Lens aureole','d5ffeb',4.26,exponent=2.68)
 atmosphere('Shaft','efffda',2.23,taper=True,exponent=1.51)
 fog_shape(col,'F04   /   Cyan air • large lobe',p+V((0,-.81,-.14)),(2.51,2.12,1.77),'Light field')
 fog_shape(col,'F05   /   Cyan air • lamp halo',p+V((0,-.46,.025)),(1.175,.67,.684),'Lens aureole')
 fog_shape(col,'F06   /   Lens beam through dust',p+V((0,-.136,0)),.247,'Shaft',(.207,-4.869,.381))
 atmosphere('Cool haze','7cc4d8',.0198,exponent=1.83)
 atmosphere('Trace fog','618b9f',.014,exponent=1.48)
 fog_shape(col,'F10   /   Rear air • desaturated teal',(-1.33,2.615,2.12),(6.15,2.635,3.43),'Cool haze')
 fog_shape(col,'F11   /   Lens air • very light scattering',(-.94,-1.63,1.79),(5.24,1.49,3.24),'Trace fog')
 atmosphere('Frost','69bfdc',.181,exponent=2.03)
 fog_shape(col,'F12   /   Spill into the aisle',(.327,-.721,2.371),(1.512,.564,.991),'Frost')
 atmosphere('Corona','bfeadc',.132,exponent=1.77)
 fog_shape(col,'F13   /   Halo across cornice',(-.271,1.885,3.081),(2.463,1.067,1.213),'Corona')
def lamp(col):
 # Tip-over, a thin warm fabric shade, two brass rings and the porcelain stem.
 p=V((2.279,1.578,.716));tail=V((2.594,1.236,.629));axis=(tail-p).normalized()
 R=frame_z(axis)
 shade=Batch('F07   /   Tipped silk shade',col)
 shade.rod(p-axis*.124,p+axis*.115,.169,'Tipped lamp fabric',48,r2=.181,caps=False)
 shade.rod(p-axis*.124,p-axis*.122,.166,'Shade seam',48)
 shade.rod(p+axis*.082,p+axis*.084,.162,'Tipped lamp liner',48)
 shade.circle(p-axis*.124,axis,.169,.003,'Shade seam',42)
 shade.circle(p+axis*.115,axis,.181,.0027,'Shade seam',42)
 for k in range(6):
  rim=R@V((.179*cos(2*pi*k/6),.179*sin(2*pi*k/6),0))
  shade.rod(p+axis*.089,p+axis*.114+rim,.0018,'Old brass',5)
 shade.publish()
 stem=Batch('F08   /   Gilded table lamp • porcelain and flex',col,.001)
 stem.rod(p+axis*.027,p+axis*.121,.024,'Old brass',20)
 stem.rod(p+axis*.115,p+axis*.293,.086,'Lamp gold',28,r2=.071)
 stem.rod(p+axis*.293,tail,.069,'Ivory polymer',30,r2=.063)
 stem.rod(tail,tail+axis*.018,.085,'Alloy',26)
 stem.rod(tail+axis*.018,tail+axis*.024,.079,'Rubber',26)
 stem.circle(p+axis*.284,axis,.070,.004,'Old brass',32)
 for i in range(5):stem.circle(p+axis*(.147+i*.021),axis,.0846-i*.0019,.00125,'Old brass',32)
 stem.circle(tail-axis*.01,axis,.063,.0018,'Nickel',32)
 stem.line([tail,tail+V((-.031,.047,-.055)),(2.51,1.302,.529),(2.31,1.61,.514),(2.26,1.97,.497),(2.27,2.26,.364),(2.31,2.28,.011)],.005,'Cable')
 stem.publish()
 light(col,'Tipped lamp • gold',p+axis*.057+V((-.184,-.053,.003)),kind='POINT',energy=5.1,size=.138,color='ff9841')
 fog_shape(col,'F09   /   Tipped lamp • warm air',p+V((-.095,-.065,0)),(.33,.365,.32),'Warm halo')
def build(parent):
 col=collection('36   /   Practicals and atmospheric light',parent,3)
 atmosphere('Warm halo','ff782f',1.14,exponent=2.41)
 for k,x in enumerate([368.8,614.1]):wall_sconce(col,x,'F0%d'%(k+1))
 projector(col);lamp(col)
 lights=collection('37   /   Motivated cinema lighting',parent,2)
 light(lights,'Key • east window',(2.485,.498,2.352),(1.086,-.103,1.825),energy=174.,color='f0f6ff',size=1.68,height=2.455)
 light(lights,'Window • back light',(2.43,3.872,2.48),(.55,.55,1.43),energy=95.,color='acd7f8',size=1.79,height=2.44)
 light(lights,'Cool wrap • high',(1.29,1.67,3.38),(.31,-.27,1.44),energy=43.,color='b6d9fa',size=2.63)
 light(lights,'Low frontal return',(-.18,-3.44,1.92),(-.41,0.,1.81),energy=10.7,color='9fc6ea',size=3.97)
 light(lights,'Cloud over aperture • high frontal',(1.49,-2.785,3.15),(1.07,.1,2.253),energy=4.3,color='c4dcff',size=2.06,height=1.56,spread=86)
 light(lights,'Floor bounce • warm',(-1.81,-1.88,.22),(-.31,.43,1.32),energy=3.,color='dbebf4',size=2.28)
 light(lights,'Monitor return',(-2.21,1.31,1.16),(-1.94,.12,1.2),energy=7.58,color='7ebff5',size=.96)
 light(lights,'Proscenium • cyan edge',(-.028,3.06,2.725),(1.02,.013,2.13),energy=7.51,color='8ed9fc',size=.437,height=1.089,spread=42)
 light(lights,'Specular pool • battens',(.037,3.694,1.04),(.093,5.17,1.01),energy=1.49,color='79bed4',size=.577,height=.771,spread=54)
 light(lights,'Reflected screen • west wall',(-3.163,2.412,1.428),(-4.423,4.37,1.88),energy=.512,color='b1c6c9',size=.478,height=.732,spread=68)
 light(lights,'Monitor • fracture',(-1.708,2.818,1.284),(-2.067,2.37,1.337),energy=1.59,color='8fdcff',size=.23,height=.683,spread=93)

