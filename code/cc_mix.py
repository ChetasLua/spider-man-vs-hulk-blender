"""cc_mix.py OLDPRINT NEWPRINT OUT : one print folder = old frames with the newly rendered ones on top (ledger keeps each frame's own stage sha)."""
import sys,json,os
from pathlib import Path
P=Path('work/prints');o,n,q=[P/x for x in sys.argv[1:4]];q.mkdir(exist_ok=True);L={}
for d in (o,n):
    for l in (d/'Frames.jsonl').read_text().splitlines():
        r=json.loads(l);L[r['frame']]=l;t=q/('%04d.png'%r['frame'])
        if t.is_symlink() or t.exists():t.unlink()
        os.symlink('../'+d.name+'/'+t.name,t)
(q/'Frames.jsonl').write_text('\n'.join(L[k] for k in sorted(L))+'\n');print('MIX',len(L))
