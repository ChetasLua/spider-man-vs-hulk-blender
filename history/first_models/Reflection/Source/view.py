"""Film gate and measured image-motion utilities for the final intercut."""
from pathlib import Path
import json,math,numpy as np
SRC=Path(__file__).resolve().parent;ROOT=SRC.parent
PROXY=ROOT.parents[1]/'work'/'analysis_960.mp4'
FILE=ROOT.parents[2]/'Spider-Man-vs-Hulk_4K_QuickTime.mp4'
segments={67:(3188,3268,3217),69:(3348,3453,3429)}
rows={r['frame']:r for r in json.loads((SRC/'aperture.json').read_text())}
CENTER=np.array([480.,201.])
def frames(shot):return range(segments[shot][0],segments[shot][1]+1)
def sim(scale=1.,angle=0.,translation=(0.,0.)):
 c=math.cos(angle)*scale;s=math.sin(angle)*scale
 return np.array([[c,-s,translation[0]],[s,c,translation[1]],[0.,0.,1.]])
def entries(M):return np.linalg.norm(M[:2,0]),math.atan2(M[1,0],M[0,0]),M[:2,2].copy()
def around(pivot,M):return sim(translation=pivot)@M@sim(translation=-np.array(pivot))
def apply(M,p):
 a=np.asarray(p)
 return np.einsum('ij,...j->...i',M[:2,:2],a)+M[:2,2]
def raw(f):
 r=rows[f];return around(CENTER,sim(r['scale'],r['angle'],(r['x'],r['y'])))
def motion(f,anchor=None):
 if anchor is None:anchor=segments[rows[f]['shot']][2]
 return raw(f)@np.linalg.inv(raw(anchor))
def tracks(shot):return np.array([motion(f) for f in frames(shot)])
def unwrap(f,p):return apply(np.linalg.inv(motion(f)),p)
def dilate(q,c,scale):return np.asarray(c)+(np.asarray(q)-c)*scale
def script(path):return str(SRC/path)
