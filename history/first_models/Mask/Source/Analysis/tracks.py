"""Dense iterative forward/backward LK, mapped to homologous mesh control points & web node tracks."""
from solve import *
from pathlib import Path
def gray(i):
 im=cv2.imread('study/ref_%d.png'%i)
 crop=im[:,860:2980]
 small=cv2.resize(crop,None,fx=.625,fy=.625,interpolation=cv2.INTER_AREA)
 small=(np.power(small.astype(np.float32)/255,.6)*255).astype(np.uint8)
 b,g,r=cv2.split(small)
 # differentiates dark red panels from black piping, retains lens transitions
 Y=cv2.addWeighted(cv2.cvtColor(small,cv2.COLOR_BGR2GRAY),.45,r,.55,0)
 return cv2.createCLAHE(clipLimit=2.2,tileGridSize=(20,16)).apply(Y)
def pair(a,b,old,hint=None):
 off=np.array([55.,0.]).astype('float32')
 args=dict(winSize=(39,39),maxLevel=3,criteria=(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,24,.015))
 p1=(np.array(old,dtype='float32')+off)*2.5
 p2=None if hint is None else (np.array(hint,dtype='float32')+off)*2.5
 new,st,e=cv2.calcOpticalFlowPyrLK(a,b,p1,p2,flags=cv2.OPTFLOW_USE_INITIAL_FLOW if hint is not None else 0,**args)
 back,st2,err2=cv2.calcOpticalFlowPyrLK(b,a,new,p1.copy(),flags=cv2.OPTFLOW_USE_INITIAL_FLOW,**args)
 quality=np.maximum(.03,np.exp(-(.6*np.linalg.norm(back-p1,axis=1))**1.5)*np.exp(-.5*(np.minimum(50,e[:,0])/21)**2))*st[:,0]*st2[:,0]
 return new/2.5-off,quality
def stabilize(frames,tr,lm,f):
 aligned=project(mirror(lm),tr,f)
 tracked=np.zeros_like(aligned)
 conf=np.zeros_like(aligned[...,0])
 for si,(fr,to) in enumerate(zip(KEYS[:-1],KEYS[1:])):
  start=fr-1959;end=to-1959
  def roll(forward):
   s,t,j=(start,end,si) if forward else (end,start,si+1)
   step=1 if forward else -1
   observed=BASE[j].copy()
   observed[WEIGHT[j]<=.1]=aligned[s][WEIGHT[j]<=.1]
   scores=WEIGHT[j].copy()
   tracks=[observed]; ratings=[scores.copy()]
   for n in range(s,t,step):
    guess=aligned[n+step]-aligned[n]+observed
    estimate,quality=pair(frames[n],frames[n+step],observed,guess)
    surprise=np.linalg.norm(estimate-guess,axis=-1)
    allowed=18 if si==0 else 9
    rejected=(quality<.08)|(surprise>allowed)
    estimate[rejected]=guess[rejected]
    scores*=np.maximum(.1,quality)**.38
    scores[rejected]*=.15
    observed=estimate
    tracks.append(estimate);ratings.append(scores.copy())
   return (np.stack(tracks)[::step],np.stack(ratings)[::step])
  fw,fq=roll(True);bw,bq=roll(False)
  diff=np.linalg.norm(fw-bw,axis=-1)
  for i in range(end-start+1):
   x=i/(end-start)
   if i==0 or i==end-start:
    a=si+int(i==end-start)
    tracked[i+start]=BASE[a]
    conf[i+start]=WEIGHT[a]
    continue
   fa=fq[i]*(1-x);ba=bq[i]*x
   tracked[i+start]=(fw[i]*fa[:,None]+bw[i]*ba[:,None])/np.maximum((fa+ba)[:,None],1e-6)
   consistency=np.exp(-.5*(diff[i]/5.)**2)*np.minimum(1,ba*fa*1200)
   conf[i+start]=np.clip(np.maximum(fa,ba)+consistency*np.minimum(fa,ba)*1.6,.0,.95)
   conf[i+start]*=np.where(np.minimum(fa,ba)<.05,.82, np.maximum(.25,consistency**.4))
 return tracked,conf

if __name__=='__main__':
 bundle=np.load("study/bundle.npz")
 tr=PCH(KEYS,bundle['tr'])(FRAMES);lm=bundle['lm'];f=float(bundle['f'])
 ims=[gray(i) for i in FRAMES]
 for it in range(2):
  pts,weights=stabilize(ims,tr,lm,f)
  sel=np.isin(FRAMES,KEYS)
  weights[~sel]*=.64
  tr,lm,f=fit(pts,weights,tr,lm,f)
 assess(tr,lm,f,pts,weights)
 check(tr,lm,f,pts,weights)
 np.savez("study/flow.npz",xy=pts,w=weights,tr=tr,lm=lm,f=f)

