"""cc_verify.py DIR : decode every segment, count frames, compare sha."""
import sys,json,glob,subprocess,hashlib
from concurrent.futures import ThreadPoolExecutor
import imageio_ffmpeg
FF=imageio_ffmpeg.get_ffmpeg_exe()
def go(j):
    r=json.load(open(j));f=j[:-5]+'.h264';want=r['last']-r['first']+1
    p=subprocess.run([FF,'-hide_banner','-hwaccel','cuda','-i',f,'-f','null','-'],capture_output=True,text=True).stderr
    n=int(p.split('frame=')[-1].split()[0]);sha=hashlib.sha256(open(f,'rb').read()).hexdigest()==r['sha256'];bad=[l for l in p.splitlines() if 'error' in l.lower() or 'illegal' in l.lower() or 'Missing ref' in l]
    return (j.split('/')[-1],n,want,sha,len(bad))
with ThreadPoolExecutor(6) as e:R=list(e.map(go,sorted(glob.glob(sys.argv[1]+'/S*.json'))))
B=[r for r in R if r[1]!=r[2] or not r[3] or r[4]];print('SEGMENTS',len(R),'BAD',B)
