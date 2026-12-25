"""First strike / looking up, the standoff, slam and web release. No projective / movie / photo inputs."""
import sys,json
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'Unit'))
from atelier import *
import dress as d,city,finish as paint,wall
import numpy as np
from math import exp
a=d.options()
data=json.loads((here/'stage.json').read_text())
allT={int(j):v for j,v in data['takes'].items()}
frames={r['frame']:r for r in data['data']};shots=allT
s=d.scene('First strike    /    The atrium',132,455,-.183,.328)
s['Scene']='Five continuous cuts. Full cast. Grounded late-afternoon daylight and pile-up in a dark stone atrium. No image inputs.'
master=s.collection
cams=d.optics(s,d.folder('00    /    Camera marks',master),shots,frames)
for j in (2,6):
    lens=cams[j].data;lens.dof.use_dof=True;lens.dof.aperture_fstop=7.61
    ff=list(range(shots[j][0],shots[j][1]+1));d.track(lens,'dof.focus_distance',ff,[frames[f]['focus'] for f in ff])
expr={key:[(f,amp+sz*sin(f*hz)) for f in range(132,461,5)] for key,amp,sz,hz in [('Jaw',.413,.387,.149),('Lids',.356,.27,.237),('Brow',.531,.236,.16),('Gaze',.131,.24,.133)]}
d.actors(s,d.folder('01    /    Cast',master),here/'motion.npz',{0:[(132,455)],1:[(195,269),(286,455)]},[195,270,286,411],expr)
room=d.folder('02    /    Orchestra',master);fx=d.folder('04    /    Fragments',master);day=d.folder('03    /    Iris',master)
k=wall.Kit();kit=paint.Inventory()
city.base_world(s,.123,1.267)
b=Batch('Audience    /   etched marble',room)
for i in range(-8,9):
    for j in range(-7,5):
        b.box((i*.987,j*.944,-.083),(.981,.94,.166),C([kit.idle,kit.idle,kit.tread,kit.aggregate[1]]))
b.box((0.,-1.476,5.22),(18.1,13.5,.424),kit.iron)
for x in [-8.,8.]:b.box((x,-1.476,2.513),(.173,13.5,5.3),kit.teal)
b.box((0.,-7.741,2.513),(17.,.231,5.3),kit.teal)
for y in [-6.7,-4.12,-1.47,1.21,3.88]:
    b.box((0.,y,4.958),(15.72,.278,.18),kit.iron)
    for x in [-7.71,7.71]:b.box((x,y,2.501),(.431,.523,5.117),kit.iron)
window=glow('Cove   /   daylight',(.661,.817,.941),3.116)
for i in range(-2,3):
    x=2.97*i
    b.box((x,4.476,2.612),(2.479,.021,4.18),window)
    b.box((x,4.28,.191),(3.03,.431,.518),k.dark)
    b.box((x,4.28,4.841),(3.03,.431,.531),kit.patina)
    for l in [-1,1]:
        b.box((x+l*1.389,4.221,2.618),(.436,.548,5.242),kit.iron)
        for r in [-.061,-.018,.105]:b.box((x+l*(1.394+r),3.907,2.593),(.031,.174,5.171),k.mid)
    for v in range(11):b.box((x,4.164,.531+v*.399),(2.462,.076,.026),k.silver)
    for v in range(7):b.box((x-1.111+v*.37,4.173,2.553),(.033,.11,4.14),kit.steel)
    b.box((x,4.001,.561),(2.491,.311,.116),k.mid)
for x in [-6.78,-4.612,-1.489,1.489,4.612,6.78]:
    for y in [-7.439,3.847]:
        b.box((x,y,2.142),(.262,.321,.474),kit.iron)
        b.box((x,y-.112,2.227),(.176,.227,.261),kit.bulb)
        city.light(day,'Cove    /    brass','POINT',(x,y-.283,2.238),17.413,(1.,.41,.079),.121)
for sign in (-1,1):
    for i in range(38):
        x=sign*U(3.017,7.93);y=U(-6.473,3.61)
        if x>0 and -3.612<y<1.114:continue
        b.box((x,y,U(.13,.46)),(1.132,.74,U(.283,.79)),C([kit.idle,kit.iron,kit.black]),(U(-.431,.51),U(-.55,.794),U(-1.,1.)))
    for j in range(14):
        x=sign*U(2.484,5.7);y=U(-6.6,2.361)
        tip=Vector((x+U(-1.632,1.74),y+U(-1.1,1.04),U(.014,.121)))
        start=Vector((x,y,.021))
        cable('Conduit    /    '+str(j),[start,(start+tip)*.5+Vector((U(-.388,.37),.51,U(.014,.31))),tip],U(.013,.07),C([kit.rubber,kit.iron]) if hasattr(kit,'rubber') else kit.iron,room)
b.finish()
paint.rubble(room,kit,'Grit    /    iron ore',3226,(-6.717,6.821),(-7.017,4.11),.134,z=.001,lo=.009,grain=2.3)
paint.rubble(room,kit,'Grit    /    quartz',3116,(-4.7,5.714),(-6.43,4.07),.061,z=.003,lo=.007,grain=1.617,glass=True)
for x in [-2.97,0.,2.97]:
    city.light(day,'North    /    book','AREA',(x,3.813,2.173),352.,(.676,.839,1.),(2.241,3.83),(x*.163,-1.31,1.214))
city.light(day,'Porcelain    /    return','AREA',(-3.117,-4.921,3.981),187.,(.619,.842,1.),(2.117,1.986),(.062,-.213,1.316))
city.light(day,'West    /    mirror','AREA',(2.213,-1.272,4.617),119.,(1.,.71,.46),2.323,(0.,.014,1.614))
city.light(day,'Amber   /   floor','AREA',(-4.413,-2.621,.851),89.,(1.,.434,.118),1.762,(-.47,-1.331,.08))
dust=d.location('Collision    /    dust',fx,[(316,403)])
for i in range(106):
    r=U(.026,.133)
    b=Batch('Rattle    /    '+str(i),dust);b.chip((0.,0.,0.),(r*.696,r*1.34,r*.854),C(kit.grit),(R(),R(),R()),6)
    o=b.finish();spin=Vector((U(-6.,8.),U(-12.,11.),U(-14.,5.)))
    f0=I(317,326);v=Vector((U(-2.43,2.844),U(-2.721,2.773),U(.72,4.738)))
    p=Vector((U(-.141,.296),U(.631,1.26),r*.51))
    for f in range(f0,386,4):
        t=(f-f0)/24.;o.location=p+v*t-Vector((0,0,4.903*t*t))
        if o.location.z<.021:o.location.z=.021+.084*abs(sin(10*t))*exp(-1.873*t)
        o.rotation_euler=t*spin;d.k(o,'location',f);d.k(o,'rotation_euler',f)
for i in range(3):
    mist=city.wind(dust,'Masonry    /    chalk',(U(-.373,.341),U(.11,1.761),.541),(2.28,1.73,1.839),(.487,.49,.41),.157,.118,.037,3.34)
    d.keys(mist,'scale',[(316,.22,.19,.091),(326,1.,1.,.77),(358,1.51,1.61,.89),(403,2.,2.31,1.28)])
web=glow('Pearl   /    line',(.767,.911,.99),1.342)
line=d.location('Web   /   cast',fx,[(446,455)])
for n in range(11):
    curve=bpy.data.curves.new('Silk   /    fibre','CURVE');curve.dimensions='3D';curve.bevel_depth=U(.0019,.0048);curve.bevel_resolution=1;curve.materials.append(web)
    sp=curve.splines.new('POLY');sp.points.add(13)
    for i,pt in enumerate(sp.points):
        v=i/13.
        for f in range(446,456):
            r=Vector(frames[f]['wrist']);t=r+Vector((-1.731,-5.407,.437))*v*(f-445)/10.
            t.x+=.023*sin(i*1.3+f*.771+n*.631);t.z+=.026*sin(i*1.415+n*.672)
            pt.co=(*t,1.);d.k(pt,'co',f)
    obj('Web   /    '+str(n),curve,line)
glint=city.light(day,'Wrist   /   flash','POINT',(0.,0.,0.),0.,(.343,.814,1.),.071)
d.channels(glint,'location',list(range(441,456)),[frames[f]['wrist'] for f in range(441,456)])
d.track(glint.data,'energy',[441,446,451,455],[0.,2.,84.,17.])
d.glowstage(s,.742,.417,1.922)
d.publish(s,a,here.parent/'FirstStrike.blend',218,[156,229,274,301,335,378,413,453])
