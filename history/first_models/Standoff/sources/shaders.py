"""All surface response is made from native Blender nodes. No image textures."""
import bpy
def rgb(s):
    if not isinstance(s,str):return (*s,1.)
    def lin(k):
        x=int(k,16)/255
        return x/12.92 if x<.04045 else ((x+.055)/1.055)**2.4
    return tuple(lin(s[j:j+2]) for j in (0,2,4))+(1.,)
def put(bsdf,key,value):
    if key in bsdf.inputs:bsdf.inputs[key].default_value=value
class Network:
    def __init__(self,name,color,rough=.42,metal=0,sheen=0,coat=0,sss=0):
        m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=rgb(color)
        self.mat=m;self.t=m.node_tree;self.g=self.t.nodes;self.p=self.g.get('Principled BSDF');self.p.location=(30,0)
        self.g.get('Material Output').location=(380,0)
        put(self.p,'Base Color',rgb(color));put(self.p,'Roughness',rough);put(self.p,'Metallic',metal)
        put(self.p,'Sheen Weight',sheen);put(self.p,'Coat Weight',coat);put(self.p,'Coat Roughness',.18)
        if sss:
            put(self.p,'Subsurface Weight',sss);put(self.p,'Subsurface Radius',(1.,.62,.42));put(self.p,'Subsurface Scale',.015)
        self.coords=None
    def node(self,typ,x,y,lab=''):
        n=self.g.new('ShaderNode'+typ);n.location=(x,y);n.label=lab;return n
    def link(self,a,b):self.t.links.new(a,b)
    def noise(self,scale,depth=3,y=250):
        if self.coords is None:
            self.coords=self.node('Attribute',-1320,0,'Undeformed position • meters')
            self.coords.attribute_name='sculpt_coords'
        n=self.node('TexNoise',-1050,y,'Spatial breakup')
        self.link(self.coords.outputs['Vector'],n.inputs['Vector'])
        n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=depth;n.inputs['Roughness'].default_value=.62
        return n.outputs['Fac']
    def colors(self,sig,c0,c1,lo=.23,hi=.78,loc=(-735,240)):
        n=self.node('ValToRGB',*loc);r=n.color_ramp
        r.elements[0].position=lo;r.elements[0].color=rgb(c0);r.elements[1].position=hi;r.elements[1].color=rgb(c1)
        self.link(sig,n.inputs[0]);return n.outputs[0]
    def mix(self,c1,c2,op='MULTIPLY',amount=.4,xy=(-356,280)):
        n=self.node('MixRGB',*xy);n.blend_type=op;n.inputs[0].default_value=amount
        self.link(c1,n.inputs[1]);self.link(c2,n.inputs[2]);return n.outputs[0]
    def attr(self):
        n=self.node('Attribute',-1060,590,'Tailored color panel');n.attribute_name='tone';return n.outputs['Fac']
    def bump(self,sig,weight,dist,loc=(-310,-250),previous=None):
        n=self.node('Bump',*loc);n.inputs['Strength'].default_value=weight;n.inputs['Distance'].default_value=dist
        self.link(sig,n.inputs['Height'])
        if previous is not None:self.link(previous,n.inputs['Normal'])
        self.link(n.outputs['Normal'],self.p.inputs['Normal']);return n.outputs['Normal']
    def base(self,sig):self.link(sig,self.p.inputs['Base Color'])
def build():
    m={}
    def add(k,*args,**kw):
        n=Network(*args,**kw);m[k]=n.mat;return n
    for key in ('skin','vein','face','lip'):
        q=add(key,'H  /  '+dict(skin='Moss • body',vein='Tension • raised veins',face='Sage • face',lip='Desaturated olive • lips')[key],
          '526840',.485,0,.018,.007,.035)
        color=q.colors(q.noise(9.5,4),'324f39' if key!='lip' else '283226','748257' if key!='lip' else '575343',.27,.73)
        if key=='face':
            attr=q.colors(q.attr(),'302e27','fbfdf0',.03,.96,(-740,584))
            color=q.mix(color,attr,'MULTIPLY',.88,(-428,430))
        medium=q.noise(87,3,-16);d=q.colors(medium,'98af82','fcfce7',.27,.75,(-720,-8))
        q.base(q.mix(color,d,'MULTIPLY',.43,(-216,272)))
        a=q.bump(medium,.16,.0038,(-659,-276))
        fine=q.noise(802,2,-295);q.bump(fine,.31,.0014,(-331,-318),a)
        put(q.p,'Specular IOR Level',.345)
    for key,c in (('red','9f1020'),('blue','0e2a48'),('suit','9f1020')):
        q=add(key,'S  /  '+{'red':'Crimson • woven Lycra','blue':'Midnight • compression','suit':'Tailored suit • panel map'}[key],c,.49,0,.065,.012)
        if key=='suit':c0=q.colors(q.attr(),'0e304f','a70f22',.46,.54,(-732,650))
        else:c0=None
        noise=q.noise(43,3);nn=q.colors(noise,'afafac','ffffff',.28,.76) if c0 else q.colors(noise,*({'red':('790c1a','bb1827'),'blue':('0d2b47','1c4c72')}[key]))
        silk=q.mix(c0,nn,'MULTIPLY',.41,(-454,344)) if c0 else nn
        vor=q.node('TexVoronoi',-1040,-50,'Woven cellular knit');vor.voronoi_dimensions='3D'
        vor.inputs['Scale'].default_value=356;vor.inputs['Randomness'].default_value=.23
        q.link(q.coords.outputs['Vector'],vor.inputs['Vector'])
        cells=q.colors(vor.outputs['Distance'],'747779','fffaf5',.09,.54,(-692,-65))
        q.base(q.mix(silk,cells,'MULTIPLY',.47,(-197,336)))
        q.bump(vor.outputs['Distance'],.40,.00072);put(q.p,'Specular IOR Level',.235)
    q=add('cloth','H  /  Torn umber • trousers','46312c',.64,0,.15)
    q.base(q.colors(q.noise(12,4),'201b21','754a33'))
    wave=q.node('TexWave',-1030,-118,'Corded twill');wave.wave_type='BANDS';wave.bands_direction='X';wave.inputs['Scale'].default_value=142
    wave.inputs['Distortion'].default_value=.19;q.link(q.coords.outputs['Vector'],wave.inputs['Vector']);q.bump(wave.outputs['Fac'],.26,.0015)
    q=add('hair','H  /  Coal • broken curls','181a1c',.57,0,.065)
    q.base(q.colors(q.noise(39,4),'0b0d0f','242425'));q.bump(q.noise(352,3,-122),.34,.001)
    put(q.p,'Specular IOR Level',.28)
    q=add('streak','H  /  Weathered temples','424643',.53,0,.067)
    q.base(q.colors(q.noise(99,3),'23272a','5a5850'));q.bump(q.noise(410,2,-98),.23,.001)
    q=add('floor','STAGE  /  Brushed basalt','202833',.54)
    q.base(q.colors(q.noise(1.2,3),'181f28','293440',.27,.77));q.bump(q.noise(60,3,-80),.23,.0013)
    for key,title,col,rgh,met,gl in [
          ('web','S  /  Carbon • raised web piping','161720',.29,.31,.16),
          ('emblem','S  /  Anthracite • chest crest','111824',.30,.50,.22),
          ('crest','S  /  Vermilion • back crest','c92c35',.33,.15,.20),
          ('rim','S  /  Eye • rolled gasket','0b0d15',.28,.23,.30),
          ('lens','S  /  Eye • pearl ceramic','d7eaed',.21,.10,.29),
          ('metal','S  /  Titanium web shooter','85939e',.28,.83,.12),
          ('sole','S  /  Vulcanized grip','251422',.55,.0,0),
          ('nail','H  /  Keratin','8c8769',.43,.02,.19),
          ('white','H  /  Sclera','b5ab8a',.29,.0,.3),
          ('iris','H  /  Iris','4e552a',.18,.0,.48),
          ('pupil','H  /  Pupil','100f0d',.19,0,.36),
          ('tooth','H  /  Ivory','b7b09c',.34,0,.15),
          ('mouth','H  /  Recesses','200f11',.65,0,.0),
          ('fold','H  /  Deep fold','383829',.65,0,.0),
          ('lash','H  /  Dark lash','1f2017',.52,0,.0),
          ('thread','H  /  Unraveled edge','846452',.68,0,.0),
          ('seam','H  /  Welt','372321',.59,0,.01),
          ('copper','H  /  Copper button','9d7757',.35,.7,.1)]:
        q=add(key,title,col,rgh,met,0,gl)
        if key=='lens':
            put(q.p,'Emission Color',rgb('bdd7db'));put(q.p,'Emission Strength',.24)
            q.bump(q.noise(720,1,-119),.06,.0002)
    return m
