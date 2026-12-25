from pathlib import Path
import cv2 as c,numpy as np
src=sorted(Path('/tmp/R2-Orbit').glob('probe_*.png'));assert len(src)==9
views=[c.resize(c.imread(str(p)),(480,200),interpolation=c.INTER_AREA) for p in src]
b=np.vstack([np.hstack(views[k:k+3]) for k in (0,3,6)])
assert c.imwrite('critique/OffAxis/OrbitTest.jpg',b,[1,95])
print('NINE',round(b.mean(),1),round(b.std(),1))
