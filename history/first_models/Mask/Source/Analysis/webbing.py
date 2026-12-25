"""Raised black web inlays on a closed cowl surface. Units parametrized by longitude and superior height."""
from surface import *
from scipy.interpolate import CubicSpline
# Face nodes measured at reference; hidden occipital fabric continues the observed panel logic.
P={
 'A':(0,-144.4),'B':(.73,-124.8),'C':(0,-91.6),'D':(.327,-77.9),'F':(0,-30.3),'G':(.116,-27.6),
 'H':(.075,-6.1),'I':(.244,48.05),'J':(.525,100.55),'K':(.456,37.55),'L':(.831,79.92),
 'M':(1.087,32.5),'T':(1.069,-88.7),'U':(.146,-16.72),'X':(1.502,-101.6),
 'Y':(1.076,-24.65),'Z':(1.468,-23.35),'Q':(1.410,50.48),
 'AB':(.36,-137.0),'CD':(.163,-82.7),'DE':(.503,-54.42),'BT':(.98,-77.3),
 'FG':(.061,-28.75),'HH':(0,-7.6),'HP':(.158,16.76),'UV':(.324,13.45),
 'IK':(.359,42.17),'IJ':(.349,73.7),'JJ':(0,100.4),'II':(0,46.04),
 'KL':(.616,58.82),'LM':(.951,55.5),'MU':(.708,8.74),'KU':(.59,9.),
 'QN':(1.642,97.),'LN':(1.132,115.4),'JN':(.79,131.7),'RN':(2.206,86.),
 'XT':(1.24,-96.0),'EY':(.96,-24.3),'YT':(1.095,-51.0),'GU':(.163,-22.2),
 'P0':(0,-159.185),'P1':(np.pi,-159.185),'P2':(np.pi,-126.),'P3':(np.pi,-73.5),
 'P4':(np.pi,-16.5),'P5':(np.pi,40.),'P6':(np.pi,78.4),
 'SC':(1.64,-144.68),'R0':(2.36,-123.4),'R1':(2.53,-78.0),'R2':(2.59,-19.5),
 'R3':(2.61,40.6),'R4':(2.56,79.9),'RX':(1.99,-90.8),'RY':(2.04,-21.35),'RZ':(2.077,40.),
}
CHAINS=[
 # winding top / rear
 ('F C A P0 P1 P2 P3 P4 P5 P6',3.22,False),
 ('G D B SC R0 R1 R2 R3 R4',3.12,True),
 ('A AB B BT',2.55,True), ('C CD D DE',2.83,True),
 ('F FG G GU',2.90,True),('U H HH',2.62,True),('H HP I IJ J JN',3.23,True),
 ('U UV K KL L LN',2.95,True),('KU K IK I II',2.86,True),('MU M',2.86,True),
 ('JJ J L LM M Y YT T',2.82,True),('EY Y Z RY R2 P4',2.67,True),
 ('BT T XT X RX R1 P3',2.69,True), ('SC X Z Q QN',2.75,True),
 ('M Q RZ R3 P5',2.57,True),('R0 RX RY RZ RN',2.81,True),('R0 P2',2.87,True),
 ('LN QN RN R4 P6',2.50,True),
]
def passcurve(obj,uv,spacing=2.38):
 # spherical path: avoids a seam at the crown or the back of the skull
 u,y=np.array(uv).T
 v=obj.v(y)
 s=np.stack([np.sin(u)*np.cos(v),np.sin(v),-np.cos(u)*np.cos(v)],axis=-1)
 keep=np.r_[True,np.linalg.norm(np.diff(s,axis=0),axis=1)>.002]
 ss=s[keep]
 absc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(ss,axis=0),axis=1))]
 n=max(6,round(136*absc[-1]/spacing))
 seq=np.linspace(0,absc[-1],n)
 curve=unit(CubicSpline(absc,ss,axis=0,bc_type='natural')(seq))
 ua=np.arctan2(curve[:,0],-curve[:,2])
 ya=obj.y(np.arcsin(np.clip(curve[:,1],-1.,1.)))
 return ua,ya
def tube(xyz,normal,width,thick=.83):
 tangent=unit(np.gradient(xyz,axis=-2))
 across=unit(np.cross(normal,tangent))
 outward=unit(np.cross(tangent,across))
 # molded diamond-pill profile with a slightly worn bevel
 around=np.array([[.0,.96],[.68,.91],[.86,.74],[.99,.36],[1.,-.26],
                  [.62,-.64],[0.,-.71],[-.62,-.64],[-1.,-.26],[-.99,.36],[-.86,.74],[-.68,.91]])
 return xyz[...,None,:]+.5*width*around[:,0,None]*across[...,None,:]+around[:,1,None]*thick*outward[...,None,:]
def webbings(obj):
 for i,(chain,width,both) in enumerate(CHAINS):
  for side in ([-1,1] if both else [1]):
   points=[P[name] for name in chain.split()]
   u,y=passcurve(obj,points)
   u*=side
   center=obj.raw(u,y)
   n=obj.normal(u,y)
   yield chain,side,tube(center+n*(.14+.035*(i%2)),n,width,thick=.925)
if __name__=='__main__':
 from optics import Eyes
 loft,tr,lm,f=read()
 eyes=Eyes(loft,tr,f)
 lines=[[k[:,0] for _,_,k in webbings(loft)]]
 visualize(loft,tr,lm,f,sheets=lines+eyes.lines(),file='study/web.jpg')

