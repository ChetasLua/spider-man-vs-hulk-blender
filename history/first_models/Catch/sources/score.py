"""Quantify independent silhouettes, registration and shaft proximity. No color input."""
import csv,sys
from common import *
import cv2 as cv
from scipy.spatial import cKDTree
cv.setNumThreads(1)
ref=np.unpackbits(np.load(CACHE/'native_coverage.npy'),axis=-1)
meta=json.loads((ART/'timing.json').read_text())
def score(pm,src):
    raw=cv.morphologyEx(pm,cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_ELLIPSE,(7,7))).astype(bool)
    return np.sum(raw&src)/max(1,np.sum(raw|src))
d=HOME/'proofs' if '--final' in sys.argv else CACHE
d.mkdir(exist_ok=True)
frames=[]
for i,m in enumerate(ref):
    f=START+i;source=cv.imread(str(PROJ/'work'/'mattes'/f'{f:04}.png'),0)
    row=[f]
    for j in (0,1):
        overlap=score(m[j,:len(source)],source==j+1)
        row.append(round(float(overlap),6))
    row.append(round(float(score((m[0]|m[1])[:len(source)],source>0)),6))
    row.extend(meta['actors'][0]['frames'][i]['xy']['crown']);frames.append(row)
with (d/'registration.csv').open('w',newline='') as p:
    w=csv.writer(p);w.writerow(['frame','SpiderMan_matte_iou','Hulk_matte_iou','pair_matte_iou','crown_px_x','crown_px_y']);w.writerows(frames)
for j,name in enumerate(['Spider-Man','Hulk','combined']):
    x=np.array(frames)[:,j+1]
    print(name,'min/p10/p50/p90/max',np.round(np.percentile(x,[0,10,50,90,100]),3),'hero',round(x[20],3))
archive=np.load(CACHE/'interface.npz');parts=json.loads(str(archive['parts']));v=archive['module'];mask=[]
for name,n in parts:mask.extend(['spatter' not in name.lower()]*n)
module=v[np.array(mask)];surface=cKDTree(module)
groups=archive['groups'];digits=np.char.partition(groups,'.')[:,0]
data=dict(method='Closest sampled vertex pairs at the deployed crown in GX space. This is not a signed collision test. Millimeters.',frames={})
for f in [2676,2677,2678,2687,2701]:
    hand=np.load(CACHE/f'hand{f}.npy');dist=surface.query(hand)[0]
    rec=dict(nearest=round(float(dist.min())*1000,3),within_4mm=int(np.sum(dist<.004)),parts={})
    for key in ['Hand','Index','Middle','Ring','Little','Thumb']:
        selected=dist[digits==key];rec['parts'][key]=round(float(selected.min())*1000.,3)
    data['frames'][f]=rec
data['opposite_hand_mm']={}
for f in range(2685,2692):
    v=np.load(CACHE/f'brace{f}.npz');tree=cKDTree(v['other'])
    data['opposite_hand_mm'][f]=round(float(tree.query(v['free'])[0].min()*1000),3)
print('Grip sample',data['frames'][2687])
print('Brace progression',data['opposite_hand_mm'])
(d/'interface.json').write_text(json.dumps(data,indent=2)+'\n')
