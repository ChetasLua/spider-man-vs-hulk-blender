"""cc_join.py OUT.mp4 SEGDIR.. : checks 1..3453 coverage, adds 124 black frames, joins without re-encoding, muxes the Sound mix."""
import sys,json,subprocess,glob
from pathlib import Path
import imageio_ffmpeg
FF=imageio_ffmpeg.get_ffmpeg_exe();out=sys.argv[1];by={}
for d in sys.argv[2:]:
    for j in glob.glob(d+'/S*.json'):
        r=json.load(open(j));by[r['first']]=(r,j[:-5]+'.h264')
rows=[by[k] for k in sorted(by)];n=1;miss=[]
for r,f in rows:
    if r['first']!=n:miss.append((n,r['first']-1))
    n=r['last']+1
if n!=3454:miss.append((n,3453))
print('ROWS',len(rows),'MISSING',miss)
if miss and '--force' not in sys.argv:raise SystemExit(3)
blk=Path('work/cc/black.h264')
if not blk.exists():subprocess.run([FF,'-y','-loglevel','error','-f','lavfi','-i','color=black:s=3840x2160:r=24000/1001','-frames:v','124','-pix_fmt','yuv420p','-c:v','h264_nvenc','-preset','p6','-profile:v','high','-rc','constqp','-qp','16','-bf','0','-g','24','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-color_range','tv',str(blk)],check=True)
raw=Path('work/cc/join.h264')
with raw.open('wb') as h:
    for r,f in rows:h.write(open(f,'rb').read())
    h.write(blk.read_bytes())
subprocess.run([FF,'-y','-loglevel','error','-r','24000/1001','-i',str(raw),'-i','delivery/Against_the_Glass.wav','-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','320k','-movflags','+faststart','-video_track_timescale','24000',out],check=True)
p=subprocess.run([FF,'-hide_banner','-i',out,'-map','0:v','-c','copy','-f','null','-'],capture_output=True,text=True).stderr
print(p[-900:]);raw.unlink();print('JOINED',out,Path(out).stat().st_size)
