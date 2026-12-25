"""Verify every 4K actor page against the local source, not the paint image. No re-encoding."""
import csv, json, sys, os
from pathlib import Path
for k in ('VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[k]='2'
import cv2,numpy as np
cv2.setNumThreads(2)
ROOT=Path(__file__).resolve().parent
if ROOT.name=='Source':ROOT=ROOT.parent
FOLDER=ROOT/'Review'/'Actor'
STUDY=ROOT/'study'
CONT=STUDY if (STUDY/'contour_1969.npz').exists() else ROOT/'Source'/'Analysis'/'study'
def score(f,ref):
 path=FOLDER/('%04d.png'%f)
 raw=cv2.imread(str(path),cv2.IMREAD_UNCHANGED)
 assert raw is not None and raw.shape==(2160,3840,4),path
 alpha=raw[...,3]
 assert alpha[:279].max()==0 and alpha[1881:].max()==0,path
 im=raw[280:1880]
 a=im[...,3]>127
 b=cv2.erode(im[...,3],np.ones((25,25),'uint8'))==255
 points=np.load(CONT/('contour_%s.npz'%f))['points']+[270,0]
 coverage=np.zeros((3200,7680),np.uint8)
 cv2.fillPoly(coverage,[np.rint(points*8.-.5).astype('int32')],255)
 source=cv2.resize(coverage,(3840,1600),interpolation=cv2.INTER_AREA)>127
 inside=b & (cv2.erode(source.astype('uint8'),np.ones((25,25),'uint8'))!=0)
 d=im[inside,:3].astype('float32')-ref[inside].astype('float32')
 mae=float(np.abs(d).mean())
 psnr=float(-10*np.log10(max(1e-12,(d*d).mean())/(255**2)))
 exact=float(np.mean(np.all(d==0,axis=1)))*100
 iou=float((source&a).sum()/(source|a).sum())*100
 return {'source_frame':f,'width':3840,'height':2160,'interior_pixels':int(inside.sum()),
  'exact_RGB_percent':round(exact,5),'mean_abs_8bit_channel_error':round(mae,6),'PSNR_dB':round(psnr,3),'fitted_matte_IoU_percent':round(iou,5)}
def run():
 full=(STUDY/'ref_1969.png').exists()
 if not full:
  src=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT.parents[2]/'Spider-Man-vs-Hulk_4K_QuickTime.mp4'
  cap=cv2.VideoCapture(str(src))
  assert cap.isOpened(),src
  cap.set(1,1958)
 rows=[]
 for f in range(1959,1985):
  if full: ref=cv2.imread(str(STUDY/('ref_%s.png'%f)))
  else:
   ok,frame=cap.read();assert ok;ref=frame[280:1880]
  rec=score(f,ref);rows.append(rec)
  print(f,*list(rec.values())[-4:],flush=True)
 with open(ROOT/'Review'/'Verification.csv','w',newline='') as stream:
  writer=csv.DictWriter(stream,fieldnames=rows[0].keys());writer.writeheader();writer.writerows(rows)
 for field in list(rows[0])[-4:]:
  values=[row[field] for row in rows]
  print(field,'min, mean, max',np.round([min(values),np.mean(values),max(values)],6))
 assert len(rows)==26
 assert min(row['exact_RGB_percent'] for row in rows)>95.0
 assert min(row['fitted_matte_IoU_percent'] for row in rows)>98.8
if __name__=='__main__':run()

