"""Check local relative paths and CRC-free SHA-256 content on the GPU workspace."""
from pathlib import Path
import hashlib,re,os,json
from urllib.parse import unquote
root=Path(__file__).resolve().parents[1];os.chdir(root)
def digest(p):
    sha=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(2**21),b''):sha.update(b)
    return sha.hexdigest()
files=['delivery/Start_Here.md','critique/Shot_Report.md','critique/Critic_Notes.md','critique/Verification.md']
linked=set()
for name in files:
    doc=Path(name)
    for dest in re.findall(r'\]\(([^)]+)\)',doc.read_text()):
        p=(doc.parent/unquote(dest.split('#',1)[0])).resolve()
        assert p.is_relative_to(root) and p.exists(),str(p)
        linked.add(str(p.relative_to(root)))
paths=set()
for line in Path('delivery/SHA256.txt').read_text().splitlines():
    h,file=line.split('  ',1)
    y=Path(file)
    assert not y.is_absolute() and '..' not in y.parts and digest(y)==h,file
    paths.add(file)
assert len(paths)==36,len(paths)
assert len([p for p in paths if p.startswith('studio/Remaster/')])==34
q=json.load(open('critique/Verification.json'))
assert q['decode']['decoded']==3577
for name in ('Final','Motion','Detail'):
    r=json.load(open(f'critique/Screening/{name}/Review.json'))
    assert sum(z['correct'] for z in r['rows'])==r['correct_reference']+r['controls_correct']
    assert all(Path('critique/Screening',name,'Card_%02d.jpg'%row['card']).is_file() for row in r['rows'])
for e in json.load(open('critique/NativeWitness/Witness.json'))['tests']:
    assert digest(Path('critique/NativeWitness','%04d.png'%e['frame']))==e['render_sha256']
print('GUIDE_OK',len(files),'guides',len(linked),'distinct local links',len(paths),'release files',flush=True)
