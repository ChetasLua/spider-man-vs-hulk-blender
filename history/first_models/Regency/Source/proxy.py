from pathlib import Path
import cv2, numpy as np
ROOT=Path(__file__).resolve().parents[1]
p=ROOT/'scratch/plates'
p.mkdir(exist_ok=True,parents=True);cv2.setNumThreads(1)
c=cv2.VideoCapture(str(ROOT.parents[1]/'state/Fight.mp4'),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,2])
assert c.isOpened()
c.set(cv2.CAP_PROP_POS_FRAMES,874)
for f in range(875,1035):
 ok,a=c.read();assert ok
 a=cv2.resize(a[276:1884],(760,318),interpolation=cv2.INTER_AREA)
 cv2.imwrite(str(p/(str(f)+'.jpg')),a,[cv2.IMWRITE_JPEG_QUALITY,96])
print('read',f)
