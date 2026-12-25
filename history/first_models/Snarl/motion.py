"""Camera, expression timing and rig adaptation for the native S66 performance."""
from pathlib import Path
import sys
H=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(H),str(H.parent/'Crush'),str(H.parent/'Strain'),str(H.parent/'Gauntlet')]
from cue import *
import forge as g
import finish
T=range(3132,3188);SRC=H/'reference'
# A compressed close lens preserves the forehead and shoulder separation from the tracked plate.
UNIT=.177;F=4693.333333333;B=F/250.*UNIT
Q=np.loadtxt(SRC/'trajectory.csv',skiprows=1,delimiter=',')
# Independent of the optical transfer: pitch, yaw, eye squeeze R/L, lip gap closure, chin lead, brow knit,
# upper row tip delta and lower row tip delta in 3295 construction units, upper-lip raise and eye drift x/z.
POSE=[
(3132,-3.6,-2.1,.341,.259,.044,.171,.798,4.,-3.2,.857,1.51,.7),
(3134,-3.8,-1.8,.291,.162,.013,.139,.841,5.,-2.7,.923,1.42,.8),
(3136,-3.4,-1.1,.148,.079,.0,.098,.923,5.4,-2.91,.993,1.51,1.),
(3138,-2.7,-1.2,.136,.047,.092,.173,.811,5.5,-2.1,.977,1.34,1.1),
(3140,-1.7,-1.1,.117,.017,.214,.261,.684,5.6,-1.46,.818,1.07,1.7),
(3143,1.3,-1.2,.084,.091,.337,.366,.589,5.53,-.93,.672,1.91,2.1),
(3146,3.1,-.8,.143,.169,.413,.337,.639,6.2,-.33,.597,2.8,2.19),
(3149,3.7,.1,.177,.143,.457,.329,.641,6.4,-.3,.629,2.97,2.3),
(3152,1.16,.44,.206,.187,.393,.349,.578,5.2,-.6,.621,1.61,1.79),
(3155,-3.2,-.33,.177,.093,.431,.414,.503,4.2,-1.79,.697,.72,1.5),
(3158,-4.4,-.64,.208,.092,.492,.465,.439,3.94,-2.3,.664,.69,1.93),
(3161,-2.6,-.4,.144,.143,.502,.489,.437,4.2,-2.09,.583,.87,2.66),
(3164,1.9,.73,.348,.281,.431,.381,.57,4.6,-.73,.367,2.71,3.91),
(3166,4.3,1.26,.627,.542,.367,.347,.743,5.6,-.32,.213,3.3,4.51),
(3169,5.7,1.69,.781,.692,.241,.421,.814,6.5,-.07,.126,3.7,4.99),
(3171,5.17,1.47,.742,.578,.159,.367,.803,6.9,.33,.083,3.8,4.79),
(3173,4.16,.88,.598,.551,.116,.35,.729,7.4,.73,.041,2.73,4.1),
(3175,2.37,.26,.438,.393,.223,.427,.68,6.9,.571,.049,1.99,2.29),
(3177,.44,.12,.332,.269,.641,.662,.63,4.4,.64,.112,1.38,1.79),
(3178,-.68,.37,.294,.293,.858,.763,.687,2.6,.04,.042,1.18,1.48),
(3179,-1.38,.72,.326,.278,1.,.842,.704,-1.,-.33,.0,.87,1.26),
(3181,-3.7,1.7,.367,.262,1.,.864,.777,-2.5,-.871,.0,.39,1.18),
(3183,-4.8,1.97,.392,.277,1.,.894,.743,-3.,-1.7,.0,.18,1.26),
(3186,-2.93,2.83,.447,.286,1.,.883,.725,-2.1,-2.4,.0,.31,1.27),
(3187,-2.3,3.11,.452,.306,1.,.879,.691,-2.,-2.61,.0,.43,1.28)]
class Field:
    def __init__(self,f):
        self.f=f
        _,x,y,zoom,roll,sx,sy,dx,dy=Q[f-T[0]]
        ax,az=interp(POSE,f)[:2]
        self.eye=V((-dx*.00073,.0047*math.sin(f*.114),dy*.00073))
        self.rot=r(x=-dy*.0046,z=dx*.0046)
        self.lens=F*36./960.
        self.fx=F
        mag=.986+.643*(zoom-.966)
        self.d=B/mag
        self.root=self.p(x,y,self.d)
        self.head=self.rot@r(y=roll*.743)@r(x=ax,z=az)
        self.tilt=self.rot@r(x=ax*.153,y=.542+roll*.187,z=az*.167)
        self.straps=self.p(466+sx*.791,162+sy*.928,self.d+.044)
        self.shutter=interp([(3132,.369),(3143,.331),(3151,.412),(3156,.263),(3164,.47),
            (3169,.272),(3174,.497),(3178,.417),(3182,.277),(3187,.291)],f)[0]
    def p(self,x,y,d):
        return self.eye+self.rot@V(((x-480.)/F*d,d,(270.-y)/F*d))
    def xy(self,p):
        q=self.rot.transposed()@(V(p)-self.eye)
        return 480.+F*q.x/q.y,270.-F*q.z/q.y,q.y
VIEWS={f:Field(f) for f in T}
def camera(sc):
    g.setup(sc,(3840,2160),17,False,0.,True)
    sc.view_settings.view_transform='Standard';sc.view_settings.look='None'
    sc.render.use_motion_blur=True
    sc.render.filepath='//frames/Snarl_'
    sc.frame_start=T[0];sc.frame_end=T[-1]
    c=col(sc,'00   /   Focus • frame tracking')
    cam=g.camera('S66 | Breath • 176 mm',c,O,Y,176.)
    cam.data.sensor_fit='HORIZONTAL';cam.data.display_size=.17;cam.data.clip_start=.041
    dof=cam.data.dof;dof.use_dof=True;dof.aperture_blades=9
    for f in T:
        v=VIEWS[f];key(cam,f,v.eye,v.rot@r(x=90.))
        dof.focus_distance=v.d-.022
        dof.aperture_fstop=interp([(3132,11.8),(3143,12.7),(3157,13.1),(3169,12.8),(3187,13.4)],f)[0]
        dof.keyframe_insert(data_path='focus_distance',frame=f);dof.keyframe_insert(data_path='aperture_fstop',frame=f)
        sc.render.motion_blur_shutter=v.shutter;sc.render.keyframe_insert(data_path='motion_blur_shutter',frame=f)
    sc.camera=cam;linear(cam);action_name(cam,'Camera | S66 • handheld')
    for f,k in [(3132,'01 | In'),(3134,'02 | Incisors'),(3143,'03 | Glare'),(3147,'04 | Dip'),
       (3158,'05 | Inhale'),(3169,'06 | Pinch'),(3175,'07 | Release'),(3179,'08 | Closed'),
       (3183,'09 | Lift'),(3187,'10 | Cut')]:
        sc.timeline_markers.new(k,frame=f)
    return cam
def deformation(o):
    if not o.data.shape_keys:return
    keys=o.data.shape_keys.key_blocks
    # Retain all five original facial channels. Add two volumetric controls on the face and beard.
    if not any(t in o.name for t in ('Face   ','Shadow   ')):return
    base=np.empty(3*len(o.data.vertices),dtype='f')
    keys[0].data.foreach_get('co',base)
    v=base.reshape(-1,3).copy()
    x,y,z=466+250*v[:,0],155-250*v[:,2],195-250*v[:,1]
    frontal=np.clip((z-54.)/84.,0.,1.)
    def fall(t):return np.exp(-np.minimum(t*t,39.))
    upper=frontal*fall((x-472.)/141.)*fall((y-350.)/57.)
    upper*=np.clip((400-y)/52.,.0,1.)
    delta=np.zeros_like(v)
    delta[:,2]=14.8*upper/250.
    delta[:,1]=-(4.1*upper+1.8*fall((x-528.)/14.)*upper)/250.
    delta[:,0]=(2.2*upper-1.6*fall((x-448)/16.)*upper)/250.
    k=o.shape_key_add(name='Snarl | expose upper crowns',from_mix=False)
    k.data.foreach_set('co',(v+delta).ravel())
    tension=frontal*fall((x-563)/49.)*fall((y-342.)/69.)
    delta[:,0]=4.6*tension/250.
    delta[:,1]=-2.7*tension/250.
    delta[:,2]=6.3*tension/250.
    k=o.shape_key_add(name='Snarl | cheek pull',from_mix=False)
    k.data.foreach_set('co',(v+delta).ravel())
def giant(sc):
    dest=col(sc,'01   /   Hulk • live performance')
    with bpy.data.libraries.load(str(H.parent/'Giant'/'Giant.blend'),link=False) as (a,b):
        b.collections=[next(n for n in a.collections if phrase in n) for phrase in ['RIG','Relightable mesh instances']]
    rig,parts=b.collections;dest.children.link(rig);dest.children.link(parts)
    objects=list(parts.all_objects)
    def handle(prefix):return next(o for o in rig.all_objects if o.name.startswith(prefix))
    base=handle('00 | Base');face=handle('01 | Performance');shoulder=handle('02 | Posture')
    jaw=handle('03 | Mandible');upper=handle('04 | Maxilla')
    gaze=[handle('Gaze | R'),handle('Gaze | L')]
    for o in rig.all_objects:o.animation_data_clear()
    for h in [base,face,jaw,upper,shoulder]:
        h.location=O;h.rotation_euler=(0.,0.,0.);h.scale=(1.,)*3
    offset=empty(dest,'CTRL | S66 placement',None,.289)
    base.parent=offset;shoulder.parent=offset
    # The S66 view is closer to head-on: keep the far pinna inside the temporal silhouette.
    for o in objects:
        if 'Pinna' in o.name and o.name.endswith('L'):o.location+=V((-.136,.043,.021))
    key_names=['Lids | screen left','Lids | screen right','Lips | seal','Chin | lead','Brow | glabella','Snarl | expose upper crowns','Snarl | cheek pull']
    for o in objects:
        if not o.data.shape_keys:continue
        deform=o.data.shape_keys;deform.animation_data_clear()
        deformation(o)
        for k in list(deform.key_blocks)[1:]:
            if k.name not in key_names:continue
            i=key_names.index(k.name)
            for f,ax,az,le,ri,lip,chin,brow,up,bot,lift,v,h in POSE:
                k.value=(le,ri,lip,chin,brow,lift,.28*lift+.54*brow)[i]
                k.keyframe_insert(data_path='value',frame=f)
        action_name(deform,'Performance | '+o.name)
    for f in T:
        q=VIEWS[f];key(base,f,q.root,q.rot,UNIT)
        key(face,f,O,q.rot.transposed()@q.head)
        key(shoulder,f,q.straps,q.tilt,(UNIT*.978,UNIT,UNIT*.984))
    for f,ax,az,le,ri,lip,chin,brow,up,bot,lift,v,h in POSE:
        key(jaw,f,(.0,(.049+.66*bot)/250.,-bot/250.),r(x=.067*bot))
        key(upper,f,(.0,(-2.3-4.*lift)/250.,-up/250.))
        for j,latch in enumerate(gaze):key(latch,f,None,r(x=v,z=h+(1.42 if j else -1.42)))
    for o,name in [(base,'Dolly'),(face,'Pitch'),(shoulder,'Harness'),(jaw,'Lower jaw'),(upper,'Upper teeth')]:
        action_name(o,'Hulk | '+name)
    for o in [base,face,shoulder]:linear(o)
    print('HULK',len(objects),'parts',len(key_names),'facial controls',flush=True)
    return objects,base

