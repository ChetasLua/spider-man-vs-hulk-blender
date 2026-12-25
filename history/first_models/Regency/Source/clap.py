"""Electrical substation / 16. Relay racks, dislodged ceiling, live wiring and dust front.
The stage is modelled entirely from primitives and procedural surfaces. Y decreases with the chase.
"""
from pathlib import Path
import sys,bpy,json,math
SRC=Path(__file__).resolve().parent; ROOT=SRC.parent
sys.path[:0]=[str(SRC),str(ROOT.parent/'Unit')]
from build import optics,contact,CAM,d,light,wind
from finish import *
from mathutils import Vector,Matrix,Euler
from math import pi,cos,sin
import random
import numpy as np
from random import uniform as U,choice as C,randint as I
random.seed(875);np.random.seed(885)
P=Vector
def body(c,k):
 # 4.1m clear width from plaster to plaster and 3.65 m soffit
 b=Batch('Foundry    /    rear service bay',c)
 b.box((0.,-8.,-.12),(6.77,29.,.237),k.algae)
 b.box((0.,-8.,3.736),(6.77,29.,.168),k.black)
 b.box((0.,2.595,1.731),(6.74,.091,4.135),k.patina)
 b.box((0.,2.429,.964),(5.621,.208,1.911),k.iron)
 b.box((.012,2.314,1.973),(5.446,.185,.071),k.steel)
 for i in range(-5,6):
  b.box((i*.565,2.419,1.997),(.045,.071,3.82),k.black)
  b.box((i*.565,2.205,.886),(.023,.081,1.963),k.silver)
 for s in [-1,1]:
  b.box((2.63*s,-9.,1.824),(.156,24.,3.662),k.teal)
  b.box((2.111*s,-10.711,1.803),(.133,21.201,3.683),k.iron)
  b.box((2.001*s,-10.87,.183),(.112,21.303,.373),k.black)
  for j in range(11):
   y=-.345-j*1.876
   for h in [.186,.879,2.729]:b.box((1.991*s,y,h),(.058,.124,.17),k.patina)
   b.box((1.966*s,y,1.667),(.104,.048,3.311),k.black)
 b.finish()
 b=Batch('Ceiling    /    paired rung carriers',c)
 for s in [-1,1]:
  for x in [.676,1.068,1.526,1.823]:
   b.box((x*s,-9.121,3.051),(.036,22.411,.087),k.iron)
  for j in range(96):
   y=1.301-.225*j
   b.box((1.218*s,y,3.018),(1.141,.027,.035),k.steel)
   if j%6==1:
    b.box((1.263*s,y,2.992),(1.239,.051,.048),k.black)
    for x in [.685,1.819]:
     b.pole((x*s,y,2.994),(x*s,y,3.643),.011,.011,k.iron,6)
     b.pole((x*s,y,2.957),(x*s,y,3.015),.021,.021,k.silver,6)
  for i in range(13):
   x=U(.741,1.709);z=3.096+.046*i% .122
   a=b.pole((s*x,-20.271,z),(s*x,2.312,z),.017,.017,C([k.rubber,k.rubber,k.copper,k.steel]),8)
  for x,r in [(.266,.035),(.344,.034),(.402,.011)]:
   b.pole((x*s,-20.087,3.421),(x*s,2.429,3.421),r,r,k.copper if x<.32 else k.iron,10)
  for i in range(13):
   y=1.36-i*1.73
   b.box((s*1.488,y,2.689),(.978,.146,.126),k.iron)
   b.box((s*1.484,y,2.624),(.952,.159,.023),k.steel)
   b.box((s*1.484,y,2.609),(.733,.099,.011),k.led if i%5==2 else k.dark)
   b.box((s*1.752,y-.427,2.577),(.108,.562,.154),k.steel)
 for y in [.985,.212,-5.914,-9.031,-13.928,-17.292]:
  b.box((0.,y,2.952),(4.09,.105,.107),k.iron)
  b.box((0.,y,2.894),(4.08,.12,.016),k.silver)
  for j in range(2):b.pole((-.726+j*1.452,y,2.897),(-.726+j*1.452,y,3.655),.028,.028,k.dark,10)
 b.finish()
 for s in (-1,1):
  for j in range(31):
   x=U(.31,1.217)*s;y=U(-18.381,1.08);w=U(.68,3.761);m=U(.117,.671)
   pts=[(x+.163*sin(.34*i+.331*j),y-w*i/18.,3.136-m*sin(i*pi/18.)+.011*sin(.641*i)) for i in range(19)]
   cable('Loom    /    suspended PVC',pts,U(.004,.018),C([k.rubber,k.black,k.iron,k.wire]),c)
 # maintenance ladder camera right: timber stiles, clinched hinges, rubber feet
 b=Batch('Service    /    A-frame',c,.0014)
 for side in [-1,1]:
  for a in [-1,1]:
   v=P((1.717+.248*side,-.114+.137*a,.0));q=P((1.717+.014*side,-.114+.103*a,1.653))
   b.rail(v,q,.047,.039,k.ochre);b.rail(v,.96*v+.04*q,.072,.064,k.rubber)
   b.rail(.194*v+.806*q,.143*v+.857*q,.056,.046,k.steel)
   b.pole(q+P((0.,.029,0.)),q-P((0.,.029,0.)),.043,.043,k.silver,8)
  for i in range(1,7):
   z=.219*i
   b.rail((1.717+side*(.251-.143*z),-.257,z),(1.717+side*(.251-.143*z),.037,z),.033,.046,k.iron)
 b.box((1.717,-.114,1.664),(.156,.376,.034),k.ochre)
 b.finish()
 b=Batch('Switches    /    backplane',c)
 for s in [-1,1]:
  for j in range(3,22):
   y=-.235-j*.934;offset=(abs(j-16)<5);x=1.63 if offset else 1.728
   casing=k.enamel if offset else k.patina if j%4 else k.iron
   b.box(((x+.153)*s,y,1.239),(.30,.919,2.351),casing)
   for dy in [-.451,.451]:
    b.box((s*(x-.017),y+dy,1.243),(.057,.022,2.356),k.iron)
    b.box((s*(x-.053),y+dy,1.243),(.021,.044,2.316),k.steel)
   for z in [.099,1.483,2.277,2.421]:
    b.box((s*(x-.031),y,z),(.069,.921,.028),k.black)
   for col in [-1,1]:
    v=y+col*.223
    for deck in [0,1]:
     z=.844+.891*deck
     b.box((s*(x-.021),v,z),(.034,.395,.775),casing)
     b.box((s*(x-.052),v-.007,z+.279),(.023,.353,.122),k.dark)
     b.box((s*(x-.069),v-.053,z+.295),(.015,.158,.064),k.pale)
     for j0 in range(4):
      b.box((s*(x-.081),v-.119+.032*j0,z+.303),(.009,.011,.035),k.black)
     for l in [-1,1]:
      h=z-.026+.137*l
      b.box((s*(x-.039),v,h),(.026,.326,.232),k.iron)
      b.box((s*(x-.047),v,h),(.035,.293,.177),k.rubber)
      for k0 in [-1,0,1]:
       w=v+.091*k0
       b.box((s*(x-.096),w,h-.011),(.052,.074,.121),k.black)
       b.box((s*(x-.134),w,h),(.081,.041,.077),k.iron if j%2 else k.black,(.0,.41,0.))
       b.box((s*(x-.167),w,h+.026),(.019,.059,.026),k.steel)
       b.box((s*(x-.132),w,h-.061),(.012,.047,.011),C([k.dark,k.pale,k.dim]))
     b.rail((s*(x-.049),v-.17,z-.339),(s*(x-.119),v-.17,z-.339),.016,.016,k.silver)
     b.rail((s*(x-.049),v+.17,z-.339),(s*(x-.119),v+.17,z-.339),.016,.016,k.silver)
     b.rail((s*(x-.117),v-.17,z-.339),(s*(x-.117),v+.17,z-.339),.019,.018,k.black)
   for i in range(7):b.box((s*(x-.013),y,.161+i*.027),(.051,.581,.016),k.iron)
   if j%6==3:
    b.box((s*(x-.043),y,2.207),(.026,.501,.084),k.ochre)
    b.box((s*(x-.059),y,2.207),(.016,.386,.053),k.black)
 b.finish()
 for s in [-1,1]:
  for j in range(2,11):
   y=-.195-j*1.766;x=s*1.517
   for i in range(2):
    v=U(-.1,.12)
    pts=[(x+v-s*.141*sin(pi*u/12.),y-.46+.071*u,1.708-.297*sin(u*pi/12.)+.051*i) for u in range(13)]
    cable('Breakers    /    captive leash',pts,.008,C([k.rubber,k.black,k.iron]),c)
 # left-side cylinder at the chip front
 b=Batch('Service    /    extinguisher',c)
 for y in [-7.116,-12.41,-15.23]:
  x=-1.328
  b.pole((x,y,.384),(x,y,.979),.097,.097,k.red,18)
  b.pole((x,y,.978),(x,y,1.034),.099,.051,k.red,18)
  b.pole((x,y,1.032),(x,y,1.116),.042,.042,k.brass,12)
  b.box((x+.063,y,1.119),(.175,.043,.023),k.iron)
  b.pole((x,y,.572),(x,y,.726),.098,.098,k.pale,16)
  cable('Hose    /    discharge',[(x,y,1.076),(x+.116,y,1.193),(x+.23,y,.967),(x+.14,y,.673)],.018,k.rubber,c)
 b.finish()
 rubble(c,k,'Workshop    /    damaged casing',1731,(-1.644,1.677),(-20.387,1.511),.087,.004,.002,grain=1.913)
def silk(c,k):
 # Filaments from the duct and small net radii. The body bundle follows the breathing hero.
 mo=json.loads((SRC/'clap-markers.json').read_text())
 anchor=obj('Web    /    bond hub',None,c,(0.,0.,0.));anchor.empty_display_size=.053
 d.keys(anchor,'location',[(f,*((P(mo[str(f)]['Hulk']['hip'])-P((0.,.121,1.21)))*.872)) for f in range(875,925)])
 for j in range(27):
  h=U(1.101,2.063);a=U(-.411,.411);g=U(-.451,.451)
  pts=[]
  for l in range(19):
   t=pi*((l-9)/17.)
   z=h+g*t*.511+.044*sin(t*2.91+a)
   r=.379+.138*max(0.,sin((z-1.207)*2.15))
   pts.append((r*sin(t),-.14-r*.844*cos(t)-.041*(z-1.551),z))
  o=cable('Silk    /    torso coil',pts,U(.00083,.00271),C([k.silk,k.silver]),c,False,tip=.2)
  o.parent=anchor
 for s in (-1,1):
  for j in range(39 if s<0 else 18):
   a=P((s*U(.231,.487),U(-.417,.065),U(1.083,2.294)))
   q=P((s*U(1.411,1.713),U(-1.144,1.353),U(.146,2.813)))
   sag=U(.01,.191);pts=[]
   for l in range(11):
    t=l/10.;v=a.lerp(q,t)
    v[2]-=sag*4.*t*(1.-t)
    pts.append(v)
   o=cable('Silk    /    spans',pts,U(.00061,.00217),C([k.silk,k.silver,k.steel]),c,False,.38)
   d.keys(o,'scale',[(875,1.,1.,1.),(884,1.,1.,1.),(885,1.116,1.09,.984),(887,1.431,1.794,.937)])
   d.live(o,[(875,887)])
   if j%3==1:
    pts=[a.lerp(q,l/3.)+P((0.,-.024*sin(l+.33),U(-.041,.041))) for l in range(4)]
    cable('Silk    /    shadows',pts,.00083,k.silk,c)
 b=Batch('Rupture    /    torn metal',c)
 for j in range(21):
  p=(-1.471,U(-1.152,.471),U(.318,2.245));q=(U(-1.694,-.437),U(-1.441,.351),U(.264,2.429))
  b.rail(p,q,U(.009,.047),U(.011,.029),C([k.steel,k.black,k.iron]))
 b.finish()
def travel(o,f,span,origin,v,spin,grav=9.81):
 t=[0,.167,.329,.493,.663,.832,1.]
 keys=[];rot=[]
 for a in t:
  dt=a*span/24.;p=P(origin)+P(v)*dt;p.z=max(.027,p.z-grav*.5*dt*dt)
  keys.append((f+a*span,*p));rot.append((f+a*span,*(P(spin)*dt)))
 d.keys(o,'location',keys);d.keys(o,'rotation_euler',rot)
def shower(c,k):
 # Five independent fronts: brittle contact chips then rails, industrial strips and hot arcs.
 for j,(tick,y,rate,n) in enumerate([(885,-1.41,16.7,58),(890,-4.54,15.71,29),(895,-8.47,13.05,43),(902,-11.33,12.72,56),(912,-15.713,13.51,69),(916,-17.17,13.94,49)]):
  for i in range(n):
   u=U(-1.,1.);x=.541*u if j==0 else (1.473 if u>0 else -1.473)*U(.27,1.)
   p=P((x,y+U(-.647,.661),U(.041,2.557) if i%3 else U(2.261,3.018)))
   f=tick+I(0,4);dt=min(924-f,22)
   v=((-x)*U(.3,3.62),-rate*U(.576,1.194),U(-1.945,.617) if p.z>1.857 else U(.617,6.216))
   b=Batch('Burst %d    /    carrier'%j,c)
   size=U(.021,.096);axis=P((U(-4.,4.),U(-6.,6.),U(-7.,7.)))
   if i%7==0 and j!=3:
    l=U(.108,.733)
    b.box(p,(.036,.041,l),k.black)
    b.box(p+P((0.,-.023,.0)),(.036,.007,l),k.steel)
    b.box(p+P((.021,.0,.02)),(.014,.051,.077),k.pale)
   elif i%4==0:
    b.box(p,(size,size*.4,size*1.564),k.iron)
    b.box(p+P((.0,-.021,.0)),(.021,.031,.061),C([k.rubber,k.ochre,k.pale]))
   else:b.chip(p,(size,size*U(.17,.841),size*U(.31,1.62)),C(k.grit+[k.steel,k.silver,k.glass]),(U(.0,1.),U(.0,1.),U(.0,1.)),5)
   o=b.finish(p);d.live(o,[(f,f+dt)]);travel(o,f,dt,p,v,axis)
  for group in range(5):
   b=Batch('Plume %d    /    grit'%j,c)
   for i in range(138):
    p=P((U(-1.521,1.514),U(-.371,.491),U(-.939,.946)))
    rad=U(.00113,.0131)
    b.chip(p,(rad,.64*rad,rad*1.311),C(k.grit+[k.alum,k.clear,k.silver]),(U(.0,1.),U(.0,1.),U(.0,1.)),4)
   o=b.finish();h=U(.661,1.911);f=tick+group
   d.live(o,[(f,f+22)]);travel(o,f,22,(0.,y,h),(.11,-rate*U(.79,1.18),U(.41,2.1)),(U(-.6,.33),U(-2.,2.),U(-.141,.539)),4.24)
 for i,(f,y,s) in enumerate([(885,-1.04,-1),(893,-7.36,1),(896,-9.42,1),(899,-11.121,1),(902,-12.762,1),(905,-13.661,1),(914,-16.615,1),(917,-17.304,-1),(919,-18.182,1)]):
  for n in range(6):
   b=Batch('Short %02d    /    broken filaments'%i,c)
   q=P((s*.985,y,2.661))
   drift=P((s*U(-4.69,.76),U(-4.232,.763),U(-7.86,-.38)))
   for j in range(I(21,57)):
    u=U(.001,.719);v=P((U(-.872,.872),U(-.91,1.116),U(-.752,.561)))
    a=q+v*u
    r=U(.00072,.00327)
    b.pole(a,a+(drift+v*3.)*U(.001,.019),r,.00013,C([k.spark,k.flash,k.dim]),4)
   o=b.finish(q);a=f+n%3
   d.live(o,[(a,a+7)]);travel(o,a,7,q,drift,(.29,-.74,.03),12.4)
def air(c,k):
 def pulse(title,a,v,span,xyz,dims,density,tint,glow=.003):
  o=wind(c,'Air   /   '+title,xyz,dims,tint,density,.03,glow,3.271,.22);d.live(o,[(a,a+span)])
  d.keys(o,'scale',[(a,.241,.232,.19),(a+span*.276,.913,.893,.77),(a+span*.824,1.041,1.297,1.301),(a+span,1.283,1.468,1.547)])
  d.keys(o,'location',[(a,*xyz),(a+span,*(P(xyz)+P(v)*span/24.))])
 for j,(p,q,r) in enumerate([((.733,.259,1.92),(3.441,2.17,3.462),.696),((-1.171,.191,1.561),(4.241,2.54,3.873),.281)]):
  pulse('charged vapour %d'%j,868,(-.038,-.196,.121),29,p,q,r,(.447,.583,.613),.0043)
 pulse('clap',884,(.121,-12.19,.03),33,(.032,-1.432,1.78),(5.872,4.634,3.449),1.131,(.463,.6,.621),.016)
 pulse('curl',885,(-.08,-10.15,-.251),42,(.431,-1.123,1.442),(6.241,8.5,4.582),.62,(.413,.578,.622),.009)
 pulse('arrestor',898,(.281,-4.606,.31),32,(-.322,-9.41,1.366),(5.612,6.391,4.311),.291,(.553,.683,.716),.019)
 pulse('struck fuse',908,(-.11,-2.795,-.334),22,(.061,-14.375,1.712),(5.417,4.423,5.021),.274,(.58,.596,.571),.0281)
def lighting(c):
 ice=(.561,.85,1.);white=(.832,.924,1.);hot=(1.,.479,.182)
 light(c,'Bay   /   bled skylight','AREA',(1.651,1.249,2.831),181.,ice,(1.36,.516),(.064,-.387,1.471))
 light(c,'Bay   /   arc vanes','AREA',(1.323,-.429,1.774),31.,(.921,.948,.91),(.416,1.352),(-.201,-.334,1.689))
 light(c,'Bay   /   distant ballast','AREA',(-1.238,.516,2.624),91.,(.493,.709,.843),(.32,1.023),(-.414,.0,1.798))
 light(c,'Bay   /   catch','AREA',(-.741,-2.729,2.127),17.38,(.487,.684,.763),(1.561,1.517),(.0,-.331,1.974))
 light(c,'Bay   /   forehead top','AREA',(-.211,-.721,2.817),8.91,(.459,.693,.801),(.47,.276),(-.025,.031,2.127))
 light(c,'Bay   /   ceiling leak','AREA',(.271,.961,2.553),54.,ice,(.498,.475),(-.138,.012,2.293))
 for i,y in enumerate([-3.513,-7.971,-10.826,-13.871,-16.741,-18.615]):
  light(c,'Cabinets   /   cold slots','AREA',(-.621,y,2.836),[17.,38.,47.,49.,81.,64.][i],ice,(1.719,.313),(-.024,y-.793,.054))
  light(c,'Breakers   /   bounced tubes','AREA',(1.314,y+.391,1.831),[6.,22.,31.,43.,61.,32.][i],(.651,.919,.974),(.374,1.042),(.21,y-.911,.666))
 light(c,'Chase   /   switch return','AREA',(-1.471,-16.71,1.756),29.,(.467,.791,.826),(1.741,.591),(-.071,-15.627,1.227))
 light(c,'Chase   /   burst rim','AREA',(-.154,-14.281,2.453),42.,white,(1.417,.495),(.184,-16.346,1.524))
 for i,(f,y,x,pow0) in enumerate([(885,-.79,-.823,127.),(895,-9.19,.991,97.),(898,-10.877,1.242,124.),(902,-12.434,1.08,144.),(907,-13.718,1.114,71.),(914,-16.851,.683,135.),(917,-17.577,-.681,253.),(920,-18.911,-.352,228.)]):
  bulb=light(c,'Fault   /   spitting busbar','POINT',(x,y,2.526),.0,hot if i else white,.073)
  for j,r in [(-1,0.),(0,.348),(1,1.),(2,.371),(3,.721),(5,.051),(6,.0)]:
   bulb.data.energy=pow0*r;bulb.data.keyframe_insert('energy',frame=f+j)
def main():
 opt=d.options();s=d.scene('16   /   The clap',875,924,-.766,.382)
 bg=s.world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.203,.349,.42,1.);bg.inputs[1].default_value=.045
 s.cycles.volume_step_rate=5.78;s.cycles.volume_max_steps=99;s.cycles.volume_bounces=0
 s.cycles.sample_clamp_indirect=4.18;s.render.threads_mode='FIXED';s.render.threads=4
 k=Inventory()
 k.wire=solid('Wire   /   washed copper',(.176,.077,.046),.311,.479)
 k.ochre=solid('Enamel   /   warning',(.586,.299,.051),.413,.263)
 k.enamel=solid('Enamel   /   bank',(.326,.402,.428),.531,.346)
 k.red=solid('Coating   /   emergency',(.421,.031,.021),.299,.241)
 k.silk=solid('Filaments   /   white',(.636,.753,.763),.278,.483)
 k.spark=glow('Arc   /   ember',(1.,.343,.081),28.18)
 k.flash=glow('Arc   /   plasma',(1.,.736,.411),49.51)
 k.alum=glow('Arc   /   filings',(.456,.683,.719),.83)
 if not opt.no_cast:
  cast=d.folder('01   /   Chase',s.collection)
  rigs=d.actors(s,cast,SRC/'clap.npz',{0:[(896,917)],1:[(875,924)]},(),expressions={'Snarl':[(875,.19),(883,.68),(885,1.),(891,.583),(901,.137)]})
  for idx,r in rigs.items():r.scale=((1.075,1.135)[idx],)*3;r.hide_set(True)
  contact(cast)
 optics(s,d.folder('02   /   Pursuit lens',s.collection),{16:(875,924,'Arc front')},CAM)
 body(d.folder('03   /   Electrical cabinets',s.collection),k)
 silk(d.folder('04   /   Filaments',s.collection),k)
 lighting(d.folder('05   /   Practicals',s.collection))
 if not opt.no_fx:shower(d.folder('06   /   Busbar failure',s.collection),k)
 if not opt.no_air:air(d.folder('07   /   Pressure wave',s.collection),k)
 for f,name in [(883,'Arms wide'),(885,'Clap'),(896,'Runner appears'),(908,'Overtaken'),(915,'Pitch'),(918,'Through')]:s.timeline_markers.new(name,frame=f)
 s['Camera aperture']='3840 × 1608 | 24000/1001. Native animation. No footage overlay.'
 d.glowstage(s,.31,.553,2.67)
 if (SRC/'Clap.md').exists():bpy.data.texts.new('00    /    Read me').write((SRC/'Clap.md').read_text())
 bpy.data.orphans_purge(do_recursive=True)
 opt.name='Clap' if opt.name=='Assembly' else opt.name
 d.publish(s,opt,ROOT/(opt.name+'.blend'),883,[875,883,884,885,887,891,897,901,908,912,916,921])
if __name__=='__main__':main()
