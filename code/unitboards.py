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
    subprocess.run(['python3','code/contacts.py',lab,'--duo','--trim','Negative'],check=True)
    for n in raw:
        x=cv.imread(str(path/('%04d.png'%n)));h,w=x.shape[:2]
        assert cv.imwrite('review/'+lab+'GPU_%04d.jpg'%n,cv.resize(x,(1584,round(1584*h/w)),interpolation=cv.INTER_AREA),[1,96])
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-nostdin','-ss','%.7f'%((n-1)*1001/24000),'-i','work/measure/Original.mp4','-an','-frames:v','1','-vf','scale=1584:-2:flags=area','-q:v','2','-y','review/'+lab+'Ref_%04d.jpg'%n],check=True)
    print('PAIR',lab,flush=True)
with ThreadPoolExecutor(3) as tp:list(tp.map(one,[["BaseGlance","Glance_840_874",[840,849,856,864,873],[856]],["BaseRegency","Regency_925_1034",[925,931,935,944,959,974,976,982,993,1010,1026,1034],[935,1010]],["BaseCatch","Catch_1151_1167",[1151,1155,1159,1163,1167],[1163]],["BaseTether","Tether_2518_2566",[2518,2524,2530,2536,2542,2546,2551,2556,2561,2566],[2524,2546,2561]],["BaseHold","Pressure_2955_3131",[2955,2961,2970,2977,2988,2998,3007,3012,3013,3019,3025,3033,3042,3048,3049,3055,3067,3076,3087,3098,3110,3122,3131],[2977,3025,3076,3110]]]))
