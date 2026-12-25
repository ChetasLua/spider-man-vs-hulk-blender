import os,sys,cv2 as cv
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import imageio_ffmpeg,subprocess
cv.setNumThreads(1)
def one(rec):
    lab,where,frames,raw=rec
    path=Path('work/proof')/lab;path.mkdir(exist_ok=True,parents=True)
    for n in frames:
        orig=Path('work/prints')/where/('%04d.png'%n)
        dest=path/('%04d.png'%n)
        if not dest.exists():os.symlink(orig.resolve(),dest)
    subprocess.run(['python3','code/contacts.py',lab,'--duo','--trim','Fresnel'],check=True)
    for n in raw:
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-nostdin','-ss','%.7f'%((n-1)*1001/24000),'-i','work/measure/Original.mp4','-an','-frames:v','1','-vf','scale=1584:-2:flags=area','-q:v','2','-y','review/'+lab+'Ref_%04d.jpg'%n],check=True)
    print('PAIR',lab,flush=True)
one(["SubNeedle","Recovery_456_519",[484,490,498,512,514],[]])
