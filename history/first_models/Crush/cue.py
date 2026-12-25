"""Camera, anatomy and actuator cues measured on the user's 960 × 540 guide.
A: close finger tilt. B: the reverse and the electric release. Native camera transforms at both cuts."""
from pathlib import Path
import sys, math, numpy as np
from mathutils import Vector, Matrix, Euler, Quaternion
from math import radians as deg
import bpy
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'Gauntlet'))
V=Vector
O=V((0.,0.,0.));X=V((1.,0.,0.));Y=V((0.,1.,0.));Z=V((0.,0.,1.))
A=range(2747,2779);B=range(2779,2806);ALL=range(2747,2806)
def interp(rows,f):
    if f<=rows[0][0]:return np.array(rows[0][1:],float)
    for a,b in zip(rows,rows[1:]):
        if f<=b[0]:
            t=(f-a[0])/(b[0]-a[0]);return (1-t)*np.array(a[1:],float)+t*np.array(b[1:],float)
    return np.array(rows[-1][1:],float)
def unit(q):return V(q).normalized()
def r(x=0,y=0,z=0):return Euler(tuple(map(deg,(x,y,z))),'XYZ').to_matrix()
def soft(t):return max(0,min(1,t))**2*(3-2*max(0,min(1,t)))
def vunit(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-8)
def col(scene,name):
    c=bpy.data.collections.new(name);scene.collection.children.link(c);return c
def empty(c,n,parent=None,size=.05):
    ob=bpy.data.objects.new(n,None);c.objects.link(ob);ob.parent=parent;ob.empty_display_size=size;return ob
def key(ob,f,pos=None,R=None,scale=None):
    if pos is not None:ob.location=pos;ob.keyframe_insert(data_path='location',frame=f)
    if R is not None:
        q=R.to_quaternion() if isinstance(R,Matrix) else R
        ob.rotation_mode='QUATERNION'
        if ob.rotation_quaternion.dot(q)<0:q.negate()
        ob.rotation_quaternion=q;ob.keyframe_insert(data_path='rotation_quaternion',frame=f)
    if scale is not None:
        if isinstance(scale,(float,int,np.float64)):scale=(scale,)*3
        ob.scale=scale;ob.keyframe_insert(data_path='scale',frame=f)
def hide_outside(ob,first,last):
    for f,b in [(first-1,True),(first,False),(last,False),(last+1,True)]:
        ob.hide_render=b;ob.keyframe_insert(data_path='hide_render',frame=f)
        ob.hide_viewport=b;ob.keyframe_insert(data_path='hide_viewport',frame=f)
def linear(data):
    if not data.animation_data or not data.animation_data.action:return
    for c in data.animation_data.action.fcurves:
        for k in c.keyframe_points:k.interpolation='LINEAR'
def action_name(ob,name):
    if ob.animation_data and ob.animation_data.action:ob.animation_data.action.name=name
def mesh(c,name,vertices,faces,material=None,smooth=True):
    data=bpy.data.meshes.new(name)
    data.from_pydata(np.asarray(vertices).reshape(-1,3).tolist(),[],faces)
    if material:data.materials.append(material)
    data.update(calc_edges=True)
    if smooth:data.polygons.foreach_set('use_smooth',np.ones(len(data.polygons),dtype=bool))
    ob=bpy.data.objects.new(name,data);c.objects.link(ob);return ob
def samples(ob,frames,points):
    # Relative one-hot shapes preserve topology; interpolation is explicitly linear.
    basis=ob.shape_key_add(name='Basis')
    for idx,f in enumerate(frames[1:]):
        k=ob.shape_key_add(name='Pose • '+str(f),from_mix=False)
        k.data.foreach_set('co',np.asarray(points[idx+1],dtype='f').reshape(-1))
        k.value=0.;k.keyframe_insert(data_path='value',frame=frames[idx])
        k.value=1.;k.keyframe_insert(data_path='value',frame=f)
        if idx+2<len(frames):
            k.value=0.;k.keyframe_insert(data_path='value',frame=frames[idx+2])
    data=ob.data.shape_keys
    linear(data);action_name(data,'Motion | '+ob.name)
def rings(rows,cols,caps=True,reverse=False,closed=True):
    fs=[]
    for j in range(rows-1):
        for i in range(cols if closed else cols-1):
            k=cols*j+i;l=cols*j+(i+1)%cols
            fs.append((k,l,l+cols,k+cols))
    if caps:fs+=[tuple(reversed(range(cols))),tuple(range(cols*(rows-1),cols*rows))]
    if reverse:fs=[tuple(reversed(face)) for face in fs]
    return fs
def spline(p,u):
    """Clamped cardinal interpolation of samples along axis zero."""
    p=np.asarray(p,float);u=np.clip(np.atleast_1d(u),0,1)*(len(p)-1)
    i=np.minimum(len(p)-2,np.floor(u).astype(int));t=(u-i).reshape((-1,)+(1,)*(p.ndim-1))
    a,b,c,d=p[np.maximum(i-1,0)],p[i],p[i+1],p[np.minimum(i+2,len(p)-1)]
    return b+.5*t*((c-a)+t*(2*a-5*b+4*c-d+t*(3*(b-c)+d-a)))

# Dolly in millimetres, tilt/yaw/roll degrees, focal length, focal plane in metres, stop.
CAM_A=[
(2747,-6,11,8, 3.4,-1.8,1.2,52.,1.691,11.5),(2751,-1,9,6, 3.1,-1.3,1.6,52.,1.706,11.8),
(2755,2,2,2, 2.35,-.66,.76,52.,1.719,11.8),(2759,3,0,0, 2.2,-.61,.46,52.,1.72,11.8),
(2761,5,-2,-1, 2.,-.37,.14,52.,1.63,11.3),(2764,11,-8,-7, .54,.0,.29,51.4,1.09,10.5),
(2767,18,-19,-12, -1.1,.65,.54,51.,.71,10.4),(2770,34,-32,-26,-3.55,1.32,-.4,50.,.503,11.1),
(2774,39,-41,-34,-4.25,2.01,-1.1,49.2,.46,13.8),(2778,45,-48,-42,-4.63,2.13,-1.15,49.,.457,16.)]
CAM_B=[
(2779,0,0,0,.61,2.4,1.81,33.,1.167,3.4),(2781,7,11,3,1.1,3.1,2.3,33.,1.149,3.4),
(2783,20,19,12,2.8,3.94,2.7,33.,1.13,3.35),(2785,34,13,20,3.,4.2,1.6,33.,1.122,3.42),
(2787,25,9,13,2.33,2.2,1.74,33.,1.07,3.3),(2789,-20,-12,6,.07,-1.7,.56,33.,1.02,3.2),
(2791,-43,-28,2,.1,-2.71,.18,33.,1.01,3.2),(2794,-42,-32,2,.04,-2.44,.15,33.,1.01,3.16),
(2796,-43,-34,3,.1,-2.51,.1,33.,1.02,3.24),(2798,-58,-49,12,1.44,-3.65,2.47,33.,1.036,3.6),
(2800,-87,-109,41,4.,-1.73,-2.51,32.,1.096,3.21),(2802,-108,-164,24,2.62,-3.85,-1.7,31.8,1.13,3.88),
(2805,-126,-201,11,1.78,-4.51,-.86,31.5,1.19,4.13)]
HEAD_A=[
(2747,558,181,1.694,6.9,2.1,7.6),(2751,559,180,1.696,6.6,2.5,7.1),
(2755,571,177,1.695,7.3,4.3,6.6),(2759,584,178,1.691,9.1,5.5,4.5),
(2762,594,171,1.682,9.67,6.2,3.4),(2765,612,151,1.677,10.2,7.1,2.6),
(2768,643,111,1.688,10.7,7.7,1.8),(2771,663,86,1.714,11.3,8.4,-.3),
(2775,678,69,1.741,11.5,9.1,-1.02),(2778,688,64,1.749,11.4,9.3,-1.78)]
HEAD_B=[
(2779,385,159,2.263,9.,5.,2.),(2781,378,151,2.214,9.,4.,2.),(2783,365,144,2.135,8.,4.,4.),
(2784,395,156,2.061,9.,6.,5.),(2785,427,177,2.042,11.,10.,1.),(2787,483,172,2.088,12.,14.,-1.),
(2789,499,174,2.117,11.,14.,-3.),(2791,503,168,2.132,9.,12.,-2.),(2794,495,163,2.157,8.,12.,-1.),
(2796,492,162,2.159,8.,12.,0.),(2798,493,157,2.133,7.,9.,-3.),(2800,489,125,2.204,-5.,4.,-7.),
(2802,479,129,2.275,-3.,6.,-8.),(2805,479,136,2.327,2.,8.,-4.)]
# Camera-relative placement of the contact arm at the rear opening, deployed crown and dorsal roll.
GX_B=[
(2779,594,334,1.146,390,269,1.262,-8.),(2780,594,326,1.137,390,265,1.261,-8.),
(2781,593,316,1.123,381,251,1.252,-7.),(2782,558,304,1.117,349,241,1.237,-5.),
(2783,521,286,1.095,305,216,1.223,-5.),(2784,474,267,1.083,267,198,1.214,-2.),
(2785,454,267,1.071,238,194,1.182,-.5),(2786,433,271,1.063,220,195,1.152,2.),
(2787,411,277,1.049,217,211,1.143,3.),(2788,396,298,1.03,222,223,1.126,4.),
(2789,415,323,1.031,270,239,1.159,7.),(2790,442,344,1.037,328,248,1.154,9.),
(2791,452,370,1.067,370,242,1.152,11.),(2792,454,376,1.078,371,238,1.151,11.),
(2793,453,371,1.078,363,239,1.145,12.),(2794,451,371,1.079,358,242,1.142,12.),
(2795,448,370,1.078,350,241,1.136,12.),(2796,445,367,1.075,343,237,1.136,13.),
(2797,446,365,1.081,344,233,1.143,15.),(2798,447,360,1.092,358,235,1.152,18.),
(2800,435,346,1.109,370,260,1.154,26.),(2802,429,337,1.144,382,261,1.19,42.),
(2805,422,352,1.199,393,290,1.241,54.)]
# A: monitor point in the monitor, apparent size, screen roll, elevation change.
HAND_A=[
(2747,358,591,1.248,-5.5,-.044),(2750,356,572,1.237,-4.5,-.043),
(2753,350,535,1.21,-3.6,-.041),(2756,336,511,1.208,-2.1,-.04),
(2759,320,496,1.201,-1.6,-.035),(2761,311,476,1.195,-3.,-.034),
(2763,307,466,1.188,-2.,-.03),(2765,316,431,1.177,-1.2,-.026),
(2767,308,376,1.169,1.,-.018),(2768,302,338,1.154,1.,-.013),
(2770,301,275,1.131,.6,-.011),(2772,304,225,1.091,.4,-.008),
(2774,324,187,1.039,.4,-.005),(2776,342,169,1.014,.1,-.002),
(2778,347,155,1.,0.,0.)]
# B: hand centre, depth, size multiplier, in-plane roll, opening weight, fist weight.
HAND_B=[
(2779,372,275,1.208,1.,1.,0.,0.),(2781,366,260,1.191,1.01,1.,.03,0.),
(2783,290,205,1.153,1.041,-6.,.111,0.),(2785,228,181,1.116,1.064,-7.,.276,0.),
(2786,182,185,1.087,1.087,-5.,.68,.0),(2787,137,222,1.057,1.118,1.,1.,0.),
(2788,149,263,1.014,1.148,4.,.79,.19),(2789,237,297,1.005,1.135,8.,.48,.52),
(2790,320,310,1.01,1.057,7.,.174,.817),(2791,367,310,1.019,1.024,3.,.055,.957),
(2792,371,308,1.015,1.014,1.,.036,.979),(2794,362,312,1.008,1.,0.,0.,1.),
(2796,351,311,1.012,1.057,-2.,0.,1.),(2798,360,305,1.038,1.12,0.,0.,1.),
(2800,388,291,1.046,1.13,3.,0.,1.),(2802,407,297,1.082,1.106,4.,0.,1.),
(2805,416,314,1.124,1.118,1.,0.,1.)]
SPIDER=[
(2779,898,187,.678,4.,9.,-74.),(2781,895,177,.672,2.,8.,-74.),
(2783,899,178,.67,-4.,10.,-72.),(2785,889,192,.67,-5.,8.,-65.),
(2786,877,208,.691,-3.,8.,-57.),(2787,815,228,.726,-1.,9.,-48.),
(2788,757,261,.763,3.,10.,-49.),(2789,692,286,.824,6.,8.,-51.),
(2790,657,300,.885,5.,6.,-59.),(2791,646,294,.947,4.,5.,-68.),
(2792,648,294,.975,4.,5.,-69.),(2794,666,298,.953,3.,7.,-68.),
(2796,690,290,.915,1.,8.,-61.),(2797,693,286,.887,-1.,11.,-59.),
(2798,707,277,.852,-2.,13.,-52.),(2799,737,278,.81,-9.,19.,-42.),
(2800,817,301,.72,-12.,25.,-38.),(2801,948,359,.647,-21.,33.,-48.),
(2802,1259,587,.57,-33.,41.,-63.),(2804,1717,743,.491,-48.,55.,-77.),
(2805,1613,718,.409,-57.,77.,-99.)]

class Chart:
    def __init__(self,f):
        self.f=f;self.A=f<2779
        cue=interp(CAM_A if self.A else CAM_B,f)
        self.eye=V(cue[:3])*.001
        self.rot=r(x=cue[3],z=cue[4])@r(y=cue[5])
        self.lens=cue[6];self.fx=self.lens*960/36
        self.focus=cue[7];self.stop=cue[8]
        self.head=interp(HEAD_A if self.A else HEAD_B,f)
        self.hand=interp(HAND_A if self.A else HAND_B,f)
        self.spider=interp(SPIDER,f)
    def p(self,x,y,d):
        return self.eye+self.rot@V(((x-480.)/self.fx*d,d,(270.-y)/self.fx*d))
    def xy(self,p):
        v=self.rot.transposed()@(V(p)-self.eye)
        return 480.+self.fx*v.x/v.y,270.-self.fx*v.z/v.y,v.y
    def close(self,x,y,d):
        tx,ty,s,roll,offset=self.hand
        dx=(x-347)*s;dy=(y-155)*s
        a=deg(roll);u=math.cos(a);v=math.sin(a)
        return self.p(tx+u*dx-v*dy,ty+u*dy+v*dx,d+offset)
    def wide(self,x,y,depth=0):
        tx,ty,d,s,roll,opening,fist=self.hand
        a=deg(roll);u=math.cos(a);v=math.sin(a)
        return self.p(tx+s*(u*x-v*y),ty+s*(u*y+v*x),d+depth)
    def weapon(self):
        if self.A:
            wrist=self.close(667,523,.452)
            head=self.close(223,141,.62)
            roll=-20.
        else:
            x,y,d,h,k,p,roll=interp(GX_B,self.f)
            wrist=self.p(x,y,d);head=self.p(h,k,p)
        a=unit(head-wrist)
        b=unit((self.rot@Z).cross(a))
        m=Matrix((a,b,a.cross(b))).transposed()@r(x=roll)
        return wrist,m
    def hulk(self):
        x,y,d,a,b,c=self.head
        return self.p(x,y,d),self.rot@r(a,b,c)
C={f:Chart(f) for f in ALL}
def cameras(sc):
    c=col(sc,'00   /   Cameras   •   focus pull and discharge')
    for frames,n in [(A,'57   |   Pressure • 52 mm'),(B,'58   |   Reversal • 33 mm')]:
        data=bpy.data.cameras.new(n);o=bpy.data.objects.new(n,data);c.objects.link(o)
        data.clip_start=.019;data.clip_end=62.;data.sensor_width=36.;data.sensor_fit='HORIZONTAL'
        data.dof.use_dof=True;data.dof.aperture_blades=7;data.display_size=.071
        data.passepartout_alpha=1.
        for f in frames:
            q=C[f]
            key(o,f,q.eye,q.rot@r(x=90.))
            data.lens=q.lens;data.keyframe_insert(data_path='lens',frame=f)
            data.dof.focus_distance=q.focus;data.dof.aperture_fstop=q.stop
            for field in ['focus_distance','aperture_fstop']:data.dof.keyframe_insert(data_path=field,frame=f)
        action_name(o,'Camera | '+n)
        m=sc.timeline_markers.new(n,frame=frames[0]);m.camera=o
        if frames==A:sc.camera=o
    for f,n in [(2750,'01 | Glower'),(2759,'02 | Induction'),(2763,'03 | Spark'),
        (2770,'04 | Rack'),(2778,'05 | Nails'),(2785,'06 | Lever'),(2787,'07 | Open'),
        (2794,'08 | Regrip'),(2797,'09 | Breakdown'),(2799,'10 | White'),(2803,'11 | Wake')]:
        sc.timeline_markers.new(n,frame=f)

