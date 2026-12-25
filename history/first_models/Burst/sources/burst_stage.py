"""Physical dolly paths for S10 and S11. Units metres; Z up; breach at Y=0."""
from pathlib import Path
import json,sys,math
HOME=Path(__file__).resolve().parents[1];ART=HOME/'sources';SCR=HOME/'scratch';PRJ=HOME.parents[1]
sys.path.insert(0,str(HOME.parent/'Standoff/sources'))
from rig_spec import *
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation
from scipy.optimize import least_squares
F0=520;F1=622;STAGES=[(10,520,570,561),(11,571,622,589)]
H=Skeleton('Hulk');S=Skeleton('Spider-Man');HS=1.135;SS=1.075
def series(rows):
    a=np.array(rows,float)
    return PchipInterpolator(a[:,0],a[:,1:],axis=0)(np.clip(np.arange(F0,F1+1),a[0,0],a[-1,0]))
def ramp(t,a,b):
    r=np.clip((t-a)/(b-a),0.,1.);return r*r*(3.-2.*r)
def camera_dir(eye,forward,pitch,roll):
    # Forward is horizontal. Positive pitch looks upward, positive roll turns
    # the projected frame clockwise in image coordinates.
    h=norm(forward);x=norm(np.cross(h,Z));c=np.cos(pitch);s=np.sin(pitch)
    M=mat3(x,Z*c-h*s,-h*c-Z*s)
    return M@R(math.degrees(roll))
def cameras():
    data=json.loads((PRJ/'analysis/camera.json').read_text())[F0-1:F1]
    # two amber practicals measure 321 px separation (2.153 m centre spacing)
    # at optical depth 6.25 m. Translation is fitted to that wall first, then
    # adjusted through the glass, where the long optical-flow tracks terminate.
    w=series([
        (520,3.10,11.914,2.308,.064,.014,35.0),
        (523,3.10,11.907,2.300,.062,.012,35.0),
        (526,3.096,11.864,2.294,.061,.011,35.0),
        (528,3.091,11.687,2.292,.060,.010,35.0),
        (530,3.079,11.511,2.294,.056,.009,35.0),
        (532,3.076,11.061,2.288,.047,.004,35.0),
        (534,3.082,10.596,2.283,.043,-.003,35.0),
        (536,3.095,10.027,2.275,.040,-.005,35.0),
        (541,3.089,8.706,2.260,.038,-.004,35.0),
        (546,3.07,7.218,2.181,.029,.012,35.0),
        (548,3.067,6.716,2.168,.026,.006,35.0),
        (551,3.088,5.924,2.180,.027,-.031,35.0),
        (553,3.109,5.229,2.189,.032,-.033,35.0),
        (556,3.091,4.219,2.199,.039,-.009,35.0),
        (559,3.072,3.274,2.216,.052,-.005,35.0),
        (561,3.071,2.676,2.212,.051,-.007,35.0),
        (563,3.067,2.101,2.190,.050,-.005,35.0),
        (566,3.061,1.311,2.193,.048,.001,35.0),
        (568,3.057,.799,2.205,.042,.002,35.0),
        (570,3.058,.268,2.215,.038,.004,35.0)])
    corridor=series([
        (571,.08,-3.395,1.38,.018,.06,-.035,26.),
        (574,.086,-3.515,1.411,.014,.044,-.021,26.),
        (578,.096,-3.75,1.436,.023,.069,-.039,26.),
        (582,.089,-4.033,1.449,.035,.089,.011,26.),
        (586,.054,-4.406,1.451,.032,.086,.031,26.),
        (589,.063,-4.870,1.437,.031,.073,.009,26.),
        (592,.123,-5.502,1.417,.041,.029,.004,26.),
        (595,.167,-6.170,1.395,.053,-.002,.007,26.),
        (598,.154,-6.906,1.355,.056,-.024,-.001,26.),
        (601,.169,-7.577,1.343,.055,-.043,-.003,26.),
        (605,.232,-8.780,1.337,.062,-.042,-.006,26.),
        (608,.327,-9.513,1.346,.074,-.041,-.012,26.),
        (611,.375,-10.146,1.357,.083,-.041,-.013,26.),
        (614,.398,-10.617,1.358,.092,-.046,-.006,26.),
        (616,.381,-10.822,1.376,.091,-.029,.015,26.),
        (619,.326,-11.171,1.393,.063,.011,.071,26.),
        (622,.258,-11.395,1.453,.007,.084,.122,26.)])
    result={}
    for f in range(F0,F1+1):
        i=f-F0
        if f<=570:
            x,y,z,pitch,roll,lens=w[i];eye=V(x,y,z);M=camera_dir(eye,-X,pitch,roll)
        else:
            x,y,z,yaw,pitch,roll,lens=corridor[i];eye=V(x,y,z)
            M=camera_dir(eye,V(math.sin(yaw),math.cos(yaw),0),pitch,roll)
        result[f]=eye,M,lens
    return result
CAM=cameras()
def uv(f,p):
    eye,M,L=CAM[f];d=(np.asarray(p)-eye)@M
    return V(480,201)+d[...,:2]*V(1,-1)*L*(960./36.)/(-d[...,2:])
def unproject(f,u,v,depth):
    eye,M,L=CAM[f];return eye+M@V((u-480)*depth/(L*960/36.),(201-v)*depth/(L*960/36.),-depth)
def stage():
    tracks=[]
    for sid,a,b,hero in STAGES:
        frames=[]
        for f in range(a,b+1):
            eye,M,l=CAM[f]
            frames.append(dict(shot=sid,frame=f,eye=eye.tolist(),matrix=M.tolist(),lens=l,
                            scale=1.,x=0.,y=0.,angle=0.,shift_x=0.,shift_y=0.))
        tracks.append(dict(shot=sid,start=a,end=b,hero=hero,track=frames))
    return dict(note='Per-frame eye, matrix (camera local to world, row major), lens. Apply directly. No extra yaw, roll or shift.',
                sensor_width=36,dimensions=[3840,1608],floor=0.,breach=dict(y=0.,xmin=-1.54,xmax=1.54,roof=3.15),
                light_marks=[[-3.15,11.372,2.57],[-3.15,13.525,2.57]],cameras=tracks)
if __name__=='__main__':
    (ART/'stage.json').write_text(json.dumps(stage(),indent=1))
    for f in (520,528,532,536):
        print(f,'sconce pixels',uv(f,stage()['light_marks']).round(1).tolist())
    for f in (571,589,595,601,608,614,622):
        print(f,'lintel, extinguisher',uv(f,[[1.54,0.,3.12],[-1.405,-1.81,.675]]).round(1).tolist())
