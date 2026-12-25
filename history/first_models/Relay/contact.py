"""Handle motion, phase changes, two-handed placement and the energy cuff."""
from stage import *
from glove import Hand
from anatomy import normal,surf
sys.path.insert(0,str(ROOT.parent/'Gauntlet'))
import attach
def chart(d,z=Z):
    z=unit(z);d=unit(V(d)-z*z.dot(d))
    return M((d,z.cross(d),z)).transposed()
def seat(sc,times):
    c=append(sc,ROOT/'Beacon.blend','BEACON   /   Contact module')
    root=c.all_objects['BEACON | CONTROL']
    root.scale=(1.151,)*3 if times==S41 else (1.039,)*3
    tracks={}
    for f in times:
        q=VIEWS[f]
        if times==S39:
            lev,red,depth=I([(1924,.857,.0,.0),(1927,.934,.0,.017),(1928,.006,.18,.33),(1929,.003,1.,.628),
               (1930,.889,1.,.72),(1933,.954,1.,1.),(1934,.006,1.,.973),(1935,.0,1.,.941),(1936,.954,1.,.946),(1939,.956,1.,.941),
               (1940,.0,1.,.947),(1941,.0,1.,.943),(1942,.981,1.,.939),(1945,.982,1.,.919),(1946,.0,1.,.94),(1949,.0,1.,1.),
               (1951,.067,1.,.693),(1952,.0,.92,.081),(1953,.247,.136,.0),(1954,.98,.0,.0),(1956,.26,.0,.0),(1958,.0,.0,.0)],f)
            z,tilt,roll,yaw=I([(1924,.103,-4.,13.,-7.),(1926,.079,7.,4.,-4.),(1927,.039,2.,5.,-3.),
                (1928,.0012,.8,1.7,-1.5),(1931,.0007,.0,.0,.0),(1936,.00042,.0,.0,.0),(1948,.0004,.0,.0,.0),
                (1950,.0047,.0,.0,.0),(1951,.027,11.,13.,3.),(1952,.079,33.,21.,7.),(1953,.124,47.,29.,11.),
                (1954,.139,44.,26.,9.),(1955,.132,53.,34.,9.),(1957,.112,54.,21.,27.),(1958,.104,56.,11.,37.)],f)
        else:
            # The red diode flashes while the opposing pressure tries to engage the catch.
            red=1.;lev=.915 if f in [1985,1986,1987,1988,1992,1993,1994,1995,1996,1997,2000,2001,2002,2003,2006,2007,2008,2009,2012,2013,2014,2015,2017,2018,2019,2020,2023,2024,2025,2026] else .007
            depth=.821+.159*sin(f*.784)
            z=.00032+.00059*(1.-depth)
            tilt=roll=yaw=.0
        target=q.plane(*q.target,z+.00391)
        point=target-V((0.,0.,.00391))
        rot=R(tilt,roll,180.+yaw)
        root['level']=float(lev);root['failure']=float(red);root['press']=float(depth)
        for name in ['level','failure','press']:root.keyframe_insert(data_path='["'+name+'"]',frame=f)
        tx(root,f,point,rot)
        tracks[f]=(point,rot)
    linear(root);root.animation_data.action.name='T | signal, travel, capture and release'
    return root,tracks
def blend(a,b,t):
    return tuple((1.-t)*np.asarray(x,float)+t*np.asarray(y,float) for x,y in zip(a,b))
PINCH=([[17.,47.,39.],[27.,63.,48.],[34.,72.,44.],[39.,74.,46.],[21.,18.,14.]],
       [5.,3.,.0,-7.,-21.],[2.,4.,7.,4.,-26.])
PRESS=([[7.,11.,9.],[8.,13.,8.],[12.,18.,14.],[14.,23.,21.],[8.,18.,21.]],
       [-4.7,-.9,1.2,3.2,-37.],[1.,.0,-1.,-3.,-24.])
OPEN=([[3.,7.,4.],[6.,8.,4.],[8.,11.,6.],[12.,14.,8.],[6.,11.,21.]],
       [-13.6,-4.7,5.6,19.3,-46.],[4.,1.,-4.,-7.,-39.])
SPLAY=([[4.,7.,4.],[6.,7.,6.],[6.,9.,9.],[7.,15.,12.],[2.,17.,14.]],
       [-14.,-5.,5.7,18.6,-54.],[3.,1.,-.0,-4.,-21.])
R_A=[ # Median index/middle fingertip in the receiving hand.  Angle from screen right.
(1924,655,292,166.,.0),(1927,826,275,169.,.0),(1928,874,259,161.,.0),(1931,672,282,159.,.0),
(1933,564,325,158.,.0),(1935,527,359,152.,.0),(1937,509,332,159.,.0),
(1939,494,286,164.,.0),(1941,503,265,157.,.0),(1944,542,193,154.,.0),
(1946,619,208,145.,.004),(1948,655,244,139.,.0),(1950,755,224,144.,.0),
(1952,762,255,145.,.0),(1954,774,302,154.,.0),(1956,757,345,152.,.0),(1958,740,328,161.,.0)]
R_B=[(1985,819,292,169.,.0),(1989,887,286,166.,.0),(1992,922,256,163.,.002),
(1995,746,232,175.,.0),(1998,707,229,169.,.0),(2001,737,171,174.,.0),(2003,855,224,169.,.0),
(2005,924,214,166.,.0),(2008,875,278,171.,.0),(2011,827,284,171.,.0),
(2014,817,277,167.,.0),(2018,848,282,176.,.0),(2020,824,264,171.,.0),
(2022,705,189,167.,.0),(2024,686,196,166.,.0),(2027,721,206,171.,.0)]
def hand_at(q,x,y,clearance=.0):
    p=q.plane(x,y,.011+clearance)
    for k in range(4):
        z=surf(p.x,p.y)
        p=q.plane(x,y,z+.011+clearance)
    return p
def bearing(theta):return V((cos(rad(theta)),sin(rad(theta)),.0))
def right(sc,times):
    a=Hand(sc,-1)
    socket,ctrl,module=attach.mount(sc,a.wrist,link=False)
    attach.release_action(ctrl)
    socket.location=(-.131,.0,-.0037);socket.scale=(.863,)*3;socket.rotation_euler.x=rad(23.)
    for f in times:
        q=VIEWS[f]
        x,y,yaw,gap=I(R_A if times==S39 else R_B,f)
        pivot=hand_at(q,x,y,gap);norm=normal(pivot.x,pivot.y)
        axis=chart(bearing(yaw+q.h),norm)
        tight=.148+.087*cos(f*.386)
        angles,az,roll=blend(SPLAY,PRESS,tight)
        angles[:4]+=np.array([[2.31,8.3,6.5],[1.9,7.8,6.7],[2.21,8.41,7.67],[3.31,9.48,8.24]])
        tips=a.grip(f,angles,az,roll,(2.9+2.4*cos(.319*f),-8.+2.1*sin(.211*f)))
        pose=axis@R(-4.83+2.1*sin(.411*f),2.28+1.82*sin(.31*f),.0)
        origin=pivot-pose@((tips[0]+tips[1])*.5)
        tx(a.wrist,f,origin,pose)
        dep=.035+.017*sin(f*.28)
        for prop,value in [('deploy',dep),('jaw',.041),('grip',.267+.092*sin(f*.259)),('panel',.034),('charge',.0)]:
            ctrl[prop]=float(value);ctrl.keyframe_insert(data_path='["'+prop+'"]',frame=f)
    ctrl.animation_data.action.name='GX | Stabilize';a.finish()
    return a
def left(sc,times,signal):
    a=Hand(sc,1)
    for f in times:
        q=VIEWS[f];point,base=signal[f]
        if times==S39:
            pinch,spread,yaw,pitch,axle,elbow=I([
             (1924,1.,.0,17.,-8.,-13.,-4.),(1927,1.,.0,27.,-11.,-16.,9.),
             (1929,1.,.0,28.,-7.,-18.,14.),(1932,1.,.0,37.,-6.,-18.,17.),
             (1933,1.,.0,38.,-7.,-24.,18.),(1934,.764,.077,27.,-6.,-16.,9.),
             (1935,.41,.247,14.,1.,-9.,-4.),(1936,.19,.784,11.,2.,-7.,-5.),
             (1938,.0,.91,12.,4.,-4.,2.),(1941,.0,1.,23.,2.,-4.,.0),(1944,.0,.931,21.,4.,-6.,.0),
             (1946,.0,.683,42.,7.,-9.,-5.),(1947,.0,.32,47.,7.,-6.,-3.),(1948,.027,.0,41.,4.,-11.,1.),
             (1949,.162,.0,29.,1.,-13.,2.),(1950,.416,.0,21.,-1.,-19.,-4.),(1951,.89,.0,11.,-5.,-34.,-7.),
             (1952,1.,.0,8.,-11.,-44.,-19.),(1954,1.,.0,18.,-12.,-51.,-24.),(1956,1.,.0,32.,-12.,-42.,-11.),
             (1958,1.,.0,33.,-11.,-37.,-7.)],f)
        else:
            pinch=.0
            spread,yaw,pitch,axle,elbow=I([(1985,.0,6.,4.,-9.,-7.),(1989,.0,9.,6.,-11.,-8.),
              (1992,.063,17.,7.,-13.,-12.),(1995,.127,29.,9.,-11.,-11.),
              (1997,.169,39.,7.,-8.,-8.),(1999,.084,36.,5.,-5.,-3.),(2001,.027,28.,6.,-5.,-1.),
              (2003,.0,24.,7.,-11.,-3.),(2006,.0,9.,4.,-11.,-4.),(2008,.0,11.,4.,-7.,-5.),
              (2011,.0,13.,8.,-8.,-5.),(2014,.0,13.,7.,-9.,-2.),(2018,.0,22.,7.,-12.,-6.),
              (2021,.0,31.,6.,-13.,-9.),(2024,.0,36.,6.,-9.,-6.),(2027,.0,38.,8.,-12.,-6.)],f)
        angles,az,roll=blend(blend(PRESS,OPEN,spread),PINCH,pinch)
        if times==S41:
            az[0]-=2.7;az[1]+=2.2
            yaw+=I([(1985,13.),(1994,12.),(1999,5.),(2004,4.),(2010,8.),(2018,13.),(2025,6.)],f)[0]
            pitch-=1.93
            elbow+=9.61
            angles[4]+=[.67,7.6,8.7]
        tips=a.grip(f,angles,az,roll,(3.491+1.688*sin(.207*f),elbow))
        rot=R(axle,pitch,yaw+q.h)
        row=(tips[0]+tips[1])*.5
        grasp=(tips[0]+tips[4])*.5
        finger=row.lerp(grasp,pinch)
        # Relative target in the beacon frame; pressure established at index and middle contact.
        goal=point+base@V((.0143-.0142*pinch,.0,.01261+.0027*pinch))
        if times==S39 and 1934<=f<=1951:
            x,y,z=I([(1933,400.,270.,.011),(1934,373.,280.,.029),(1935,315.,298.,.048),(1936,249.,291.,.069),
                (1937,172.,286.,.073),(1939,112.,277.,.079),(1941,92.,254.,.084),(1942,101.,216.,.093),
                (1944,131.,151.,.138),(1945,307.,126.,.129),(1946,484.,121.,.093),
                (1947,529.,192.,.069),(1948,553.,265.,.043),(1949,519.,303.,.037),(1950,479.,307.,.031),
                (1951,431.,327.,.03)],f)
            free=q.plane(x,y,z+surf(point.x,point.y))
            goal=free.lerp(goal,.479 if f==1951 else .0)
        tx(a.wrist,f,goal-rot@finger,rot)
    a.finish();return a

