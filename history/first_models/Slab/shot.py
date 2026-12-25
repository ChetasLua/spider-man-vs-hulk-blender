"""S60 low-angle reverse. The world axes agree with Cornered / Pin: city -X, height +Z."""
from pathlib import Path
import sys
HOME=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(HOME),str(HOME.parent/'Crush'),str(HOME.parent/'Strain'),str(HOME.parent/'Gauntlet')]
from cue import *
import forge as g
import finish
SRC=HOME/'reference'
S=range(2829,2849)
# Lens swing, camera shake and shutter. Positions are in metres.
CAM=[
(2829,1.878,-1.247,.277,21.13,20.61,3.85,26.46,.489),
(2830,1.873,-1.229,.279,21.21,20.28,3.96,26.49,.56),
(2831,1.858,-1.216,.276,21.41,20.57,4.13,26.52,.701),
(2832,1.857,-1.218,.281,21.54,21.69,3.73,26.6,.573),
(2833,1.862,-1.222,.279,21.66,22.72,3.49,26.63,.559),
(2834,1.86,-1.221,.278,21.93,24.15,3.42,26.7,.548),
(2836,1.853,-1.212,.273,22.01,27.96,3.27,26.94,.467),
(2838,1.85,-1.21,.269,21.88,31.73,3.69,26.97,.391),
(2840,1.853,-1.208,.273,21.56,35.13,3.8,26.84,.398),
(2841,1.856,-1.221,.279,21.33,36.48,3.91,26.76,.352),
(2842,1.856,-1.218,.284,21.53,37.26,3.95,26.78,.387),
(2843,1.855,-1.23,.289,21.64,37.49,3.62,26.81,.546),
(2844,1.861,-1.226,.294,21.47,37.09,3.84,26.76,.581),
(2845,1.883,-1.239,.282,20.98,36.43,4.16,26.61,.594),
(2846,1.884,-1.24,.277,20.88,34.27,4.19,26.58,.714),
(2847,1.861,-1.229,.296,20.82,31.63,4.17,26.53,.742),
(2848,1.883,-1.251,.319,21.17,30.29,2.54,26.25,.771)]
# The local origin is the centre of the release face, with its normal upward in rest.
ROCK=[
(2829,-1.051,-.298,3.367,-.9,1.6,1.9),(2834,-1.051,-.298,3.367,-.9,1.6,1.9),
(2837,-1.048,-.295,3.354,-1.1,1.81,1.91),(2839,-1.029,-.294,3.341,-1.92,2.62,1.94),
(2841,-1.01,-.285,3.292,-2.21,3.9,2.31),(2842,-.984,-.274,3.225,-2.91,5.6,2.69),
(2843,-.918,-.277,3.113,-3.93,7.88,2.83),(2844,-.863,-.309,2.978,-5.84,9.47,2.19),
(2845,-.758,-.301,2.711,-7.41,12.66,.391),(2846,-.541,-.284,2.296,-9.61,17.03,-2.416),
(2847,-.366,-.241,1.735,-11.84,21.14,-6.91),(2848,-.081,-.326,1.053,-12.3,27.13,-12.39)]
class Shot:
    def __init__(self,f):
        self.f=f
        x,y,z,yaw,pitch,roll,lens,sh=interp(CAM,f)
        self.eye=V((x,y,z));self.lens=lens;self.shutter=sh;self.fx=lens*960./36.
        a,b,t=map(deg,(yaw,pitch,roll))
        right=V((math.sin(a),math.cos(a),0.))
        fwd=V((-math.cos(a)*math.cos(b),math.sin(a)*math.cos(b),math.sin(b)))
        up=right.cross(fwd)
        self.rot=Matrix((math.cos(t)*right+math.sin(t)*up,fwd,math.cos(t)*up-math.sin(t)*right)).transposed()
        x,y,z,a,b,c=interp(ROCK,f)
        self.origin=V((x,y,z));self.tilt=r(a,b,c)
    def p(self,x,y,depth):return self.eye+self.rot@V(((x-480.)/self.fx*depth,depth,(270.-y)/self.fx*depth))
    def height(self,x,y,z):
        ray=self.p(x,y,1.)-self.eye
        return self.eye+ray*((z-self.eye.z)/ray.z)
    def xy(self,p):
        v=self.rot.transposed()@(V(p)-self.eye)
        return 480.+self.fx*v.x/v.y,270.-self.fx*v.z/v.y,v.y
    def slab(self,pos):return self.origin+self.tilt@V(pos)
    def socket(self,side):
        # Both fingers hook the torn lip just behind the near edge.
        local=V((-.318,-.593 if side<0 else .637,-.131))
        return self.slab(local)
CUE={f:Shot(f) for f in S}
def configure(sc):
    g.setup(sc,(3840,2160),15,False,0.,True)
    sc.view_settings.view_transform='Standard';sc.view_settings.look='None'
    sc.frame_start=S[0];sc.frame_end=S[-1]
    sc.render.filepath='//frames/Slab_'
    sc.render.use_motion_blur=True
    c=col(sc,'00   /   Ground aperture')
    cam=g.camera('S60 | Lift • 26.5 mm',c,(1.7,-1.,.21),(0.,0.,1.5))
    cam.data.sensor_fit='HORIZONTAL';cam.data.clip_start=.049;cam.data.display_size=.19
    dof=cam.data.dof;dof.use_dof=True;dof.aperture_blades=7
    for f in S:
        q=CUE[f];key(cam,f,q.eye,q.rot@r(x=90.))
        cam.data.lens=q.lens;cam.data.keyframe_insert(data_path='lens',frame=f)
        dof.focus_distance=interp([(2829,3.84),(2836,4.42),(2841,4.31),(2845,3.89),(2848,2.64)],f)[0]
        dof.aperture_fstop=5.36;dof.keyframe_insert(data_path='focus_distance',frame=f)
        sc.render.motion_blur_shutter=q.shutter;sc.render.keyframe_insert(data_path='motion_blur_shutter',frame=f)
    sc.camera=cam;linear(cam);action_name(cam,'Camera | shoulder to aperture')
    for f,n in [(2829,'01 | Threat'),(2831,'02 | First hand'),(2835,'03 | Second hand'),(2838,'04 | Load'),
         (2841,'05 | Fracture'),(2843,'06 | Free'),(2846,'07 | Pull'),(2848,'08 | Occlusion')]:
        sc.timeline_markers.new(n,frame=f)
    return cam
