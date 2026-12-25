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
pairs([2028,2031,2036,2042,2049,2055,2060,2065,2070,2075,2080,2085,2090,2096,2100,2105,2110,2116,2121,2127,2132,2136,2140,2146,2154,2163,2176,2187],'Collapse')
pairs([2188,2194,2201,2209,2218,2223,2228,2235,2242,2248,2254,2263,2271,2278,2284,2288,2291,2294,2299,2304,2307,2309,2312,2317,2320,2325,2334,2341],'Gravity')
pairs([2567,2571,2576,2582,2587,2590,2593,2597,2600,2602,2605,2607,2611,2615,2619,2622,2625,2629,2633,2636,2640,2643,2646,2650,2654,2658,2662,2666],'Rush')
pairs([2342,2356,2371,2384,2394,2406,2417,2428,2437,2444,2450,2456,2462,2468,2475,2482,2488,2494,2501,2509,2517],'Collision')
