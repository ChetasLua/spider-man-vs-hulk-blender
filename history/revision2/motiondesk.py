from measure import *
from solver import frame
d=QA/'MotionDesk';d.mkdir(exist_ok=True)
src=index('Original');test=index('Interim')
def pairs(frames,name,folder=None):
    for row in range(0,len(frames),7):
        part=frames[row:row+7];buf=np.full((224*len(part),982,3),17,'u1')
        for j,f in enumerate(part):
            y=j*224+19
            cp=test[f-1] if not folder else frame(folder/('%04d.png'%f))
            cv.putText(buf,'REFERENCE    /    %04d'%f,(9,y-4),cv.FONT_HERSHEY_DUPLEX,.45,(163,202,221),1,cv.LINE_AA)
            cv.putText(buf,'CG    /    %04d'%f,(495,y-4),cv.FONT_HERSHEY_DUPLEX,.45,(163,202,221),1,cv.LINE_AA)
            buf[y:y+200,8:488]=src[f-1];buf[y:y+200,494:974]=cp
        cv.imwrite(str(d/('%s_%02d.jpg'%(name,row//7+1))),buf,[1,95])
if len(sys.argv)==1:
    pairs([1617,1622,1629,1632,1635,1638,1640,1642,1644,1646,1649,1652,1655,1660,1845,1848,1851,1854,1857,1859,1861,1862,1864,1866,1868,1870,1872,1873],'Office')
    pairs([1719,1722,1726,1730,1733,1737,1740,1744,1747,1751,1754,1758,1761,1765,1768,1772,1776,1780,1783,1786,1790],'Timer')
    pairs([1601,1603,1605,1608,1610,1613,1616,1662,1665,1668,1671,1674,1676,1678,1680,1683,1686,1688,1690,1692,1695,1696,1699,1701,1704,1709,1713,1718,1792,1796,1801,1806,1811,1815,1818,1820,1825,1829,1834,1839,1843,1844,1874,1877,1880,1884,1888,1891,1894],'Wrap')
else:
    folder=Path('critique/Approval/Lattice');pairs(sorted(int(p.stem) for p in folder.glob('????.png')),sys.argv[1],folder)
