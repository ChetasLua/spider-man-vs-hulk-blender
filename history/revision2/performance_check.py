"""Independent comparison of the performance retake; no data enters Blender."""
from measure import *
ff=[3132,3143,3175,3187]
d=Path('critique/Alternates');p=Path('/tmp/Probe66')
src=index('Original');old=index('Revised')
def crop(b):
    y,x=b.shape[:2]
    if (x,y)==(3840,1600): return b
    top=(y-round(x*5/12))//2;return b[top:top+round(x*5/12)]
def read(f):
    v=crop(cv.imread(str(p/('%04d.png'%f))))
    return cv.resize(v,(480,200),interpolation=cv.INTER_AREA)
def mae(x,y):return np.abs(cv.cvtColor(x,cv.COLOR_BGR2GRAY).astype('f')-cv.cvtColor(y,cv.COLOR_BGR2GRAY).astype('f')).mean()
for f in ff:print('PROBE',f,mae(src[f-1],old[f-1]),mae(src[f-1],read(f)))
cv.imwrite(str(d/('Pass'+sys.argv[1]+'.jpg')),np.vstack([np.hstack([src[f-1],old[f-1],read(f)]) for f in ff]),[1,97])
