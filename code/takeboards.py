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
with ThreadPoolExecutor(3) as tp:list(tp.map(one,[["BaseHinge","Breakout_1168_1391",[1168,1178,1190,1202,1215,1228,1243,1256,1269,1282,1292,1294,1301,1310,1320,1329,1338,1339,1346,1354,1362,1370,1373,1374,1375,1381,1387,1391],[1243,1320,1354,1373,1387]],["BaseSpin","Inversion_1392_1600",[1392,1402,1416,1431,1445,1458,1466,1481,1492,1506,1516,1518,1526,1537,1553,1563,1565,1573,1585,1596,1600],[1466,1553,1585]],["BaseLine","Lattice_1601_1894",[1601,1610,1634,1667,1701,1714,1753,1806,1819,1832,1838,1860,1875,1882,1888,1893],[1714,1838,1882]]]))
