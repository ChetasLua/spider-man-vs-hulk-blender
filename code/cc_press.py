"""cc_press.py SEGDIR.. : write the grade and the print ledger of the finished film for the linked Blender master (assembly.py --timing Press)."""
import sys,json,glob,hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
C=json.load(open('code/cases.json'));by={}
for d in sys.argv[1:]:
    for j in glob.glob(d+'/S*.json'):r=json.load(open(j));by[r['first']]=r
rows=[by[k] for k in sorted(by)]
def st(t):
    p=Path('studio/Stages')/(t+'.blend');sc=None
    for l in sorted(Path('work/prints').glob(t+'_*/Frames.jsonl')):
        for x in l.read_text().splitlines()[:1]:sc=json.loads(x)['scene']
    return t,dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),filename=str(p),scene=sc)
with ThreadPoolExecutor(6) as e:S=dict(e.map(st,C))
trim={}
for r in rows:trim.setdefault(str(r['shot']),r['trim'])
q=Path('critique/Press');q.mkdir(parents=True,exist_ok=True)
json.dump(dict(shots=trim,method='30 curve points and one saturation number per shot, plus two hue-limited trims (suit red, olive skin). Numbers only.'),open(q/'Trim.json','w'),indent=1)
json.dump(dict(stages=S,active_frames=sum(r['last']-r['first']+1 for r in rows),segments=[{k:r[k] for k in ('take','shot','first','last','sigma','grain','carried','prints','sha256')} for r in rows]),open(q/'Prints.json','w'),indent=1)
print('PRESS',len(S),len(trim),[(r['shot'],r['take']) for r in rows if r['carried']],'differs',[r['shot'] for r in rows if S[r['take']]['sha256']!=r['sha'] ])
