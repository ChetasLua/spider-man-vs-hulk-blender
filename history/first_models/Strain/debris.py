"""Fragments below the tether. Broken joists and scattered concrete occupy an entire depth band."""
from stage import *
from quarry import stone,Scree
def build(sc):
    c=col(sc,'06   /   Floor • fractured concrete')
    mats=[stone('Rubble | '+k,c,tone) for k,tone in [
      ('Wet aggregate',(.069,.081,.079)),('Deep blue',(.031,.047,.058)),('Cut edge',(.169,.177,.167)),
      ('Masonry',(.092,.091,.087)),('Dust',(.143,.141,.136)),('Return',(.058,.051,.048))]]
    rng=np.random.default_rng(2737);site=VIEW[2746]
    beam=Scree(mats,rng)
    macros=[(114,238,2.17,251,204,197,-28.,1),(267,115,2.3,129,93,92,-24.,5),
        (308,180,2.16,73,86,96,37.,2),(349,316,2.129,349,74,78,-42.,2),
        (480,181,2.86,449,104,114,-32.,1),(690,129,2.187,447,101,103,-36.,0),
        (853,302,2.13,232,190,197,-21.,3),(749,332,2.19,154,106,151,-66.,4),
        (655,381,2.247,141,186,151,-71.,3),(632,427,2.06,147,157,162,44.,2),
        (829,434,2.231,294,94,87,23.,5),(81,353,2.214,183,147,142,-36.,5),
        (126,461,2.148,254,45,95,-41.,0),(179,376,2.086,61,81,86,51.,2)]
    for x,y,d,w,h,l,roll,mat in macros:
        beam.block(site.p(x,y,d),np.array([w,l,h])*d/F,(rng.uniform(-18,18),roll,rng.uniform(-16,16)),mat,.163,6)
    main=beam.build('Floor | Fractured slabs',c,.00117)
    scatter=Scree(mats,rng)
    for j in range(483):
        x=rng.uniform(-182.,1177.);y=rng.uniform(-121.,661.)
        d=rng.uniform(2.186,2.71)
        if j%6==1:d-=.122
        radius=rng.uniform(.022,.192) if j%5==0 else rng.uniform(.031,.092)
        dims=np.array([radius,radius*rng.uniform(.39,1.21),radius*rng.uniform(.23,1.25)])
        scatter.block(site.p(x,y,d),dims,rng.uniform(-55.,51.,3),int(rng.integers(0,len(mats))),.176,2)
    aggregate=scatter.build('Floor | Gravel and spall',c)
    base=Scree(mats,rng)
    for i in range(5):
        for j in range(4):
            base.block(site.p(240*i+14,179*j-7,2.891),(.688,.223,.591),(0.,-4.,3.),1,.136,4)
    blocks=base.build('Floor | Backing blocks',c)
    wires=g.Forge()
    iron=g.material('Floor | Oxide',(.072,.049,.028),.516,.649,.933,.00031,918.)
    for j in range(17):
        location=site.p(rng.uniform(110,800),rng.uniform(32,375),rng.uniform(2.1,2.4))
        a=site.rot@(r(y=rng.uniform(-51.,52.))@X)
        for t in np.arange(-.167,.168,.031):
            p=location+a*t+Z*(.037*t*t+.006*math.cos(7*t+j))
            if t>-.165:wires.pin(previous*1000.,p*1000.,2.7,iron,7)
            previous=p
    wires.bake('Floor | Reinforcing rods',c,width=0.,recalc=False)
    print('FLOOR',sum(o['Pieces'] for o in [main,aggregate,blocks]),flush=True)
    return [main,aggregate,blocks]
def register(sc,parts,handle):
    finish.calibrate(sc,parts,[(2746,SRC/'masonry2746.png',(0,69,960,470),.883,1.005)],handle,'Concrete',base=True)
