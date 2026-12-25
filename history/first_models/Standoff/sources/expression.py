"""Native object-local facial blend shapes, evaluated before the armature."""
import numpy as np

def ramp(t,lo,hi):
    a=np.clip((t-lo)/(hi-lo),0,1)
    return a*a*(3-2*a)

def shape(obj,name,points,keys):
    if obj.data.shape_keys is None:obj.shape_key_add(name='Basis',from_mix=False)
    sk=obj.shape_key_add(name=name,from_mix=False)
    sk.data.foreach_set('co',np.asarray(points,'f').ravel())
    sk.slider_min=min(0.,float(min(t[1] for t in keys)))
    for f,t in keys:
        sk.value=t;sk.keyframe_insert('value',frame=f,group='Performance')
    obj.data.shape_keys.animation_data.action.name='Face   /   '+obj.name[5:]

def setup(obj,name,points):
    x,y,z=points.T;ax=abs(x)
    features=name.startswith
    region=features(('Mouth','Face','Stubble'))
    if not region and not features(('Brow','Eyes')):return
    if region:
        h=2.459-.0125*(x/.081)**2+.001*np.sin(x*95)
        move=ramp(z-h,.005,-.010)
        influence=ramp(ax,.154,.074)*ramp(y,-.123,-.214)
        if features('Mouth • individual teeth'):
            move=np.repeat((move.reshape(-1,200).mean(axis=1)>.5).astype('f'),200)
        if features('Mouth • sculpted lips'):
            move=np.repeat((move.reshape(-1,1010).mean(axis=1)>.5).astype('f'),1010)
        if features('Mouth • recessed'):
            move=ramp(z-h,.011,-.011)
        if features('Face • recess'):move*=ramp(z,2.505,2.463)
        q=points.copy();amount=move*influence
        q[:,2]-=.022*amount;q[:,1]+=.002*amount
        if np.max(amount)>.005:
            shape(obj,'Jaw  /  part',q,[(1,.47),(8,.14),(17,.07),(24,.31),(34,.56),(43,.06),(51,.18),(62,.50),(71,.23),
                  (79,.28),(85,.41),(91,.09),(99,.0),(108,.14),(119,.13),(127,.62),(131,.57)])
    if features(('Brow','Face • knitted')):
        q=points.copy()
        w=(np.exp(-((z-2.646)/.042)**2)*ramp(ax,.165,.084)*ramp(y,-.155,-.201))
        q[:,2]-=.0076*w*(1.-.78*ramp(ax,.026,.104));q[:,1]-=.004*w
        q[:,0]-=.0022*np.sign(x)*w
        shape(obj,'Brow  /  tension',q,[(1,.06),(10,.24),(20,.26),(34,.04),(43,.44),(51,.63),(68,.95),
                (75,.89),(85,.74),(91,.95),(99,.84),(110,.65),(120,.82),(131,.51)])
    if features('Eyes'):
        q=points.copy()
        center=2.592+(ax-.068)*.151
        move=np.ones(len(x))
        if features('Eyes • lower lid'):
            move=np.tile(np.repeat([1.,.9,.72,.49,.25,.1,.015,0],72),2)
        q[:,2]+=(center-z)*move*.968
        q[:,1]+=move*.0022
        shape(obj,'Lids  /  blink',q,[(1,.05),(29,.04),(36,.11),(49,.12),(52,.31),(54,.985),(55,.96),(58,.035),
                                       (66,.0),(83,.12),(91,.16),(104,.10),(112,.14),(127,.04),(131,.06)])
        if features(('Eyes • limbal','Eyes • irises','Eyes • pupils')):
            q=points.copy();q[:,0]-=.00425;q[:,2]+=.00025
            q[:,1]-=.00425*np.sign(x)*(.33+2*.009*(ax-.067)/(.036**2))
            shape(obj,'Gaze  /  acquire',q,[(1,-.60),(14,-.45),(31,-.37),(40,-.96),(49,-.29),(55,.47),(65,.75),(85,.65),
                                           (90,.90),(116,.90),(127,.72),(131,.84)])
