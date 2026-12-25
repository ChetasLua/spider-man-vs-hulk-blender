"""Bring verified native Cycles frame sequences into the local scratch store on the
render instance. Only the current print matching each scene SHA can enter the edit.
Original footage and proxy images are never read by this program.
"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os,sys,struct,json,time,hashlib,shutil,argparse
ROOT=Path(__file__).resolve().parents[1];os.chdir(ROOT)
CACHE=Path('/tmp/r2-negative')
def candidate():
    d={}
    for n in json.load(open('code/cases.json')):
        d[n]=json.load(open('critique/Build/'+n+'.json'))['sha256']
    items=[]
    for f in sorted(Path('delivery/Native').glob('*/Print.json')):
        a=json.load(open(f))
        if a['scene_sha256']==d[a['take']]:items.append(a)
    return sorted(items,key=lambda q:q['first'])
def start(args):
    t0=time.monotonic()
    def report(*s):print('CACHE',round(time.monotonic()-t0,1),*s,flush=True)
    names=None
    if args.lock:
        data=json.load(open('critique/Negative/Prints.json'))
        assert data['active_frames']==3453
        entries=data['clips']
    else:entries=candidate()
    frames=[]
    for d in entries:
        name=d['name']
        if d['take'] in args.exclude: continue
        folder=Path('delivery/Native')/name
        dest=CACHE/name;dest.mkdir(parents=True,exist_ok=True)
        ledger=[json.loads(p) for p in (folder/'Frames.jsonl').read_text().splitlines()]
        assert ledger and len(ledger)==d['count'] and [r['frame'] for r in ledger]==list(range(d['first'],d['last']+1))
        for r in ledger:
            assert r['device']=='OPTIX' and r['engine']=='CYCLES' and r['scene_sha256']==d['scene_sha256']
            frames.append((name,r))
    if args.limit:frames=frames[:args.limit]
    report('PREFETCH',len(frames),'on disk (GB)',round(shutil.disk_usage('/tmp').free/1e9,1))
    def copy(pair):
        if args.end and time.time()>args.end:return None
        name,r=pair;f=r['frame'];fn='%04d.png'%f
        path=Path('work/prints')/name/fn;dst=CACHE/name/fn;tag=dst.with_suffix('.receipt')
        if dst.is_file() and dst.stat().st_size==r['bytes'] and tag.exists():
            item=json.loads(tag.read_text())
            if item['scene']==r['scene_sha256'] and item['bytes']==r['bytes']:return item,0
        raw=path.read_bytes()
        assert len(raw)==r['bytes'] and raw[:8]==b'\x89PNG\r\n\x1a\n' and list(struct.unpack('>II',raw[16:24]))==r['resolution'] and raw[-8:-4]==b'IEND',(name,f)
        item=dict(frame=f,print=name,bytes=len(raw),scene=r['scene_sha256'],sha256=hashlib.sha256(raw).hexdigest())
        partial=dst.with_suffix('.part');partial.write_bytes(raw);partial.replace(dst)
        tag.write_text(json.dumps(item))
        return item,len(raw)
    total=0;out=[]
    with ThreadPoolExecutor(max_workers=args.threads) as pool:
        for i,p in enumerate(pool.map(copy,frames)):
            if p is None:continue
            row,b=p;total+=b;out.append(row)
            if i%120==0:report('FRAMES',i+1,'read GB',round(total/1e9,2),row['print'],row['frame'])
    report('CACHED',len(out),'GB',round(total/1.e9,3))
    if args.lock:
        assert [r['frame'] for r in out]==list(range(1,3454))
        dest=Path('critique/Negative/CameraOriginals.jsonl')
        dest.write_text(''.join(json.dumps(row)+'\n' for row in out))
        report('LOCKED',len(out),sum(x['bytes'] for x in out))
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--exclude',nargs='*',default=[])
    parser.add_argument('--threads',type=int,default=6)
    parser.add_argument('--lock',action='store_true')
    parser.add_argument('--end',type=int,default=0);parser.add_argument('--limit',type=int,default=0)
    start(parser.parse_args())
