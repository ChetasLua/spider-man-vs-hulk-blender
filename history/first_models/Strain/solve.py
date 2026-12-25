"""Fit the Mask study to the S56 cranial silhouettes and optical centroids.
Measurements: (visible shell left, top, right, chin), eye R,L, pitch,yaw,roll degrees.
Unseen lenses are inferred; shot-specific offsets for blurred instants are deliberate.
"""
import os
os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1',MKL_NUM_THREADS='1')
from guide import *
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from scipy.ndimage import gaussian_filter1d as smooth
from scipy.ndimage import binary_fill_holes
F=1328.
S=.000814
FIT=np.array([
[274,175,478,452,296,356,365,333,23,36,-14],
[275,164,484,447,293,361,365,329,23,36,-15],
[280,150,496,444,300,347,379,326,25,32,-13],
[305,132,524,430,331,328,419,307,25,26,-11],
[350,94,558,377,402,275,500,248,20,-4,-15],
[387,12,605,302,478,207,581,166,17,-26,-21],
[415,-34,647,259,536,153,633,118,13,-27,-22],
[431,-51,657,248,545,134,638,99,9,-26,-23],
[420,-45,632,244,507,132,608,97,12,-22,-18],
[409,-21,612,277,470,163,569,118,14,-15,-20],
[400,22,613,333,453,216,557,176,20,-7,-20],
[393,78,610,387,444,274,555,237,20,1,-16],
[382,117,594,425,426,315,525,283,19,9,-17],
[370,143,577,439,400,332,491,302,18,18,-15],
[364,148,574,429,387,323,473,297,17,27,-15],
[365,132,574,414,385,297,470,271,14,28,-14],
[374,107,580,387,393,262,476,240,13,27,-14],
[386,86,589,371,404,249,479,223,11,28,-12],
[391,84,598,375,410,257,483,231,13,28,-13],
[403,101,615,394,414,288,495,262,18,28,-12],
[414,128,634,430,424,322,509,303,21,24,-10],
[424,148,651,456,445,327,537,315,16,23,-7],
[436,151,657,456,468,312,573,300,13,16,-6],
[454,143,671,443,487,295,596,281,8,11,-6],
[456,130,672,433,487,275,599,266,6,11,-5],
[440,116,655,424,469,261,583,253,6,10,-4],
[418,104,638,417,448,248,564,240,5,10,-4],
[398,95,619,407,428,242,545,230,5,9,-5],
[377,95,602,411,406,242,524,228,4,9,-7],
[361,99,592,426,392,248,511,233,5,11,-6],
[354,105,587,435,386,254,506,241,5,10,-6],
[352,106,586,438,384,257,506,244,5,10,-6],
[352,102,588,436,384,253,507,238,5,10,-6],
[358,94,597,427,390,244,514,229,4,10,-6],
[365,88,605,425,399,236,524,222,4,10,-6],
[373,81,614,421,406,228,532,217,3,11,-5],
[374,77,618,414,409,226,535,215,3,11,-5],
[376,75,620,413,411,224,536,213,3,11,-5],
[379,76,623,414,412,224,538,214,3,11,-5],
[381,78,625,418,415,224,541,215,3,11,-4],
[382,81,627,422,415,225,541,217,3,11,-4],
[383,82,628,424,417,225,543,217,3,11,-4],
[385,81,629,424,420,221,547,214,3,10,-4],
[387,78,631,422,423,219,550,212,2,10,-4],
[389,75,633,419,425,217,554,210,2,10,-4]],float)
assert len(FIT)==45
frames=range(2702,2747)
def cam():
 a=cv2.imread(str(WORK/'f2737.png'),0)
 m=np.zeros_like(a);m[78:260,178:370]=255;m[81:314,662:936]=255
 m[93:374,169:311]=255
 p=cv2.goodFeaturesToTrack(a,75,.012,17,mask=m,blockSize=7)
 prev=np.zeros(2,'f')
 offsets={}
 for group in (list(range(2737,2701,-1)),list(range(2738,2747))):
    prev[:]=0.
    for f in group:
        b=cv2.imread(str(WORK/('f%d.png'%f)),0)
        z,st,e=cv2.calcOpticalFlowPyrLK(a,b,p,np.array(p+prev,dtype='f'),winSize=(39,39),maxLevel=3,flags=cv2.OPTFLOW_USE_INITIAL_FLOW)
        disp=(z-p)[:,0]
        v=(st[:,0]==1)&(e[:,0]<24)&(np.linalg.norm(disp-prev,axis=1)<42)
        if v.sum()>=3:
            median=np.median(disp[v],axis=0)
            v=v&(np.linalg.norm(disp-median,axis=1)<6)
            if v.sum()>=3:prev=np.median(disp[v],axis=0)
        offsets[f]=prev.copy()
 return smooth(np.asarray([offsets[f] for f in frames]),.41,axis=0)
def pose(params,V):
 x,y,s,pitch,yaw,roll=params
 rot=Rotation.from_euler('xyz',[pitch,yaw,roll],degrees=True).as_matrix()
 origin=np.array([x-480,y-270,F])/s
 xyz=V@rot.T+origin
 return (xyz[:,:2]/xyz[:,2:])*F+[480.,270.]
if __name__=='__main__':
 data=np.load(BASE.parent/'Mask'/'Source'/'construction.npz')
 head=data['v0'][10].astype('d');raw=np.array([data['v4'][10].mean(0),data['v6'][10].mean(0)]).astype('d')
 body=head[::5]
 visual=cam()
 results=[]
 for f,row,shake in zip(frames,FIT,visual):
    xs,top,xe,bottom,rx,ry,lx,ly,a,b,c=row
    mu=np.array([.5*(xs+xe),top+.532*(bottom-top),.5*((xe-xs)/223.+(bottom-top)/300.),a,b,c])
    def residual(params):
        q=pose(params,body);r=pose(params,raw)
        bounds=[(q[:,0].min()-xs)/4.,(q[:,0].max()-xe)/4.,(q[:,1].min()-top)/(9 if top<70 else 3.),(q[:,1].max()-bottom)/5.]
        return np.r_[bounds,(r-[row[4:6],row[6:8]]).ravel()/[5.,6.,4.5,4.],(params-mu)/[12.,14.,.044,9.,8.,6.5]]
    params=least_squares(residual,mu,max_nfev=40).x
    results.append(params)
 res=np.asarray(results)
 smooth2=smooth(res,.52,axis=0)
 s=smooth2*.636+res*.364
 np.savez(BASE/'reference'/'solve.npz',focal=F,unit=S,fit=FIT,params=s,shake=visual)
 for f,row,params,shake in zip(frames,FIT,s,visual):
    print(f,*np.round(params,2),'track',np.round(shake,1),'lens delta',np.round(pose(params,raw).ravel()-row[4:8],1))

