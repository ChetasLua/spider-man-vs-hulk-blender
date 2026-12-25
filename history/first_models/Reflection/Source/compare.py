"""Compute registration-only RGB error against the uploaded UHD file; no plate used by the renderer."""
from view import *
import cv2,sys,csv
cv2.setNumThreads(1)
proofs={3217:'3217-Eye',3348:'3348-Pressure',3429:'3429-Reflection'}
cols=('frame','region','sample_count','opaque_percent','rgb_exact_percent','all_channels_within_2_percent','mae_8bit','max_error_8bit')
def measure(f,ref,rendered,tag,roi=None):
 if roi is None:roi=np.s_[280:1880,:]
 a=ref[roi];b=rendered[roi]
 z=cv2.absdiff(a,np.ascontiguousarray(b[:,:,:3]))
 m=z.max(axis=-1)
 return (f,tag,m.size,round(100.*np.mean(b[:,:,3]==255),6),round(100.*np.mean(m==0),6),
         round(100.*np.mean(m<=2),6),round(float(z.mean()),7),int(m.max()))
def run():
 dest=ROOT/'Review';out=[]
 cap=cv2.VideoCapture(str(FILE),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,1]);assert cap.isOpened()
 for f,tag in proofs.items():
  p=dest/(tag+'.png')
  if not p.exists() and '--available' in sys.argv:continue
  render=cv2.imread(str(p),cv2.IMREAD_UNCHANGED)
  assert render is not None and render.shape==(2160,3840,4),p
  cap.set(cv2.CAP_PROP_POS_FRAMES,f-1);ok,ref=cap.read();assert ok
  assert np.all(render[:280,:,3]==0) and np.all(render[1880:,:,3]==0)
  out.append(measure(f,ref,render,'active aperture'))
  if f==3217:out.append(measure(f,ref,render,'iris and transmission',np.s_[724:1252,1808:2336]))
  if f==3429:out.append(measure(f,ref,render,'reflected face',np.s_[304:1296,1940:2800]))
  if f==3348:out.append(measure(f,ref,render,'grip and cowl',np.s_[368:1696,1720:3280]))
 cap.release()
 with (dest/'Registration.csv').open('w',newline='') as fp:
  w=csv.writer(fp);w.writerow(cols);w.writerows(out)
 print(*cols)
 for row in out:print(*row)
if __name__=='__main__':run()

