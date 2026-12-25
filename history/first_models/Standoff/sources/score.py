"""Per-frame registration diagnostics; requires the local working mattes, no RGB."""
from rig_spec import *
import cv2 as cv,json,csv
cv.setNumThreads(1)
F=np.unpackbits(np.load(OUT/'native_coverage.npy'),axis=-1)
kernel=cv.getStructuringElement(cv.MORPH_ELLIPSE,(7,7))
def audit(mask,ref):
    m=cv.morphologyEx(mask,cv.MORPH_CLOSE,kernel).astype(bool)
    overlap=(m&ref).sum()/max((m|ref).sum(),1)
    return float(overlap)
out=[];working=json.loads((ROOT/'sources/performance.json').read_text())['cast']
for i,q in enumerate(F):
    f=i+1;ref=cv.imread(str(WORK/'mattes'/f'{f:04}.png'),cv.IMREAD_GRAYSCALE)
    row=[f]
    for j in (0,1):
        score=audit(q[j,:len(ref)],ref==j+1)
        xyz=np.array(working[j]['frames'][i]['world'])
        row.extend([round(score,6),*np.round(xyz[8:10,2],5).tolist(),*np.round(xyz[12:14,2],5).tolist()])
    out.append(row)
dest=ROOT/'proofs'/'registration.csv'
with dest.open('w',newline='') as p:
    g=csv.writer(p);g.writerow(['frame']+[a+'_'+b for a in ('Spider','Hulk') for b in ('matte_iou','wrist_L_z','wrist_R_z','ankle_L_z','ankle_R_z')]);g.writerows(out)
for j,a in enumerate(['Spider-Man','Hulk']):
    vals=np.array(out)[:,j*5+1]
    print(a,'sparse surface overlap against source matte (min/10th/median/90th/max)',np.round(np.percentile(vals,[0,10,50,90,100]),3),'hero',round(vals[84],3))
