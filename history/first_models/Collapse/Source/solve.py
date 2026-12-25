"""One climbing setup across three scales and the corresponding counterweight setup.
The actors are solved at full scale. Occluded poses are staged, not recovered motion capture.
"""
from pathlib import Path
import sys,json
here=Path(__file__).resolve().parent;unit=here.parents[1]/'Unit'
sys.path.insert(0,str(unit))
from motion import *
from scipy.optimize import least_squares
from math import sin,cos,exp,pi
source=json.loads((ROOT/'analysis/camera.json').read_text())
shots={38:(1895,1923),42:(2028,2066),43:(2067,2123),44:(2124,2187),52:(2518,2566)}
optics={38:38.,42:40.,43:36.,44:67.,52:23.1}
def to_lens(f,j):
    src=source[f-1];F=optics[j]*480/36.
    angle=np.degrees(src['angle'])
    if j==38:
        view=cam([0.,-.76,2.501],[258.,71.],2.594,F,view_matrix(141.,-28.6,-11.+angle))
    elif j==42:
        view=cam([0.,-.807,2.202],[227.,145.],3.458,F,view_matrix(77.38,9.36,-2.19+angle))
    elif j==43:
        view=cam([0.,-.813,1.406],[155.,117.],9.194,F,view_matrix(71.2,6.984,1.44+angle))
    elif j==44:
        view=cam([0.,-.81,1.406],[282.,52.],101.281,F,view_matrix(82.6,2.226,.0+angle))
    elif j==52:
        view=cam([0.,-.3,0.],[240.,47.611],24.33,F,view_matrix(14.21,-36.41,-2.19+angle))
    return view,F*src['scale'],np.asarray([src['x']*.5,src['y']*.5])
def display(r,p):
    cam,F,offset=r
    return project(p,cam,F)+offset
def world(r,u,v,d):
    camera,F,offset=r
    return from_view(np.array((u,v))-offset,d,camera,F)
def breath(f):
    # Shift of weight with the face turn and web strain. Feet are solved afterwards.
    return take(f,[
        (1895,-.022,-.92,1.412,173.,7.,-.91,11.,8.,.0,1.,35.,1.),
        (1902,.032,-.934,1.37,171.,4.,1.21,16.,12.,2.,6.,38.,-4.),
        (1912,.021,-.934,1.364,174.,2.,1.33,17.,12.,1.,18.,26.,4.),
        (1923,.0,-.9,1.391,177.,5.,.382,14.,4.,2.,21.,31.,4.),
        (2028,.0,-.942,1.359,168.,5.,-.82,-7.,9.,-.81,-33.,-3.,6.),
        (2033,-.033,-1.026,1.382,163.,1.,-.5,-9.,6.,-.57,-35.,-11.,11.),
        (2038,-.049,-1.068,1.371,161.,-3.,-1.65,-6.,8.,1.42,-42.,-6.,5.),
        (2043,-.041,-1.127,1.327,165.,.8,1.18,3.,10.,.89,-22.,10.,3.),
        (2047,-.011,-1.097,1.271,166.,3.,.27,10.,9.,.39,-17.,13.,-10.),
        (2052,.026,-1.067,1.292,163.,4.,.67,15.,9.,1.21,-31.,17.,5.),
        (2056,.043,-1.172,1.313,162.,-8.,-.26,9.,6.,-2.36,-34.,-32.,-1.),
        (2059,.062,-1.168,1.271,169.,-3.,-.13,7.,3.,1.,-17.,-19.,-8.),
        (2063,.011,-1.129,1.372,172.,4.,-.517,6.,7.,-1.13,-19.,6.,8.),
        (2066,.012,-1.035,1.411,177.,3.,1.6,2.,8.,1.03,-26.,12.,5.),
        (2067,.031,-1.004,1.392,177.,5.,1.631,6.,8.,1.,-32.,9.,5.),
        (2081,.044,-1.087,1.318,174.,5.5,-1.512,6.,6.41,-1.,-31.,12.,2.),
        (2094,.027,-1.01,1.369,171.,3.,-.1,8.,6.,.5,-18.,12.,6.),
        (2100,-.004,-.971,1.389,174.,3.,.4,7.,8.,1.1,-13.,14.,2.),
        (2108,.02,-.983,1.407,171.,5.,-.6,8.,5.,-2.,-19.,-16.,1.),
        (2112,.03,-1.088,1.329,172.,4.,.31,9.,4.,-4.,-21.,-7.,6.)])
def giant(f,j):
    a=breath(f)
    tx=spine(H,a[:3],a[3:6],a[6:9],a[9:])
    for side in [-1,1]:
        front=side<0
        floor=.722 if front else .13
        ank=V(.644 if front else .252,-.384 if front else -.379,floor)
        pole=hip(H,tx,side)+V(.82 if front else -.45,1.46,.51)
        leg(H,tx,side,ank,pole,V(.092,-.092,-.881) if front else V(.0,.29,-.31),-37 if front else 7)
        anchor=V(.755 if front else -.621,-.207 if front else -.194,2.033 if front else 2.334)
        pole=V(1.17 if front else -1.331,-.71,1.732 if front else 1.936)
        if j==42 and front:anchor+=V(.061,.0,-.013)
        fam=.115*sin(f*.51)+.478
        arm(H,tx,side,anchor,pole,dorsal=V(.24 if front else -.18,-1.,.196),distal=V(.81 if front else -.36,.047,.43 if front else .93),curls=[fam*.5,fam*.611,fam*.697,fam*.8,.31],spread=5.,thumb=9.)
    return tx
def rider(f,j,h):
    # The stuntman lands behind the trapezius. Follow the jump with both knees.
    raw=take(f,[
        (1895,3.79,-2.81,3.71,206,19,-3,5.,17.,4.,3.,34.,2.),
        (1898,1.162,-1.561,2.793,196,-4.,-22.,12.,24.,-2.,-21.,32.,10.),
        (1901,.987,-1.472,2.53,191,13.,-15.,9.,15.,-8.,-28.,14.,-4.),
        (1905,.638,-1.472,2.066,171,9.,7.,14.,29.,9.,-6.,8.,5.),
        (1910,.529,-1.361,2.098,165,10.,4.,12.,28.,3.,7.,9.,2.),
        (1915,.47,-1.402,2.118,165,13.,5.,12.,23.,0.,-8.,17.,2.),
        (1923,.516,-1.401,2.103,163,6.,3.,11.,28.,0.,-4.,22.,1.),
        (2028,.26,-1.606,2.144,152,12.,3.,12.,23.,9.,-14.,14.,2.),
        (2034,.312,-1.796,2.11,159,3.,4.,0.,19.,14.,-7.,10.,3.),
        (2038,.337,-1.846,2.047,169,2.,1.,-6.,8.,12.,-9.,13.,-9.),
        (2042,.299,-1.703,1.992,159,8.,4.,-7.,19.,6.,-7.,14.,-3.),
        (2047,.288,-1.742,1.946,142,16.,7.,19.,24.,.5,-12.,9.,-1.),
        (2052,.249,-1.669,2.083,151,16.,16.,12.,23.,-7.,-23.,7.,.2),
        (2056,.363,-1.932,2.139,139,8.,26.,5.,25.,-.28,-1.,16.,-2.),
        (2062,.263,-1.839,2.16,155,7.,13.,-3.,19.,-2.,-11.,18.,1.),
        (2066,.219,-1.672,2.191,162,14.,5.,11.,20.,3.,-31.,8.,-4.),
        (2067,.202,-1.643,2.218,159,6.,-.8,14.,25.,-2.,-3.,3.,.41),
        (2097,.163,-1.497,2.194,161,13.,2.,13.,19.,-1.,4.,19.,5.),
        (2103,.196,-1.484,2.229,162,12.,1.,13.,17.,2.,-4.,21.,3.),
        (2111,.192,-1.596,2.114,149,2.,7.,14.,17.,-.61,-6.,26.,4.)])
    t=spine(S,raw[:3],raw[3:6],raw[6:9],raw[9:])
    leap=1.-eased(f,1899.,1905.)
    slap=eased(f,2037.,2043.)*(1.-eased(f,2052.,2057.))
    recoil=eased(f,2052.,2057.)*(1.-eased(f,2057.,2064.))
    for side in (-1,1):
        main=side<0
        p=hip(S,t,side)
        heel=at(h,'Spine',V(.412 if main else -.214,.375,2.027 if main else 1.772))
        if main and 2028<=f<2043:heel+=V(.149,-.156,-.327)*(1.-eased(f,2039,2043))
        heel=interp(heel,p+V(-.416 if main else .534,.278 if main else -.377,-.616),leap)
        pole=p+V(.48 if main else -.663,.413,.807 if main else .37)
        leg(S,t,side,heel,pole,V(.001,.93,.36 if main else -.36),(-18. if main else 26.))
        pivot=shoulder(S,t,side)
        anchor=at(h,'Chest',V(.182 if main else -.204,.257,2.162 if main else 2.299))
        pole=pivot+V(.827 if main else -.884,-.265,-.62)
        if main:
            anchor+=V(.197,-.059,.178)*slap+V(.33,-.377,.079)*recoil
            if j==38:anchor+=V(.133,-.036,.105)
            leg_pull=V(.34,-.63,.24)
        else:
            anchor+=V(-.11,-.19,.09)*recoil
            leg_pull=V(-.394,.28,.261)
        anchor=interp(anchor,pivot+leg_pull,leap)
        arm(S,t,side,anchor,pole,extend=.204 if main else .115,twist=26 if main else -17,curls=.938 if main else .34,spread=4.)
    return t
def away(f,j,projection,h,t):
    # Release at the crumbling handhold. Separation in full XYZ before the stationary 67 mm camera.
    a=eased(f,2109.,2117.)
    fallen=take(f,[(2109,153,119,9.09,0),(2111,137,118,8.82,23),(2114,85,139,8.57,64),(2118,52,134,8.661,81),(2123,-23,154,8.371,126)])
    if j==44:
        a=1.
        fallen=take(f,[(2124,284,103,101.,92),(2130,276,101,99.,113),(2140,265,124,97.,145),(2151,255,133,96.,197),(2161,251,152,94.,244),(2171,243,177,94.,279),(2181,242,225,91.,331),(2187,253,247,90.,368)])
    ix=projection[0][1];spin=rotate(ix[:,1],-fallen[3])@rotate(Z,-.46*fallen[3])
    root=start(H,h,'Pelvis');landing=interp(root,world(projection,*fallen[:3]),a)
    t0=rotate_about(h,root,spin,landing-root)
    extra=ix@V(-.45*a,.052*a,-.15*a)
    t1=rotate_about(t,root,spin,landing-root+extra)
    if j==44:
        sx,sy,sd,angle=take(f,[(2124,254,129,101.,14.),(2132,259,136,98.,-42.),(2141,251,149,98.,-101.),(2152,243,159,96.,-162.),(2161,236,179,94.,-207.),(2171,223,189,92.,-266.),(2187,231,255,88.,-371.)])
        r=start(S,t1,'Pelvis')
        t1=rotate_about(t1,r,rotate(ix[:,1],angle),world(projection,sx,sy,sd)-r)
    if a>.48:
        for sk,body in [(H,t0),(S,t1)]:
            B=body['Chest'][:3,:3]
            for i,sd in enumerate([-1,1]):
                spread=eased(a,.47,1.)
                sh=shoulder(sk,body,sd);wrist=start(sk,body,'Hand'+sfx(sd))
                v=V(sd*.83,-.27,(.42 if i==0 else .86)+.18*sin(f*.31))
                target=sh+B@v*(1. if sk.h else .63)
                arm(sk,body,sd,interp(wrist,target,spread),sh+B@V(sd*.81,.48,-.11),curls=.81 if not sk.h and sd<0 else .23)
    return t0,t1
def dragged(f):
    a=sin(.18*(f-2518))
    h=spine(H,[0.,1.836+.076*a,.977+.055*a],[4.,33.,.0],[.0,15.,0.],[-13.,-27.,6.])
    for sd in [-1,1]:
        d=hip(H,h,sd)
        leg(H,h,sd,[sd*.561,1.71,.131],d+V(.59*sd,-1.01,.0),[.21*sd,-.91,-.32])
        arm(H,h,sd,[sd*.823,1.15,.603+.084*a],[sd*1.235,1.662,1.05],curls=.63)
    t=spine(S,[2.,100.,1.22],[0.,0.,0.])
    return h,thrown(S,t,np.eye(3),np.array([[-1,0,0,-1,0,-.3],[1,0,0,1,0,-.3],[-.1,0,-1,0,0,-1],[.1,0,-1,0,0,-1]]))
def aimed(f,j,r,h,s):
    # A small damped dolly, cant and performance correction. The wall hand and shoulder are weighted
    # independently from the eye observations. Feet and the off-hand are replanted after the solve.
    if j not in (38,42):return r,h,s
    (eye,q),F,off=r
    if j==42:
        goals=take(f,[(2028,266,66,181,51,109,127,388,150),
                      (2033,245,44,130,34,93,141,397,140),
                      (2038,222,51,110,39,89,139,385,134),
                      (2042,237,79,136,43,94,128,391,139),
                      (2047,289,99,162,61,112,142,378,159),
                      (2052,237,77,153,49,94,126,381,153),
                      (2056,182,63,127,48,83,131,383,145),
                      (2060,199,68,144,45,106,119,393,129),
                      (2066,274,81,179,35,141,118,393,148)]).reshape(4,2)
        wt=np.array([8.,5.,9.,9.])[:,None]
    else:
        goals=take(f,[(1895,315,113,-243,-211,-289,-120,271,250),
                      (1899,346,91,59,-83,118,38,271,250),
                      (1902,347,83,151,-3,115,71,257,245),
                      (1905,335,87,174,33,112,103,264,251),
                      (1912,310,96,184,43,128,111,271,250),
                      (1923,303,106,163,37,119,126,244,296)]).reshape(4,2)
        wt=np.array([6.,7.,11.,500.])[:,None]
        if f<1901:wt[1:3]=300.
    target=start(S,s,'Pelvis')
    hh=at(h,'Head',[0.,-.116,2.567]);green=end(H,h,'Hand.R')
    skull=at(s,'Head',[0.,-.078,1.684])
    def trans(x):return q@V(x[4],x[6],x[5])
    def reshape(x):
        return (eye+q@V(x[0],x[2],x[1]),q@rotate(Z,x[3])),F,off
    def errors(x):
        d=trans(x);z=reshape(x)
        s1=target+d;h1=rotate(q[:,1],x[7])@(skull-target)+s1
        uv=display(z,[hh,h1,s1,green])
        return np.r_[((uv-goals)/wt).ravel(),x/[.21,.17,.38,2.,.19,.19,.106,15.]]
    sol=least_squares(errors,np.zeros(8),max_nfev=8,bounds=([-1.,-.31,-.62,-4.6,-.33,-.30,-.23,-28.],[1.,.31,.62,4.6,.33,.25,.23,28.])).x
    s1=rotate_about(s,target,rotate(q[:,1],sol[7]),trans(sol))
    for sd in [-1,1]:
        z=sfx(sd)
        a=start(S,s1,'UpperArm'+z);b=start(S,s1,'Forearm'+z)
        delta=.214 if sd==-1 else .098
        w=start(S,s,'Hand'+z)
        aim=w+norm(w-start(S,s,'Forearm'+z))*delta
        d=eased(f,1899.,1905.)*.94
        if sd==-1:d*=1.-eased(f,2050,2055)*(1-eased(f,2058,2065))
        aim=interp(start(S,s1,'Hand'+z)+norm(start(S,s1,'Hand'+z)-b)*delta,aim,d)
        arm(S,s1,sd,aim,b,extend=delta,curls=.939 if sd<0 else .34,twist=23 if sd<0 else -17)
        newfoot=start(S,s1,'Foot'+z)
        foot=interp(newfoot,start(S,s,'Foot'+z),eased(f,1899.,1905.)*.73)
        leg(S,s1,sd,foot,start(S,s1,'Shin'+z),end(S,s1,'Foot'+z)-newfoot)
    # Screen-directed arm recoil: the gauntlet must clear the wrist and silhouette.
    ref=reshape(sol);(eye,angles),F,off=ref
    if j==38:
        # Short eye line from above: start at the window, glance left and look down at the street.
        p=start(H,h,'Head')
        stare=take(f,[(1895,.128,-.915,-.418),(1901,.337,-.821,-.373),(1906,.7,-.595,-.32),
              (1912,.21,-.801,-.583),(1916,.11,-.752,-.592),(1923,.16,-.818,-.506)])
        old=h['Head'][:3,:3]@V(0,-1,0)
        rot=align(old,interp(old,angles@norm(stare),.88))
        h['Head']=move(rot,p,p)@h['Head']
        pts=take(f,[(1895,257,95,229,144,296,15),(1899,203,78,156,132,234,36),
             (1902,186,95,156,152,226,41),(1907,144,111,105,111,220,54),
             (1912,148,100,91,102,219,54),(1917,149,111,97,106,224,53),(1923,162,118,101,113,223,54)])
        wt=eased(f,1898,1903)
    else:
        pts=take(f,[(2028,154,85,131,85,219,98),(2034,142,103,111,76,212,88),
           (2038,165,98,141,124,204,82),(2042,159,105,125,106,207,84),
           (2047,168,92,117,93,209,97),(2052,157,98,123,73,195,105),
           (2056,113,85,84,68,183,81),(2060,133,79,95,62,187,93),
           (2066,175,77,131,70,206,84)])
        wt=.91
    for sd in [-1,1]:
        side=sfx(sd)
        w=start(S,s1,'Hand'+side);el=start(S,s1,'Forearm'+side)
        dep=(w-eye)@angles[:,1];sdist=(shoulder(S,s1,sd)-eye)@angles[:,1]
        if sd<0:
            a1=world(ref,*pts[:2],sdist-.294 if j==38 else sdist-.139)
            a2=world(ref,*pts[2:4],sdist-.139 if j==38 else sdist-.144)
        elif j==38:
            a1=world(ref,*pts[4:],sdist+.539);a2=world(ref,202,76,sdist+.36)
        else:continue
        arm(S,s1,sd,interp(w,a1,wt),interp(el,a2,wt),curls=.947 if sd<0 else .41,twist=9 if sd<0 else -17)
    return ref,h,s1


def main():
    rows=[];times=[];poses=[]
    for j,(a,b) in shots.items():
        for f in range(a,b+1):
            camref=to_lens(f,j);(p,q),F,offset=camref
            if j!=52:
                h=giant(f,j);s=rider(f,j,h)
                if f>2109:h,s=away(f,j,camref,h,s)
            else:h,s=dragged(f)
            camref,h,s=aimed(f,j,camref,h,s);(p,q),F,offset=camref
            row={'frame':f,'shot':j,'eye':p.tolist(),'axes':q.tolist(),'lens':F*36/480.,'shift_x':-offset[0]/480.,'shift_y':offset[1]/480.}
            names={'green':at(h,'Head',[0.,-.116,2.567]),'mask':at(s,'Head',[0.,-.078,1.684]),
                'kk':start(H,h,'Pelvis'),'back':at(h,'Chest',[0.,.277,2.224]),
                'spine':at(h,'Chest',[.456,.128,1.958]),'hand':end(H,h,'Hand.R'),
                'ankle':start(H,h,'Foot.R'),'root':start(S,s,'Pelvis'),
                'thumb':end(S,s,'Hand.L'),'wrist':start(S,s,'Hand.R')}
            for k,v in names.items():row[k]=v.tolist()
            if f in [1899,1903,1912,1923,2028,2038,2047,2056,2066,2067,2100,2115,2123,2140,2161,2546]:
                print(f,*[k+str(display(camref,names[k]).round(0).astype(int).tolist()) for k in ['green','mask','kk','hand','root','wrist']])
            rows.append(row);times.append(f);poses.append([flatten(S,s),flatten(H,h)])
    (here/'blocking.json').write_text(json.dumps(rows))
    np.savez_compressed(here/'motions.npz',frames=times,poses=poses)
if __name__=='__main__':main()

