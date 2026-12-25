"""Clap / one continuous animated pull-back: hero wide stance, paired palm contact,
shock transmission and a runner overtaken in the foreground. Rigid FK bodies with analytic IK.
"""
from actors import *
from math import sin,cos,pi
# Load, release, palm strike, hold. Half spacing and beak angle are mirrored at contact.
HOLD=[
(875,-.057, .053,1.302, 2.,13.,-4., -7.,.884,-.73,2.058,-.15,-.921,.22,.39),
(879,-.026, .071,1.369,-1., 7.,-2., -3.,1.145,-.793,2.035,.45,-.832,.141,.33),
(882,.004,.116,1.359, 1.,4.,1.,-5.,1.52,-.375,2.023,.86,-.231,.161,.23),
(883,.017,.113,1.34, 2.,5.,.4,-2.,1.601,-.224,2.026,1.,-.091,.034,.21),
(884,.019,.048,1.292,1.,12.,-.6,-1.,1.101,-.884,2.087,.274,-.966,.166,.16),
(885,.012,-.053,1.221,.0,21.,.0,-.1,.098,-1.333,2.042,.047,-1.,.062,.062),
(886,.012,-.069,1.212,.0,22.,.0,-.1,.098,-1.375,2.031,.046,-1.,.064,.053),
(888,.018,-.053,1.215,.0,21.,.0,.1,.109,-1.37,2.024,.041,-1.,.074,.052),
(891,.019,-.04,1.232,.0,18.5,-.1,.1,.123,-1.332,2.029,.036,-1.,.091,.081),
(894,.031,-.049,1.254,2.,16.,-.3,-.7,.231,-1.297,1.945,.021,-.941,.087,.122),
(900,.052,-.074,1.285,3.1,15.,-2.6,3.,.762,-1.157,1.639,.197,-.797,-.332,.293),
(909,.019,-.083,1.263,7.,17.,-3.1,2.4,.936,-.686,1.321,.136,-.35,-.619,.473),
(924,-.027,-.141,1.294,3.,12.,1.,1.,.781,-.579,1.273,.077,-.272,-.726,.631)]
def clap(f):
 x,y,z,a,b,c,d,u,v,h,dx,dy,dz,g=take(f,HOLD)
 z-=.217*(1.-eased(f,884,888))
 h-=.152*(1.-eased(f,884,888))
 p=V(x,y,z)
 t=torso(H,p/HS,R(.6*a,.381*b,c*.57),R(a,b,c),R(d,b*.39-4.,c*1.14))
 palm=eased(f,883,885)*(1.-eased(f,890,900))
 for side in (-1,1):
  s=side;A=(1.-palm)*s
  foot(H,t,HS,s,V(s*.612+.024,-.092*s,.159),V(s*.662,-.653,.767),V(s*.286,-.909,-.262),2.*s)
  w=V(x+s*u,v+A*.042,h-.036*A)
  j=V(x+s*(1.228-.46*palm),v*.392+.291*(1.-palm),h-.18-.093*palm)
  tip=norm(V(s*dx,dy,dz+(.043*A)));up=norm(V(s*max(.072,-dy),dx,.104*A))
  el,w=glove(H,t,HS,s,w,j,up,tip,g,10.-6.*palm)
  if palm>.0:
   orientation=localframe(tip,up,s)
   finger=blend(t['Hand'+sfx(s)][:3,:3]@H.axes['Hand'+sfx(s)],orientation,palm)
   hand(H,HS,t,s,w,finger,[g,g,.95*g,g,.791*g],10.-6.*palm,thumb=7.*palm)
 return t
# Foreground runner, camera advance overtakes him, passing arm tears across the gate.
# f, image U of pelvis, world Y along cabinet aisle, root height, yaw, bend, bank, thoracic turn, chin.
RUN=[
(875,316.,-6.52,1.,0.,23.,-6.,4.,-9.),
(893,330.,-9.529,.937,-4.,27.,-4.,13.,-5.),
(896,356.,-10.014,.96,-11.,28.,-6.,14.,-5.),
(897,326.,-10.209,.991,-12.,26.,-5.,11.,-9.),
(899,273.,-10.819,1.033,-5.,23.,4.,-17.,-14.),
(901,250.,-11.536,.978,4.,23.,6.,-11.,-9.),
(903,239.,-12.309,.967,9.,21.,4.,21.,-10.),
(905,228.,-13.046,1.025,5.,23.,-5.,16.,-12.),
(906,227.,-13.387,1.032,1.,19.,-6.,19.,-18.),
(907,228.,-13.737,.996,-3.,12.,-5.,13.,-19.),
(908,227.,-14.106,.977,-6.,5.,-8.,9.,-18.),
(909,225.,-14.649,1.029,-12.,-.3,-6.,17.,-20.),
(910,225.,-15.147,1.108,-18.,-4.,-4.,11.,-18.),
(911,231.,-15.653,1.167,-26.,-6.,-2.,12.,-14.),
(912,239.,-16.13,1.19,-31.,-3.,-1.,16.,-6.),
(913,249.,-16.671,1.227,-32.,-4.,3.,11.,-4.),
(914,264.,-17.159,1.227,-31.,-7.,9.,12.,-4.),
(915,285.,-17.654,1.274,-32.,-8.,14.,8.,-7.),
(916,318.,-18.222,1.286,-37.,-9.,15.,11.,-8.),
(917,398.,-18.907,1.351,-38.,-4.,26.,13.,-9.),
(918,603.,-19.075,1.421,-35.,7.,32.,17.,-3.),
(919,813.,-20.197,1.449,-33.,12.,34.,21.,.0)]
def runner(f):
 f=int(min(918,max(f,896)))
 u,y,z,yaw,bend0,bank,th,neck=take(f,RUN)
 z-=.11*eased(f,896,899)*(1.-eased(f,900,903))+.065*eased(f,910,913)
 p=rootx(f,u,y,z)
 if f>=917:p[0]=.521+.582*(f-917)
 body=R(yaw,.317*bend0,.731*bank);ch=R(yaw+th,bend0,bank);head=R(yaw*.373+th*.24,bend0+neck,bank*.724)
 t=torso(S,p/SS,body,ch,head)
 catch=eased(f,905,911);toss=eased(f,908,914)
 for side in (-1,1):
  s=side;phase=2.*pi*(f-901.44)/10.69+(0. if s<0 else pi)
  reach=sin(phase);lift=max(0.,cos(phase))
  step=-reach
  shoulder0=shoulder(S,t,s)*SS
  wrist=V(.046*s,-.131-.391*reach,-.113+.131*reach-.117*lift)
  elbow=V(.236*s,.207-.24*reach,-.321)
  tip=V(-s*.097,-.681-.091*reach,.493*reach+.105)
  if s<0:
   strike=V(-.552,.024,.17-.047*toss)
   olec=V(-.273,.213,-.072)
   aft=V(-.678,-.07,.231-.191*toss)
  else:
   strike=V(.456,-.044,-.207-.149*toss)
   olec=V(.322,.212,-.112)
   aft=V(.421,-.147,-.424)
  aim=shoulder0+interp(wrist,strike,catch);pole=shoulder0+interp(elbow,olec,catch)
  up=norm(interp(V(s,.163,.212),V(.231*s,-.61,.671),catch))
  glove(S,t,SS,s,aim,pole,up,interp(tip,aft,catch),.828-.54*catch,spread=3.+5.*catch)
  ankle=V(.137*s,.576*step,-.95+.24*abs(step)+.421*lift)
  knee=V(.182*s,-.37+.208*step,-.312+.141*lift)
  thrown_ankle=V(-.393,.272,-.717) if s<0 else V(-.053,.347,-.645)
  thrown_knee=V(-.277,-.31,-.226) if s<0 else V(.095,-.274,-.467)
  glide=eased(f,907,912)
  ankle=interp(ankle,thrown_ankle,glide);knee=interp(knee,thrown_knee,glide)
  foot(S,t,SS,s,p+ankle,p+knee,V(.201*s,-.605,-.311-.726*lift-.261*toss),4.*s)
 return t
def solve():
 ff=np.arange(875,925);poses=[];motion={}
 for f in ff:
  st=runner(f);ht=clap(f)
  poses.append(np.stack([flatten(S,st),flatten(H,ht)]))
  mo={}
  for sk,t,scale in [(S,st,SS),(H,ht,HS)]:
   lm=landmarks(sk,t,scale)
   mo[sk.hero]={k:q.round(5).tolist() for k,q in lm.items()}
   if '--probe' in sys.argv:
    if (sk.h and f in [875,881,883,884,885,886,889]) or (not sk.h and f in [896,897,899,901,903,905,908,910,912,914,915,916,917,918]):
     a=note(f,np.array([lm[k] for k in ['hip','skull','wrist.R','wrist.L','ankle.R','ankle.L']]))
     print(sk.hero[:1],f,'p',np.round(lm['hip'],2),'px',a.round().astype(int).ravel(), 'Wr',lm['wrist.R'].round(2) if sk.h else '')
  motion[str(f)]=mo
 np.savez_compressed(SRC/'clap.npz',frames=ff,poses=np.stack(poses))
 (SRC/'clap-markers.json').write_text(json.dumps(motion))
 print('S16',np.shape(poses))
if __name__=='__main__':solve()
