"""Fit the articulated right palm over the deployed knuckle carriage.
The acquired grip is expressed in GX coordinates, so contact survives the swing.
"""
from common import *
DISTAL=V(-.769,.020,.637);DORSAL=V(.459,.775,.434)
BASE=localframe(DISTAL,DORSAL,-1)
ORIGIN=V(.248,0,0)
def unpack(p):
    return R(*p[:3])@BASE,p[3:6],p[6:11],p[11],p[12:15]
def roundbox(q,center,extent,r):
    v=np.abs(q-np.array(center))-np.array(extent)+r
    return np.linalg.norm(np.maximum(v,0),axis=1)+np.minimum(0.,np.max(v,axis=1))-r
def signed(q):
    # Metric approximation of the deployed carriage: a rounded crown and a
    # shallower sleeve. X is the punch axis, Z the dorsal display.
    a=roundbox(q,[.243,0,0],[.079,.079,.074],.024)
    b=roundbox(q,[.108,0,0],[.115,.064,.065],.020)
    return np.minimum(a,b)
def dots(curls,thumb,bias):
    pts=[];r=[];labels=[]
    for v,width,radius in [(.032,.04,.076),(.112,.060,.061),(.171,.065,.055),(.194,.064,.042)]:
        for y in [-width,0.,width]:
            pts.append([0,y*H.hand_scale,v*H.hand_scale]);r.append(radius*H.hand_scale);labels.append(0)
    for j,nm in enumerate(['Index','Middle','Ring','Little','Thumb']):
        for i,(k,q,p,e) in enumerate(finger_local(H,-1,nm,curls[j],.7,thumb,bias)):
            for d in (.0,.34,.67,1.):
                pts.append(p+(e-p)*d);labels.append(j+1)
                r.append([.024,.0248,.0236,.0204,.0317][j]*H.hand_scale*(1.-(i+d)*.049))
    return np.array(pts),np.array(r),np.array(labels)
def fit(p,rest,sigma,debug=False):
    ori,c,curls,thumb,bias=unpack(p)
    q,r,label=dots(curls,thumb,bias)
    v=((q-c)@ori.T)*HS+ORIGIN
    d=signed(v)-r*HS
    mins=np.array([d[label==j].min() for j in range(6)])
    tip=np.array([d[label==j][-1] for j in range(1,6)])
    wrist=ORIGIN-HS*ori@c
    if debug:
        print('handle',np.round(p,5),'wrist',np.round(wrist,4),'nearest mm',(mins*1000).round(1),'tip mm',(tip*1000).round(1))
    return np.r_[np.minimum(d+.0006,0)/.0013,(mins-.0007)/np.array([.003,.003,.003,.004,.005,.005]),np.maximum(tip-.014,0)/.023,
                 (wrist-[.465,.077,-.125])/[.044,.082,.057],(p-rest)/sigma]
def solve():
    init=np.array([0,0,0,-.13,.0,.177,.67,.69,.7,.72,.76,4.,-3.,0.,0.])
    sigma=np.array([18,16,15,.019,.022,.023,.14,.16,.17,.17,.18,13,17.,13.,9.])
    lo=init-sigma*2.1;hi=init+sigma*2.1;hi[6:11]=.97;lo[6:11]=.32
    fit(init,init,sigma,True)
    candidates=[]
    for start in [init,init+np.array([15.,-13.,9.,0.,-.014,.011,-.12,-.11,-.12,-.1,-.06,0,0,0,0])]:
        opt=least_squares(fit,start,args=(init,sigma),bounds=(lo,hi),max_nfev=120,ftol=1e-6)
        print('cost',opt.cost,flush=True);fit(opt.x,init,sigma,True);candidates.append(opt)
    best=min(candidates,key=lambda m:m.cost).x
    np.save(ART/'grip.npy',best);return best
if __name__=='__main__':solve()
