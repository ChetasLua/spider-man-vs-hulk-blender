"""Wire unit: solve 98 bones, two wrist contacts, falling trophy, tracking head, clock and wall catches."""
from pathlib import Path
import sys,json
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'Unit'))
from motion import *
from math import sin,cos,pi
cuts={s['id']:(s['start'],s['end'],s['title']) for s in json.loads((ROOT/'analysis/shots.json').read_text()) if 22<=s['id']<=37}
canvas=json.loads((ROOT/'analysis/camera.json').read_text())
def giant(j,f,u):
    roll=3*cos(f*.121);y=31+12*sin(f*.091)
    hang=eased(f,1293,1304)
    base=V(-.2+.09*sin(f*.12),-.749+.08*cos(f*.197),.419+.171*sin(f*.117))
    if j==22:
        wt=eased(f,1191,1223);fall=eased(f,1202,1294)
        p=V(.12+.7*wt,1.752-5.614*wt+2.337*fall,1.162+.34*sin(wt*3.3)-24.741*fall)
        q=R(187.-wt*212+fall*249,7.+wt*141-249*fall,-8.-87*wt+121*fall)
        t=torso(H,p,q,q@R(7,6,4),q@R(-23,16,9))
        thrown(H,t,q,[[1.,-.45,.423, .27,-.97,.41],[-1.,-.71,.07, .1,-1.,.24],[.23,-.22,-.79,.36,.41,-.82],[-.49,-.58,-.4,-.15,.66,-.72]],.31)
    else:
        if j==23:base=interp(V(1.53,-1.31,2.7),base,hang)
        if j in (32,34,35,37):base[1]=-.68+.151*eased(f,1695,1712)
        p=base
        t=spine(H,p,[-72.+y*.39,11.,roll],[y*.43,-13.,-8.],[y*.49,8.+16.*cos(f*.112),-5.])
        for sd in [-1,1]:
            sh=shoulder(H,t,sd)
            if sd==1:
                w=V(.38,-.241,2.213);pole=sh+V(.69,-.23,.71)
            else:
                w=sh+V(-.607,-.946,.017+.317*sin(f*.084))
                if j in [23,24,25]:
                    wind=sin((f-1295)*.104)
                    w=sh+V(-.667,-.56+.551*wind,.608*cos(f*.14))
                    if j==24:w=sh+V(-.7,.554*sin(u*pi*3),.164)
                if j==28:w=sh+V(-.742,-.817+.691*eased(f,1574,1595),.583*cos(u*pi))
                if j>30:w=sh+V(-.893,-.194+.214*sin(f*.32),-.343+.51*sin(f*.13))
                pole=sh+V(.167,-.817,-.46)
            arm(H,t,sd,w,pole,curls=.71 if sd<0 else .41,spread=7.,extend=.114)
            foot=p+V(sd*.648,.41,-.81 if sd==1 else -1.01)
            leg(H,t,sd,foot,p+V(sd*.697,-.31,-.49),V(-.23,.58,-.61))
    return t
def make(j,f,u):
    h=giant(j,f,u)
    hit=end(H,h,'Hand.R');hd=at(h,'Head',V(0.,-.121,2.601));hp=start(H,h,'Pelvis')
    angles=(4.,-24.,-2.);target=hd;uv=V(237.,87.);dist=3.1;lens=35.
    tilt=-5.;az=-34.;roll=0.;p=hit+V(-.55,-.08,.13)
    if j==22:
        wt=eased(f,1198,1223);fall=eased(f,1206,1293);sprint=eased(f,1167,1192)
        p=hp+V(-.374+1.041*wt-.624*(1.-sprint),.58+1.916*(1-sprint)-2.31*wt+1.07*fall,.13+.994*sprint-.918*wt+1.24*cos(u*5.08)*fall)
        angles=(17.+u*229,12+u*196,53*u)
        xx,yy,dist,az,tilt,roll,lens=take(f,[(1168,244.,178.,1.34,.11,3.4,.0,22.),(1184,237.,146.,1.378,17.,8.,1.,24.),
          (1193,252.,85.,2.321,83.,5.,-7.,25.),(1201,238.,78.,3.011,159.,-8.,17.,22.),
          (1209,218.,96.,4.237,188.,-36.,12.,21.),(1217,279.,82.,4.068,209.,-71.,27.,23.),
          (1236,255.,91.,6.17,209.,-76.,46.,25.),(1254,256.,113.,12.417,202.,-79.,27.,25.),
          (1271,196.,117.,19.241,197.,-79.,34.,24.),(1293,240.,89.,27.432,204.,-86.,34.,24.)])
        target=hp+V(-.17,.018,.742-.418*wt);uv=V(xx,yy)
    if j in (23,24,25):
        a=eased(f,1376,1391)
        angles=(25.+u*92.,-12+u*51,44+118*u)
        p=hit+V(-.553,-.17,.031)+V(-2.421,-4.154,.646)*a
        if j==23:
            az=34.-72*u;tilt=39.-33*u;roll=-16.+14.*u
            dist=8.7-3.1*u;lens=29.;uv=V(288.,66.)
        if j==24:
            az=35.;tilt=2.;roll=-5.;lens=34.;dist=1.47+.24*sin(u*6.23);uv=V(184.,88.)
        if j==25:
            az=-71.;tilt=1.;roll=.13;lens=33.;dist=5.247+3.9*u;uv=V(317.,93.)
    if j==26:
        xx,yy,depth,az,tilt,roll,ya,pa,ro=take(f,[
            (1392,93.,34.,2.247,-58.,-35.,-9.,22.,-61.,-65.),(1406,85.,41.,1.878,-60.,-42.,-15.,38.,-42.,-117.),
            (1427,82.,71.,1.721,-64.,-45.,-20.,35.,-21.,-166.),(1449,97.,69.,1.521,-65.,-47.,-25.,14.,-33.,-203.),
            (1477,111.,98.,1.667,-69.,-51.,-26.,12.,-72.,-231.),(1491,117.,103.,1.568,-73.,-56.,-18.,-12.,-79.,-242.),
            (1504,153.,107.,1.47,-79.,-66.,-2.,-48.,-89.,-270.),(1516,58.,209.,1.135,-77.,-76.,21.,-93.,-117.,-273.)])
        lens=29.4;dist=depth;uv=V(xx,yy);p=V(.016+.019*(f-1392),-6.947-.013*(f-1392),4.984-.066*(f-1392))
        angles=(ya+az,pa,ro);target=p
    if j==27:
        lens=34.;az=-136.+57*u;tilt=-78.+32*u;roll=-21.+78*u
        dist=2.073+u*9.44;uv=V(201.+52*cos(u*5.),84.+13*sin(u*8.));p=V(1.61,-9.04-.51*u,-2.714-9.11*u)
        angles=(-147.+u*225.,-93.+u*144.,-110.+173*u);target=p
    if j==28:
        az=-58.+15.*u;tilt=6.-19.*u;roll=-2.+11*u;dist=1.556+.374*sin(u*4.)
        uv=V(195.+33.*u,73.-21.*u);lens=27.;target=hd*.661+hit*.339
        p=hit+V(1.21-1.*u,-3.64+4.217*u,-5.64+6.41*u)
        angles=(14.,81.,170.*u)
    if j==29:
        az=138.+19*u;tilt=-11.-9.*u;roll=8.+11.*u;lens=26.
        p=V(-2.61+u*4.6,-13.-u*1.74,-2.41+u*4.97);uv=V(154.+271.*u,146.-179.*u)
        target=p;dist=4.237-3.81*u;angles=(147.+u*79.,47.,-47.+144.*u)
    if j==30:
        az=164.+31.*u;tilt=-1.+2.7*sin(5*u);roll=2.-13.*u;lens=29.
        p=V(3.-6.87*u,1.+1.17*sin(u*pi),1.61+.341*cos(u*5.));target=p;dist=8.86-3.*sin(pi*u)
        uv=V(277.-196.*u,83.+43.*sin(5*u));angles=(217.,78.*cos(u*4.14),47.+311.*u)
    if j==31:
        az=65.-109.*u;tilt=11.-8.*u;roll=-14.+23.*u;lens=28.
        p=V(5.14-9.661*u,-3.74+2.37*sin(pi*u),1.441+.451*sin(u*8.));target=hp+.37*Z
        uv=V(223.+61.*u,92.-28.*sin(6.*u));dist=7.231+2.91*u;angles=(133.+175*u,16.,-53.+121.*u)
    if j in (32,35):
        az=(-51.-22.*u) if j==32 else -68.+19.*u;tilt=-1.+3.*u;roll=3.-5.*u;lens=38.
        p=V(9.,-6.,2.);target=hd;dist=1.78-.351*u if j==32 else 1.208+.199*u
        uv=V(279.+31.*u,102.-23.*u);angles=(117.,44.,-75.)
    if j==33:
        l=eased(f,1758,1777)
        az=181.+4.*sin(6.23*u);tilt=5.-8.*u;roll=take(f,[(1719,-68.),(1731,-128.),(1742,-277.),(1756,-331.),(1771,-363.),(1790,-374.)])[0]
        lens=19.;p=V(-.571+1.177*u,7.677-3.61*u-8.86*l,1.813+.114*sin(8*u));target=p
        angles=(-2.+14.*sin(9.*u),17.,roll)
        dist=1.571-.53*sin(pi*u);uv=V(194.+84.*sin(19.*u),284.+59.*sin(9.*u))
    if j==34:
        az=2.+1.*u;tilt=-.25;roll=1.5;lens=46.;p=V(-5.061+11.*u,-3.11,1.002+1.21*sin(u*6.))
        target=hp;dist=10.71;uv=V(240.,124.);angles=(13.,41.,59.+49.*u)
    if j==36:
        az=181.+22.*u;tilt=-.1;roll=-2.;lens=33.;p=V(-7.+12.97*u,-.741,1.33+.41*sin(6.*u))
        target=V(.311+.82*u,0.,1.621);uv=V(217.,87.);dist=9.391;angles=(12.,87.,14.+76.*u)
    if j==37:
        az=61.-47.*u;tilt=31.-45.*u;roll=-27.+18.*u;lens=26.
        p=hp+V(-.73-.633*sin(u*pi),-3.641+2.83*u,-2.22+3.927*u)
        target=hp*.68+p*.32;uv=V(263.,101.);dist=5.06-1.419*u;angles=(46.+95.*u,-33.+59.*u,-41.+48.*u)
    t=spine(S,p,angles,[12.*sin(f*.128),14.,-12.],[24.*cos(f*.139),-13.,11.]);q=t['Pelvis'][:3,:3]
    reach=eased(f,1446,1479)*(1.-eased(f,1493,1514))
    for sd in [-1,1]:
        sh=shoulder(S,t,sd);st=sin(f*.143+sd*.91)
        w=sh+q@V(sd*(.416+.17*st),-.38,.173+.333*cos(f*.064+sd))
        if j==26 and sd<0:w=interp(w,sh+view_matrix(az,tilt,roll)@V(.574,-.324,.09),reach)
        if j==27:w=sh+q@V(sd*.647,-.301,-.121+sd*.36)
        if j in (30,31,34,36,37) and sd<0:w=sh+norm(hit-sh)*.571
        if j==33:w=sh+q@V(sd*(.426+.136*st),-.368,.261+.342*st)
        arm(S,t,sd,w,sh+q@V(sd*.542,.18,-.387),curls=.24+.36*(st+1.)*.5,spread=8.1)
        foot=p+q@V(sd*(.381+.12*st),.31+.22*st,-.586-.167*st);pole=p+q@V(sd*.32,-.5,-.12)
        leg(S,t,sd,foot,pole)
    sh=at(t,'Head',V(0.,-.068,1.721));hand=end(S,t,'Hand.R')
    if j==24:target=sh
    F=lens*480/36.;axis=view_matrix(az,tilt,roll)
    loc,axis=cam(target,uv+V(sin(f*1.234),cos(f*.841))*1.33,dist,F,axis)
    if j==22 and f>=1216 and loc[1]>-1.68:
        loc[1]=-1.68
        axis=align(axis@V(0.,1.,0.),target-loc)@axis
    if j==22 and f<=1193 and loc[1]<.47:loc[1]=.47
    if j==22 and 1193<f<1213 and loc[1]>4.71:loc[1]=4.68
    if j in (23,24,25) and loc[1]>-.474:loc[1]=-.474
    prize=interp(from_view((336.,84.),2.95,(loc,axis),F),hand,eased(f,1446,1492))
    row=dict(frame=f,shot=j,lens=lens,eye=loc.tolist(),axes=axis.tolist(),focus=dist)
    row.update({k:v.tolist() for k,v in [('cap',hd),('chin',sh),('palm',hand),('hook',hit),('body',p),('chest',hp),('prize',prize)]})
    return row,[flatten(S,t),flatten(H,h)]
def run():
    data=[];mats=[]
    for j,(a,b,_) in cuts.items():
        for f in range(a,b+1):
            row,m=make(j,f,(f-a)/(b-a));data.append(row);mats.append(m)
    (here/'orbit.json').write_text(json.dumps(dict(shots=cuts,data=data)))
    np.savez_compressed(here/'orbit.npz',frames=[r['frame'] for r in data],poses=np.asarray(mats))
    print('SOLVED',len(mats))
if __name__=='__main__':run()
