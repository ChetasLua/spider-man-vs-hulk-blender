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
with ThreadPoolExecutor(3) as tp:list(tp.map(one,[["BaseNeedle","Recovery_456_519",[456,459,460,462,465,469,471,472,474,476,478,480,481,483,485,487,489,491,493,495,496,497,499,501,503,505,509,513,516,519],[460,478,485,496,511]],["BaseMount","Arrival_1895_1923",[1895,1898,1901,1905,1909,1912,1915,1917,1920,1923],[1898,1912,1920]],["BaseTag","Relay_1924_1958",[1924,1932,1944,1952,1958],[1944]],["BaseTest","Reseat_1985_2027",[1985,1996,2005,2018,2027],[2018]]]))
