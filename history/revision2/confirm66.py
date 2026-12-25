"""Independent final performance release integrity check on the farm."""
from measure import *
import html,re
from urllib.parse import unquote
alt=Path('critique/Alternates')
q=json.load(open(alt/'Conform66.json'));main=json.load(open('critique/Full_3D_audit.json'))
second=json.load(open('critique/Full_3D_Performance_audit.json'))
stage=json.load(open(alt/'Performance_4K.json'))
movie=Path('delivery/Performance_Cut_4K.mp4')
assert q['movie_sha256']==digest(movie)
assert q['mismatched_frames']==[] and q['movie']['frames']==3577 and q['movie']['exact_rate']
assert q['equal_to_original_blender_cut']==3521 and q['equal_to_separate_pickup']==56
assert second['conform']==main['conform'] and not any(second['excluded'].values())
assert second['stages']['Snarl']['path']=='critique/Alternates/Performance.blend'
assert second['stages']['Snarl']['sha256']==stage['sha256']
assert [t for t in main['stages'] if second['stages'][t]!=main['stages'][t]]==['Snarl']
assert len(second['stages'])==34 and len(second['conform'])==74
paths={'delivery/'+second['master']:second['sha256'],str(movie):q['movie_sha256'],'delivery/Shot_66_Performance_4K.mp4':q['insert_sha256'],
'delivery/Camera_Studies_4K.mp4':json.load(open('critique/OffAxis/Camera_check.json'))['hash']}
for o in second['stages'].values():paths[o['path']]=o['sha256']
for fn,h in paths.items():assert digest(Path(fn))==h,fn
assert len(paths)==38
Path('delivery/Performance_SHA256.txt').write_text(''.join(h+'  '+fn+'\n' for fn,h in paths.items()))
saveview('Performance',movie);compare('Performance')
m=index('Performance');r=index('Revised')
assert len(m)==3577
assert np.array_equal(r[:3131],m[:3131]) and np.array_equal(r[3187:],m[3187:])
img=cv.imread(str(alt/'Witness/3143.png'))
assert img.shape==(2160,3840,3)
proxy=cv.resize(img[280:1880],(480,200),interpolation=cv.INTER_AREA)
v=m[3143-1]
err=float(cv.absdiff(v,proxy).mean())
cc=float(np.corrcoef(v.ravel(),proxy.ravel())[0,1])
assert err<7 and cc>.95,(err,cc)
print('WITNESS',err,cc,flush=True)
orig=json.load(open(QA/'Revised_shots.json'))
new=json.load(open(QA/'Performance_shots.json'))
assert [t for t in orig if orig[t]!=new[t]]==['66']
(p:=alt/'Performance_check.json').write_text(json.dumps(dict(sha_files=38,separate_shot='66',native_witness_frame=3143,mean_rgb_difference=err,correlation=cc,verified_frames=3577),indent=1))
page=Path('critique/Compare_Performance.html').read_text()
assert 'Performance_Cut_4K.mp4' in page and 'Alternates/Performance.blend' in page
assert 'Native_Remaster_4K.mp4' not in page
for link in re.findall(r'(?:href|src)="([^"]+)"',page):
    if link.startswith('../delivery') or link.startswith('OffAxis'): assert (QA/link).is_file(),link
print('PERFORMANCE_OK',len(paths),len(m),'frames | all changes confined to S66',flush=True)
