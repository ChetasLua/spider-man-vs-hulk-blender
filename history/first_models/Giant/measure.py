"""Measure only the one registered instant; no inference of motion quality."""
import cv2,numpy as np,json
from pathlib import Path
B=Path(__file__).resolve().parent
cv2.setNumThreads(3)
source=cv2.imread(str(B/'reference'/'3295.png'))
plate=cv2.imread(str(B/'proof'/'01_MATCH.png'),cv2.IMREAD_UNCHANGED)
assert source.shape==(2160,3840,3)
assert plate.shape==(2160,3840,4)
alpha=plate[:,:,3]
delta=cv2.absdiff(plate[:,:,:3],source)
def score(mask):
    vals=delta[mask].astype('f')
    return {'pixels':int(len(vals)), 'RGB_MAE_of_255':round(float(vals.mean()),5),
        'RGB_RMSE_of_255':round(float(np.sqrt(np.mean(vals**2))),5),
        'RGB_channel_absdiff_P99':float(np.percentile(vals,99)),
        'exact_pixel_fraction':round(float(np.mean(np.max(vals,axis=1)==0)),6)}
y,x=np.ogrid[:2160,:3840]
active=(y>=278)&(y<1882)
face=active & (y>=344) & (y<1740) & (x>=1200) & (x<2352)
assert np.all(alpha[face]==255)
valid=active & (alpha==255)
report={'registered_frame_one_based':3295, 'source':'reference/3295.png',
  'render':'proof/01_MATCH.png', 'method':'Per-channel absolute errors on the same source instant used for UV exposure. No alternate-view, motion, background or independent fidelity claim.',
  'central_face_ROI_xyxy_halfopen':[1200,344,2352,1740], 'central_face':score(face),
  'fully_opaque_bust_in_active_region':score(valid),
  'active_region_fully_opaque_fraction':round(float(valid.sum()/(3840*1604)),6)}
(B/'proof'/'registration.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))

