"""Split only the EXISTING scanned negative, without changing any render data.
Frames 2955-3009 are the previous matching Pressure scene and original Cycles renders."""
from pathlib import Path
import json,os,sys,shutil,hashlib
import farm
base=Path('work/unused/HammerPickup');base.mkdir(exist_ok=True,parents=True)
src=Path('delivery/Native/Vise');target=Path('work/prints/Pinned');target.mkdir(exist_ok=True,parents=True)
s=json.load(open(src/'Print.json'));p=Path('studio/Remaster/Pressure.blend')
sha=hashlib.sha256(p.read_bytes()).hexdigest()
assert s['scene_sha256']==sha and s['take']=='Pressure'
rows=[json.loads(x) for x in (src/'Frames.jsonl').read_text().splitlines()]
rows=[x for x in rows if x['frame']>=2955]
assert [x['frame'] for x in rows]==list(range(2955,3010))
for row in rows:
    assert row['source']==p.name and row['scene_sha256']==sha
    n='%04d.png'%row['frame'];source=Path('work/prints/Vise')/n;dest=target/n
    staging=Path('/tmp/r2-negative/Vise')/n
    if staging.is_file() and staging.stat().st_size==row['bytes']:source=staging
    if not dest.is_file():shutil.copyfile(source,dest)
    assert dest.stat().st_size==row['bytes']
(target/'Frames.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in rows))
farm.TARGET=base
farm.package(dict(take='Pressure',name='Pinned',first=2955,last=3009,count=55))
print('STAGED',sha,len(rows))
