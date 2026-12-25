"""Recover one clean concrete albedo patch from f471 of the attached 4K source.
Usage: python swatch.py /path/to/attached/film.mp4. No imagery from the fight or the hero object is retained."""
from pathlib import Path
import cv2,sys,numpy as np
dest=Path(__file__).resolve().parent/'reference'
f=cv2.VideoCapture(sys.argv[1],cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,2]);f.set(cv2.CAP_PROP_POS_FRAMES,470)
ok,pix=f.read();assert ok;f.release()
# A small patch of wet rubble only, rectify the plate of concrete into tile coordinates.
patch=np.float32([[1660,300],[3714,300],[3832,1813],[915,1813]])
sq=np.float32([[0,0],[1999,0],[1999,1599],[0,1599]])
q=cv2.warpPerspective(pix,cv2.getPerspectiveTransform(patch,sq),(2000,1600))
q=cv2.convertScaleAbs(q,alpha=1.664,beta=4.3)
cv2.imwrite(str(dest/'Gravel.jpg'),q,[cv2.IMWRITE_JPEG_QUALITY,95])

