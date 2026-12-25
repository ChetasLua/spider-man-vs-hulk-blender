"""Report sampled color agreement of a physical render vs the supplied source. No image generation here."""
import cv2,numpy as np,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
cv2.setNumThreads(1)
def vis(x):return ' '.join('%3d'%int(round(p)) for p in x)
def main(folder,frames):
 c=cv2.VideoCapture(str(ROOT.parent.parent/'work/analysis_960.mp4'),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,1])
 for f in frames:
  c.set(cv2.CAP_PROP_POS_FRAMES,f-1);ok,a=c.read()
  filename=ROOT/(folder+'-%04d.png'%f);b=cv2.imread(str(filename))[:,:,::-1].astype('float32')
  a=cv2.resize(a[69:471,:,::-1],(b.shape[1],b.shape[0]),interpolation=cv2.INTER_AREA).astype('float32')
  m=cv2.imread(str(ROOT/('Review/Actor/%04d.png'%f)),cv2.IMREAD_UNCHANGED)
  mask=cv2.resize(m[276:1884,:,3],(b.shape[1],b.shape[0]),interpolation=cv2.INTER_AREA)
  inside=cv2.erode((mask>127).astype('uint8'),np.ones((9,9),np.uint8))>0
  outside=cv2.erode((mask<127).astype('uint8'),np.ones((9,9),np.uint8))>0
  y,x=np.mgrid[:a.shape[0],:a.shape[1]]
  x=x/a.shape[1];y=y/a.shape[0];r,g,bl=a.transpose(2,0,1)
  center=inside&(x>.275)&(x<.745)
  eyes=center&(g>r*1.07)&(g>30)
  rim=center&(g>r*1.03)&(g<=30)
  print('Frame',f)
  h=(123. if f in (1959,1984) else 294.)+x*960*.252
  ranges=[('Actor',inside),('Left',center&(x<.414)&~eyes&~rim),('Right',center&(x>.555)&~eyes&~rim),('Face',center&(x>=.414)&(x<=.555)&~eyes&~rim),('Bezel',rim),('Far lens',eyes&(x>.499)),('Near lens',eyes&(x<.499)),('Shoulder',inside&~center),('Sky',outside&(y*402<h-9)),('City',outside&(y*402>h+8)),('Total',x>=0)]
  for label,k in ranges:
   if np.count_nonzero(k)<8:continue
   print(' %-9s %7d'% (label,np.count_nonzero(k)),vis(a[k].mean(axis=0)),'vs',vis(b[k].mean(axis=0)),'MAE %5.2f'%float(np.abs(a[k]-b[k]).mean()))
 c.release()
if __name__=='__main__':main(sys.argv[1],[int(f) for f in sys.argv[2:]])
