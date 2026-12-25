"""Physical rubble and subdivided glazing. Silver faces have no texture input whatsoever."""
from pieces import *
RNG=np.random.default_rng(69367)
def rodline(part,xy,depth,thickness,mat):
 part.tube([[x,y,depth] for x,y in xy],thickness,mat,5)
def drift(x):
 k=np.array(LEDGE)
 return np.interp(x,k[:,0],k[:,1])+4*np.sin(np.asarray(x)*.08715)+2.6*np.sin(np.asarray(x)*.416)
def front(x,t):
 return 232.+468.*np.exp(-np.maximum(0.,t)/172.)+7.*np.cos(x*.04613+t*.0346)
def debris(st,mat):
 col=st.group('32   /   Impact • concrete slab and exposed steel',7)
 ctl,p=st.pivot('Broken parapet',st.stage,(302,309,438),size=.152)
 slab=Part(st,col,p,'Limestone • torn upper face',mat)
 X=np.linspace(-959.,1283.,193)
 z=np.r_[-1.,3.,9.,15.,25.,36.,np.linspace(53.,1126.,39)]
 xx=np.tile(X,(len(z),1));xx+=RNG.uniform(-2.55,2.55,xx.shape)
 yy=drift(xx)+z[:,None];yy+=RNG.uniform(-2.1,2.6,xx.shape)
 d=front(xx,z[:,None])+RNG.normal(0.,1.21,xx.shape)
 d[:4]+=RNG.normal(0.,5.22,d[:4].shape)
 slab.grid(np.stack([xx,yy,d],axis=-1),'Chipped plaster',wrap=False,outward=(0.,0.,-1.))
 o=slab.build(smooth=True)
 mod=o.modifiers.new('Broken return','SOLIDIFY');mod.thickness=.047;mod.offset=-1.
 broken=Part(st,col,p,'Spalling • broken silica and gypsum',mat)
 for j in range(513):
  x=RNG.uniform(-524.,1020.);t=RNG.exponential(13.) if j<312 else RNG.uniform(16.,733.)
  y=drift(x)+t
  r=RNG.uniform(1.8,10.7) if j<312 else RNG.uniform(.83,5.21)
  n=int(RNG.integers(3,7));a=RNG.uniform(0.,pi)
  q=[]
  for k in range(n):
   angle=a+2*pi*k/n;v=r*RNG.uniform(.68,1.24)
   u=x+v*cos(angle);z=t+v*sin(angle)
   q.append([u,drift(u)+z,front(u,z)-RNG.uniform(.25,1.02)*r-1.16])
  broken.prism(q,(0.,0.,r*1.36),RNG.choice(['Grout','Chipped plaster','Chipped plaster']),'Grout')
 broken.build(smooth=False)
 rod=Part(st,col,p,'Buckled rebar • charcoal impact groove',mat)
 for k in range(2):
  pts=np.column_stack([np.linspace(319.,1241.,49),np.linspace(225.,548.,49)+6.*k+np.sin(np.linspace(0,12,49))*7.6,
                       np.linspace(589.,623.,49)+17.*k+np.sin(np.linspace(0,9,49))*12.])
  rod.tube(pts,12.+3*k,'Exposed steel',14)
  for j in range(36):
   u=pts[j]
   rod.beam(u+[-8.,-3.,6.],u+[1.,15.,-5.],2.7,2.9,'Grout',RNG.uniform(-.65,.7))
 rod.build()
 def rail(xs,d0,thick):
  points=[[x,y,d0+RNG.uniform(-6.,6.)] for x,y in xs]
  post.tube(points,thick,'Exposed steel',10,3)
 post=Part(st,col,p,'Bent rods and wire • break',mat)
 rail([[-558,-57],[-346,11],[-173,132],[-85,233],[32,338]],782.,3.95)
 rail([[-173,132],[-142,147],[-191,237],[-258,319]],782.,3.2)
 rail([[-276,316],[-193,232],[-129,178],[-45,124]],797.,4.2)
 rail([[-518,121],[-301,239],[-127,311],[67,419]],791.,3.36)
 post.build()
 wall=Part(st,col,p,'Pier • masonry, shear lines and rough mortar',mat)
 for j in range(8):
  y=-315+j*128
  for k in range(5):
   a=-831.+(k*229.)+(78. if j%2 else 0.)
   b=min(146.,a+225.)
   if a>b-32:continue
   frame=np.array([[a,y],[b,y+1.],[b-1.,y+126.],[a+2.,y+125.]])
   frame+=RNG.uniform(-6.,5.,frame.shape)
   z0=864.+RNG.uniform(-11,20.)
   wall.prism(np.column_stack([frame,np.full(4,z0)]),[0.,0.,131.],'Masonry','Grout')
 wall.box((-355.,41.,1026.),(1007.,1081.,104.),'Grout')
 wall.box((111.,170.,919.),(87.,987.,221.),'Masonry')
 for j in range(19):
  y=-234.+j*48.
  wall.beam((74.,y,816.),(139.,y+3.,816.),4.,4.,'Grout')
 wall.build(smooth=False,bevel=1.34)
def surround(st,mat):
 c=st.group('33   /   Sash • split bronze and glazing points',5)
 ctl,p=st.pivot('Steel casement',st.stage,(169.,126.,902.),size=.144)
 frames=Part(st,c,p,'Frame • nested channels and gaskets',mat)
 for x in (161.,1125.):
  for dx,d,w,depth,m in [(-14.,918.,14.,95.,'Exposed steel'),(.0,907.,24.,51.,'Window bronze'),(12.,898.,9.,36.,'Exposed steel'),(-6.,873.,3.,9.,'Grout'),(4.,876.,2.,11.,'Window bronze')]:
   frames.box((x+dx,74.,d),(w,925.,depth),m)
  for y in (-187.,-34.,117.,265.,394.):
   frames.tube([(x+1.,y,878.),(x+1.,y,870.)],2.35,'Window bronze',12)
 for y in (-191.,444.):
  frames.box((637.,y,919.),(947.,29.,78.),'Exposed steel')
  frames.box((637.,y-7.,882.),(936.,7.,15.),'Window bronze')
 frames.build(smooth=False,bevel=.73)
 return p
def glazing(st,mat,p):
 # Radial shards are assembled in a silvered plane. The source-angle material on the
 # pane is a pure zero-roughness Glossy BSDF: removing the bust actually removes the face.
 col=st.group('34   /   Silver • ray-traced mirror shards',4)
 shards=Part(st,col,p,'Mirror • forty-four silvered fragments',mat)
 edges=Part(st,col,p,'Edge highlights • radial fracture',mat)
 x0=175.;x1=1122.;y0=-182.;y1=443.;D=901.
 origin=np.array([194.,50.])
 boundary=[]
 for a,b,q in [((x0,y0),(x1,y0),6),((x1,y0),(x1,y1),6),((x1,y1),(x0,y1),6),((x0,y1),(x0,y0),4)]:
  for j in range(q):boundary.append(np.array(a)+(np.array(b)-a)*(j/q))
 center=np.array([origin+RNG.uniform(.083,.323)*(e-origin) for e in boundary])
 for i,a in enumerate(boundary):
  j=(i+1)%len(boundary);b=boundary[j]
  for shape in ([origin,center[i],center[j]],[center[i],a,b,center[j]]):
   dd=D+RNG.uniform(-.029,.029)
   shards.prism([[u,v,dd] for u,v in shape],[0.,0.,2.34],'Mirror','Cracked edge')
  if i>7 and i%3!=2:
   rodline(edges,[origin,center[i]],D-.74,.43,'Cracked edge')
  if i in [8,11,13,15,16,17,18,21]:rodline(edges,[center[i],center[j]],D-.89,.186,'Cracked edge')
 shards.build(smooth=False)
 # The contact scarp, split across the reflected forehead, and a dangling lens-shaped shard.
 trim=Part(st,col,p,'Hanging splinter • second reflection',mat)
 profile=[[397.,61.],[419.,66.],[447.,71.],[477.,63.],[488.,72.],[466.,163.],[451.,182.],[436.,162.],[424.,93.]]
 trim.prism([[x,y,D-10.] for x,y in profile],[0,0,5.6],'Mirror','Cracked edge')
 trim.build(smooth=False)
 rodline(edges,profile+[profile[0]],D-11.,1.22,'Cracked edge')
 for chain,w in [([(192.,43.),(221.,47.),(303.,41.),(318.,61.),(400.,66.),(505.,61.),(617.,77.),(724.,87.),(851.,106.),(984.,128.)],.47),
                ([(183.,38.),(245.,100.),(303.,116.),(372.,147.),(402.,173.)],.354),
                ([(182.,42.),(235.,113.),(291.,145.),(326.,182.),(316.,214.)],.28),
                ([(182.,40.),(228.,152.),(258.,209.)],.31),
                ([(320.,64.),(318.,106.),(290.,146.)],.28),
                ([(861.,111.),(906.,204.),(949.,244.)],.44),
                ([(190.,60.),(249.,76.),(331.,107.),(400.,107.)],.24),
                ([(184.,34.),(223.,43.),(337.,28.),(395.,52.)],.33)]:
  rodline(edges,chain,D-1.26,w*2.14,'Cracked edge')
 edges.build()
def far_side(st,mat):
 # Spatially distinct metal crossmembers and a broken masonry return BEHIND the taking camera.
 # They are lit and can only be seen in the shot on the reflected ray path.
 col=st.group('36   /   Return • reflected architecture',6)
 g=Part(st,col,st.stage,'Opposite building • fluted metal and concrete',mat)
 for j in range(18):
  x=24.+72.*j
  d=-4997.+78.*cos(j*.72)
  g.box((x,106.,d),(78.,1120.,252.),'Cold building',(Matrix.Rotation(.086*sin(j*.76),3,'Y')))
  g.box((x-27.,79.,d+142.),(8.,996.,41.),'Rib')
 for z in [189.,-134.,352.]:
  g.beam((-66.,z,-4743.),(1417.,z+158.,-4805.),24.,23.,'Rib')
 for j in range(5):g.beam((j*232.-273.,-242.,-4754.),(j*232.+207.,555.,-4712.),24.,18.,'Rib')
 g.build(smooth=False,bevel=2.8)
def make(st,mat):
 debris(st,mat);support=surround(st,mat);glazing(st,mat,support);far_side(st,mat)
