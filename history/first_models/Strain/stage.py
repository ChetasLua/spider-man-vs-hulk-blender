"""Metric placement of stage elements from the registered S56 camera, rolling head and wrist."""
import sys
from pathlib import Path
D=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(D),str(D.parent/'Crush'),str(D.parent/'Gauntlet'),str(D.parent/'Mask'/'Source')]
from cue import *
import forge as g
import finish
SRC=D/'reference'
T=range(2702,2747)
Q=np.load(SRC/'solve.npz');S=float(Q['unit']);F=float(Q['focal'])
CV=Matrix(((1,0,0),(0,0,1),(0,-1,0)))
def turn(x,y,z):
    return CV@r(x,y,z)@CV.transposed()
# Shutter fraction, DOF stop, manual camera sweep around the fastest excursion of the actor.
SHUTTER=[(2702,.223,7.3),(2704,.334,7.2),(2705,.519,6.8),(2707,.693,6.8),(2709,.358,6.99),
 (2710,.379,7.16),(2713,.721,6.38),(2716,.31,7.1),(2720,.427,7.2),(2722,.579,7.1),
 (2725,.287,6.8),(2729,.296,6.75),(2731,.278,6.7),(2737,.191,6.6),(2746,.164,6.29)]
WOBBLE=[(2702,0.),(2706,-.91),(2709,-1.3),(2712,-.6),(2716,.3),(2720,.49),(2725,-.3),(2728,-.46),(2734,-.16),(2737,.0),(2746,.08)]
# # upper cuff entrance, forearm elbow and GAUNTLET bearing. Camera-space samples, depths in m.
GEAR=[
(2702,167,464,.815,257,481,1.04,11.,37.),(2704,177,448,.802,282,467,1.021,12.,32.),
(2706,178,405,.761,349,416,.974,7.,25.),(2708,223,364,.742,396,343,.953,11.,30.),
(2709,246,337,.732,403,310,.933,14.,41.),(2710,223,346,.741,393,311,.94,17.,40.),
(2712,181,375,.769,357,346,.953,16.,35.),(2713,196,391,.759,364,387,.969,8.,32.),
(2715,257,437,.713,396,444,.961,-1.,20.),(2716,284,438,.692,396,447,.943,-7.,17.),
(2718,265,399,.703,383,377,.918,-12.,14.),(2719,248,367,.694,378,362,.923,-13.,11.),
(2720,247,365,.677,383,359,.92,-15.,12.),(2722,227,433,.643,404,424,.917,-5.,13.),
(2723,209,458,.672,398,476,.892,5.,19.),(2725,162,479,.712,379,476,.886,7.,22.),
(2727,136,507,.694,367,491,.863,2.,14.),(2729,123,525,.651,357,484,.844,-9.,7.),
(2731,93,548,.637,324,512,.844,-14.,1.),(2734,51,557,.62,289,523,.831,-15.,1.),
(2737,21,559,.629,274,522,.836,-19.,1.),(2740,11,562,.653,279,521,.862,-18.,3.),
(2743,19,559,.687,275,517,.894,-24.,4.),(2746,13,568,.733,272,513,.931,-24.,6.)]
# Foreground fingers turning together. X/Y oppose the near cartridge; angular roll in degrees.
FIST=[
 (2702,-91,456,.564,-9.,.87),(2705,-34,401,.537,-11.,.93),(2707,26,401,.568,-9.,.94),
 (2709,67,342,.547,-4.,.92),(2711,11,372,.523,1.,.96),(2713,12,429,.544,3.,.98),
 (2715,47,368,.536,17.,1.01),(2716,95,301,.548,27.,1.07),(2717,112,264,.544,24.,1.1),
 (2718,117,199,.556,17.,1.09),(2720,81,151,.516,16.,1.08),(2722,57,184,.498,14.,1.09),
 (2723,58,226,.517,13.,1.05),(2725,63,251,.56,14.,1.01),(2727,31,265,.576,7.,1.),
 (2729,-41,285,.587,-3.,.993),(2731,-93,311,.608,-7.,1.),(2734,-113,343,.631,-7.,1.),
 (2737,-112,366,.64,-8.,1.),(2740,-159,389,.68,-8.,.99),(2746,-224,496,.742,-8.,.983)]
class View:
    def __init__(self,f):
        self.f=f;idx=f-2702
        self.fx=F
        dx,dy=Q['shake'][idx]
        if 2706<=f<=2712:
            dx,dy=interp([(2705,42.7,-51.7),(2707,60.,-68.),(2709,65.,-77.),(2711,57.,-58.),(2713,36.,-27.)],f)
        self.eye=V((-dx*.00119,0.,dy*.00119))
        self.rot=r(x=-dy*.0134,z=dx*.0134)@r(y=interp(WOBBLE,f)[0])
        x,y,scale,a,b,c=Q['params'][idx]
        self.pose=(a,b,c)
        self.scale=scale
        self.d=F*S/scale
        self.head=self.p(x,y,self.d)
        self.turn=self.rot@turn(a,b,c)
        self.focus=.5*sum(self.xy(self.head+self.turn@V((i*.047,-.076,.022)))[2] for i in (-1.,1.))+.0095
        self.shutter,self.stop=interp(SHUTTER,f)
        x,y,d,u,v,q,roll,tilt=interp(GEAR,f)
        a,b=interp([(2702,41.,46.),(2706,6.,4.),(2709,-8.,-4.),(2712,4.,3.),(2716,5.,24.),
            (2719,8.,13.),(2723,9.,28.),(2729,-14.,64.),(2734,-5.,70.),(2746,1.,82.)],f)
        self.elbow=self.p(u+a,v+b,q+.005)
        dx,dy=interp([(2702,-129,99),(2705,-132,68),(2709,-151,21),(2712,-149,35),(2716,-146,37),(2719,-143,37),
            (2723,-149,39),(2727,-134,68),(2731,-121,82),(2737,-142,98),(2746,-151,119)],f)
        dx2,dy2=interp([(2702,9.,21.),(2706,10.,9.),(2709,3.,-8.),(2714,-19.,10.),(2716,-33.,19.),
            (2719,-12.,2.),(2723,-7.,9.),(2727,-24.,37.),(2732,-52.,71.),(2737,-59.,79.),(2746,-61.,81.)],f)
        self.wrist=self.p(x+dx+dx2,y+dy+dy2,d)
        aim=unit(self.rot@V((-1.,-1.41,math.sin(deg(roll)))))
        lateral=unit((self.rot@Z).cross(aim))
        self.bearing=Matrix((aim,lateral,aim.cross(lateral))).transposed()@r(x=tilt)
        self.hand=interp(FIST,f)
    def p(self,x,y,d):
        return self.eye+self.rot@V(((x-480.)/F*d,d,(270.-y)/F*d))
    def xy(self,p):
        q=self.rot.transposed()@(V(p)-self.eye)
        return 480.+F*q.x/q.y,270.-F*q.z/q.y,q.y
    def knuckle(self,x=0.,y=0.,d=0.):
        px,py,z,angle,size=self.hand
        a=deg(angle);u=math.cos(a);v=math.sin(a)
        return self.p(px+size*(u*x-v*y),py+size*(u*y+v*x),z+d)
VIEW={f:View(f) for f in T}
def camera(sc):
    g.setup(sc,(3840,2160),16,False,0.,True)
    sc.view_settings.view_transform='Standard';sc.view_settings.look='None'
    sc.render.use_motion_blur=True
    sc.frame_start=T[0];sc.frame_end=T[-1]
    sc.render.filepath='//frames/Strain_'
    bucket=col(sc,'00   /   Camera • recoil and settle')
    cam=g.camera('S56 | Scramble • 49.8 mm',bucket,O,Y,F*36./960.)
    cam.data.sensor_fit='HORIZONTAL';cam.data.display_size=.09;cam.data.clip_start=.018
    data=cam.data.dof;data.use_dof=True;data.aperture_blades=8
    for f in T:
        c=VIEW[f];key(cam,f,c.eye,c.rot@r(x=90.))
        data.focus_distance=c.focus;data.aperture_fstop=c.stop
        data.keyframe_insert(data_path='focus_distance',frame=f);data.keyframe_insert(data_path='aperture_fstop',frame=f)
        sc.render.motion_blur_shutter=c.shutter;sc.render.keyframe_insert(data_path='motion_blur_shutter',frame=f)
    sc.camera=cam;linear(cam);action_name(cam,'Camera | Follow contact')
    for f,label in [(2702,'01 | Contact'),(2706,'02 | Haul'),(2709,'03 | Torsion'),(2712,'04 | Spall'),
        (2716,'05 | Brace'),(2720,'06 | Stall'),(2723,'07 | Corona'),(2726,'08 | Lift'),(2737,'09 | Resolve'),(2746,'10 | Cut to hand')]:
        sc.timeline_markers.new(label,frame=f)
    return cam
