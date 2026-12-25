"""Quality checks for the separate moving-camera proof."""
from measure import *
cap=cv.VideoCapture('delivery/Camera_Studies_4K.mp4')
n=round(cap.get(cv.CAP_PROP_FRAME_COUNT))
assert cap.isOpened() and [int(cap.get(k)) for k in (3,4)]==[3840,2160] and abs(cap.get(5)-24000/1001)<.0001
refs=json.load(open('critique/OffAxis/Orbit.json'))
stages=json.load(open('critique/Full_3D_audit.json'))['stages']
assert n==sum(len(v['frames']) for v in refs) and len(refs)==3
for v in refs:
    assert stages[v['stage']]['sha256']==v['sha256'] and len(set(t['yaw'] for t in v['frames']))==n//3
i=0;hold=None;gaps=[];images=[];means=[];chunk=n//3
while True:
    ok,v=cap.read()
    if not ok:break
    assert v.shape==(2160,3840,3)
    if i%chunk in [0,chunk//2,chunk-1]:images.append(cv.resize(v,(512,288),interpolation=cv.INTER_AREA))
    m=cv.resize(v[280:1880],(288,120),interpolation=cv.INTER_AREA);means.append(cv.mean(m)[1])
    if i%chunk:gaps.append(cv.absdiff(m,hold).mean())
    hold=m;i+=1
cap.release()
assert i==n and min(means)>8 and max(means)<245 and min(gaps)>.016 and len(images)==9
im=np.vstack([np.hstack(images[k:k+3]) for k in (0,3,6)])
assert cv.imwrite('critique/OffAxis/MovingCamera.jpg',im,[1,96])
report=dict(frames=i,shots=[x['stage'] for x in refs],dimensions=[3840,2160],minimum_change=round(float(min(gaps)),4),
            hash=digest(Path('delivery/Camera_Studies_4K.mp4')),note='Three frozen poses with a moving camera and temporary neutral material override. Separate from the fight.')
Path('critique/OffAxis/Camera_check.json').write_text(json.dumps(report,indent=1))
print('ORBIT_VERIFIED',report,flush=True)
