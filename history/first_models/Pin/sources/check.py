"""Consult captured segmentation against posed weighted points, not render data."""
from coverage import *
motion=np.load(ART/'motions.npy');props=json.loads((ART/'timing.json').read_text())['actors']
actors=[Proxy(s.hero) for s in [S,H]]
def t(j,f):
    return dict(zip(props[j]['bones'],motion[j,f-F0]))
def chart(f):
    data=[]
    for j in (0,1):data.extend(sample(actors[j],t(j,f)))
    return draw(f,data)
if __name__=='__main__':
    fs=[int(n) for n in sys.argv[1:]] if len(sys.argv)>1 else [2933,2977,3025,3074]
    images=[]
    for f in fs:
        im=chart(f);cv.imwrite(str(CACHE/f'check_{f}.png'),im)
        images.append(cv.resize(im,(733,307),interpolation=cv.INTER_AREA))
    cv.imwrite(str(CACHE/'check.png'),np.vstack(images))
