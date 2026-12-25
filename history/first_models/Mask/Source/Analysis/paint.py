"""Extract actor-only native-resolution color pages. No city, sky, audio or movie dependency."""
from solve import *
from matter import get
from pathlib import Path
Path("Paint").mkdir(exist_ok=True)
for i in FRAMES:
 p=4*(get(i)+[270,0])
 image=cv2.imread("study/ref_%s.png"%i)
 matte=np.zeros(image.shape[:2],np.uint8)
 cv2.fillPoly(matte,[np.rint(p).astype(np.int32)],255)
 # Seed a four-pixel guard strip at the limb to avoid projecting sky on a grazing triangle.
 clean=cv2.erode(matte,np.ones((5,5),np.uint8))
 line=cv2.subtract(clean,cv2.erode(clean,np.ones((3,3),np.uint8)))
 # nearest boundary queries limited to a narrow ring
 from scipy.spatial import cKDTree
 y,x=np.nonzero(line)
 tree=cKDTree(np.stack([x,y],axis=1))
 ay,ax=np.nonzero(cv2.dilate(matte,np.ones((65,65),np.uint8))>clean)
 dist,arg=tree.query(np.stack([ax,ay],axis=1),workers=2)
 image[clean==0]=0
 image[ay,ax]=image[y[arg],x[arg]]
 cv2.imwrite('Paint/Colour.%04d.png'%(i-1958),image,[cv2.IMWRITE_PNG_COMPRESSION,3])
 print('Color page',i,flush=True)

