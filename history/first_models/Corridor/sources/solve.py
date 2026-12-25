"""Metric Corridor stunt. Independent actor bones, tracked rolling chase, foot skid and pullback."""
from pathlib import Path
import sys,numpy as np,json,math
BASE=Path(__file__).resolve().parents[1];ART=BASE/'sources';PRJ=BASE.parent.parent
sys.path.insert(0,str(BASE.parent/'Burst/sources'))
from pursuit import upper,leg,arm,landmarks,app,move,frame,V,X,Y,Z,O,R,H,S,HS,SS,sfx,norm,mat3
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
F0=623;F1=839;TIMES=np.arange(F0,F1+1)
def controls(rows):
    a=np.array(rows,float);return PchipInterpolator(a[:,0],a[:,1:],axis=0)(np.clip(TIMES,a[0,0],a[-1,0]))
def par(a,b,t):return a+t*(b-a)
def smooth(f,a,b):
    x=np.clip((f-a)/(b-a),0.,1.);return x*x*(3-2*x)
def v(f,curve):return curve[int(np.clip(f-F0,0,len(curve)-1))]
def pulse(f,m,w):return np.exp(-((f-m)/w)**2)
# Carrier path; the two cameras straddle a single world-space run.
MOTION=controls([
(623,-.088,-3.2,1.31, 11,4,31,6,0,11,1),
(632,.026,-4.973,1.199,-12,-8,39,-6,-2,17,-5),
(642,-.13,-6.94,1.202,8,12,42,4,4,22,7),
(651,.079,-8.704,1.325,-5,-14,29,-7,-2,10,-4),
(660,-.067,-10.634,1.236,9,11,36,7,2,14,3),
(670,.086,-12.72,1.237,-13,-14,37,-3,-4,18,-4),
(680,-.102,-14.66,1.281,11,11,32,9,4,12,5),
(688,.137,-16.04,1.271,-9,-14,35,-8,-4,15,-4),
(697,-.03,-17.51,1.243,8,4,37,6,2,21,4),
(710,.06,-19.48,1.251,-8,-11,39,-5,4,16,-4),
(716,-.026,-20.01,1.207,8,9,36,4,3,18,2),
(727,-.132,-20.851,1.16,-6,-12,40,-9,-5,19,-3),
(736,-.145,-21.547,1.235,-2,-6,31,2,3,12,5),
(746,-.094,-22.047,1.191,9,12,37,5,3,16,4),
(756,.008,-22.363,1.131,14,18,44,6,1,22,6),
(764,.067,-22.427,1.095,9,9,47,7,-2,27,3),
(769,.039,-22.42,1.137,2,9,48,-3,14,28,-7),
(774,.051,-22.428,1.183,1,4,41,8,8,21,5),
(778,.026,-22.449,1.211,-1,-6,34,6,7,8,6),
(783,.033,-22.46,1.224,2,-7,32,1,9,1,1),
(789,.021,-22.463,1.212,-2,-2,33,-4,8,-1,-3),
(796,.018,-22.481,1.208,-3,-3,35,-7,8,3,-4),
(802,.006,-22.472,1.183,0,7,38,-3,3,8,-2),
(810,-.025,-22.423,1.142,5,7,42,-5,2,17,-2),
(817,-.018,-22.458,1.122,4,7,44,1,-2,17,3),
(824,-.029,-22.477,1.176,0,1,28,3,1,5,3),
(831,.008,-22.44,1.245,-4,-4,9,-2,-3,-7,-2),
(839,.015,-22.391,1.285,-2,-1,-3,-1,0,-10,-2)])
def hroot(f):
    q=v(f,MOTION).copy()
    x=(1-smooth(f,708,716))
    b=(f-624)*np.pi/5.7
    q[2]+=.048*x*math.sin(2*b);q[4]+=8*x*math.sin(b);q[6]+=4*x*math.cos(b)
    return q
def stepfoot(f,s):
    # Heel strike • passing toe • push-off • web tension and final plant.
    pre=[i for i in range(618,712,6) if ((i-618)//6)%2==(1 if s>0 else 0)]
    contacts=pre+([720,738,756] if s>0 else [712,729,746])
    def loc(i):
        p=hroot(i)[:3];p[2]=.127*HS
        if i<711:p+=V(s*.305,.002,0)
        elif i<746:p+=V(s*.344,-.12,0)
        elif s>0:p=V(.416,-22.92,.127*HS)
        else:p=V(-.374,-21.988,.127*HS)
        return p
    j=max(0,max([ii for ii,r in enumerate(contacts) if r<=f] or [0]))
    a=contacts[j];p=loc(a)
    if j==len(contacts)-1:return p,R(s*9)
    z=contacts[j+1]
    end=a+(3 if a<711 else 7)
    start=z-(1 if z<711 else 0)
    u=np.clip((f-end)/max(start-end,1),0.,1.)
    p=par(p,loc(z),u*u*(3-2*u));h=math.sin(np.pi*u)
    if a<711:p+=V(.071*s*h,.253*h,.421*h)
    else:
        p+=V(.038*s*h,.087*h,.18*h)
        p[1]-=.14*smooth(f,a,end)*(1-u)
    return p,R(s*8,-34*h+13*math.sin(2*np.pi*u),s*5*h)
def giant(f):
    q=hroot(f);t=upper(H,HS,q);m=landmarks(H,HS,t)
    for s in [-1,1]:
        a=sfx(s);sh=m['shoulder'+a];hip=m['hip'+a]
        w,rot=stepfoot(f,s)
        leg(H,HS,t,s,w,hip+V(.17*s,-.75,-.15),rot)
        phase=math.sin((f-621)*np.pi/6.)*s
        kick=smooth(f,718,749)
        swing=V(s*(.212+.077*math.cos(f*.52)),.665*phase-.244,-.649+.145*phase)
        hold=V(s*(.338+.079*math.sin((f-734)*.11)), -.534,-.742+.072*math.cos(f*.41))
        drive=par(swing,hold,kick)
        curl=smooth(f,797,814);spread=smooth(f,813,836)
        drive=par(drive,V(.411*s,-.531,-.581),curl)
        tip=V(s*1.089,-.074,.255+.093*s)
        drive=par(drive,tip,spread)
        pole=sh+V(s*(.493+.09*spread),.204+.411*phase*(1-kick),-.247+.461*spread)
        arm(H,HS,t,s,sh+drive,pole,.493+.321*curl-.43*spread,2.8+3*spread,12.*s-21.*phase*(1-kick))
    return t
# Pelvis track in metres, trunk winding, dive and face opposition. The
# athlete wheels around the aisle as the rolling camera follows him.
CUES=controls([
(623,.23,-6.955,1.53,178,190,63,8,181,33,7),
(628,.161,-7.884,1.64,151,129,37,18,74,8,-12),
(633,.209,-8.81,1.51,124,72,28,17,36,8,11),
(638,-.163,-9.82,1.291,77,34,36,9,15,14,-6),
(643,-.537,-10.822,1.441,56,37,19,21,21,8,12),
(648,-.708,-11.696,1.507,11,13,58,28,-7,21,14),
(653,-.652,-12.749,1.481,-16,-29,36,19,-8,8,11),
(658,-.776,-13.744,1.789,-39,-62,15,-18,-11,14,-9),
(663,-.943,-14.811,2.124,-68,-95,17,-52,-73,5,-43),
(668,-1.193,-15.997,2.25,-94,-102,21,-63,-71,16,-52),
(673,-1.164,-17.008,2.131,-102,-131,8,-57,-118,-6,-39),
(678,-.94,-18.014,1.917,-127,-146,28,-55,-154,5,-36),
(683,-.428,-19.018,1.767,-152,-158,19,-28,-143,0,-13),
(688,.244,-19.901,1.447,-167,-140,21,-16,-159,0,8),
(693,.543,-20.694,1.266,-172,-194,19,-29,-135,7,-7),
(698,.408,-21.553,1.467,-147,-114,16,24,-103,6,13),
(703,.167,-22.584,1.638,-84,-61,22,15,-14,5,7),
(708,-.012,-23.426,1.711,-36,-32,27,7,1,2,0),
(710,.043,-23.708,1.612,-21,11,32,-4,8,0,-5),
(721,.107,-25.492,.917,3,6,16,-4,23,6,-3),
(735,-.035,-27.851,.884,9,14,26,3,7,11,5),
(753,.012,-30.237,.972,4,5,16,1,12,5,0),
(764,.164,-31.894,.908,6,-7,23,4,5,8,-3),
(785,.233,-33.013,1.008,2,7,18,4,-5,12,2),
(839,.318,-33.532,.989,8,13,15,4,32,8,2)])
def spider(f):
    q=v(f,CUES).copy();q[2]+=.644*smooth(f,627,644)*(1.-smooth(f,657,666))
    b=(f-626)*np.pi/6.
    if f>719:
        q[2]+=.032*math.sin(2*b);q[4]+=9*math.sin(b)
    t=upper(S,SS,q);m=landmarks(S,SS,t)
    Q=t['Chest'][:3,:3];P=t['Pelvis'][:3,:3]
    for s in [-1,1]:
        a=sfx(s);sh=m['shoulder'+a];hip=m['hip'+a];u=math.sin(b)*s
        touch=max(pulse(f,632 if s==1 else 638,4.2),pulse(f,652 if s<0 else 657,4.3),pulse(f,682 if s<0 else 687,4.7),pulse(f,708 if s<0 else 702,3.6))
        natural=Q@V(s*(.344+.08*math.cos(f*.32)),-.28+.18*u,-.181+.326*u)
        follow=V(s*.213,.444,.104+.237*math.sin(f*.56)) if f<702 else V(s*.227,-.517,.031)
        run=Q@V(s*.117,.382*u,-.32)
        dst=par(par(natural,follow,touch),run,smooth(f,710,724))
        pole=sh+Q@V(s*.521,.097,-.103)
        arm(S,SS,t,s,sh+dst,pole,.26+.218*(1-touch),2.8+2.8*touch,-17*s)
        target=hip+P@V(.213*s+.111*u,.264+.37*u,-.57-.18*u)
        if f>709:target=par(target,hip+V(.084*s,.33*u,-.84+.128*u),smooth(f,709,720))
        target[2]=max(.115,target[2]);target[0]=np.clip(target[0],-1.75,1.75)
        leg(S,SS,t,s,target,hip+P@V(.267*s,-.441,-.131),P@R(s*9,-36+12*u,11*s))
    return t
ROLL=controls([
(623,313,225,.174,-256),(626,183,195,.512,-241),(630,371,190,1.138,-225),(634,477,196,1.791,-210),
(638,488,251,2.144,-193),(643,495,287,2.365,-184),(648,520,299,2.566,-171),
(653,476,282,2.724,-155),(658,488,177,2.69,-137),(663,537,137,2.416,-117),
(668,556,132,2.337,-94),(673,533,209,2.253,-77),(678,526,305,2.138,-60),
(683,498,242,2.208,-36),(688,447,302,2.385,-21),(693,481,342,2.648,-14),
(698,485,323,2.684,-9),(703,457,282,2.483,-6),(708,495,255,2.304,-2),(710,475,247,2.333,1)])
MACRO=controls([(765,379,197,1.021),(769,445,194,1.045),(773,526,193,1.057),(777,623,157,1.062),
                (782,653,151,1.089),(789,592,163,1.154),(795,561,152,1.301),(802,551,135,1.616),
                (810,523,129,2.036),(817,501,113,2.461),(825,488,94,2.992),(833,486,86,3.738),(839,436,71,4.341)])
RAW=json.load(open(PRJ/'analysis/camera.json'))
def basis(forward,tilt,roll):
    h=norm(forward);p=np.deg2rad(tilt)
    return mat3(norm(np.cross(h,Z)),Z*np.cos(p)-h*np.sin(p),-h*np.cos(p)-Z*np.sin(p))@R(roll)
def cam(f,s,h):
    if f<=710:
        x,y,d,r=v(f,ROLL)
        m=landmarks(S,SS,s);anchor=.69*m['pelvis']+.31*m['neck']
        # Rotate about the stunt corridor rather than the subject's skull.
        view=V(.053+.188*np.sin((f-630)*.102),1.,0.)
        B=basis(view,-3.+5*math.sin(f*.11),r);l=23.
    elif f<765:
        obj=landmarks(H,HS,h)
        l=35.;x=492.+56*math.cos((f-720)*.107);y=233.
        a=smooth(f,711,727);b=smooth(f,732,750)
        anchor=par(obj['ankle.R'],obj['ankle.L'],.57)+V(0,0,.117)
        anchor[0]=-.19;anchor[1]=par(-19.961,-22.383,(f-711)/53.)
        d=1.419+.062*math.sin((f-711)*.127)
        B=basis(V(1.,-.096,0.),-2.54,np.rad2deg(RAW[f-1]['angle']))
    else:
        x,y,d=v(f,MACRO);l=42.
        anchor=landmarks(H,HS,h)['skull']
        B=basis(V(-.185+.104*smooth(f,770,825),1.,0.),3.95+4.41*smooth(f,799,832),np.rad2deg(RAW[f-1]['angle']))
    eye=anchor-B@V((x-480.)*d/(l*960/36.),(201-y)*d/(l*960/36.),-d)
    return eye,B,l
def xy(camera,p):
    eye,B,l=camera;r=(p-eye)@B
    return V(480.,201.)+V(1,-1)*r[:2]*(l*960/36.)/(-r[2])
def publish():
    actors=[dict(label=sk.hero,scale=sc,bones=list(sk.bones),frames=[]) for sk,sc in [(S,SS),(H,HS)]]
    shots=[dict(shot=i,start=a,end=b,hero=g,track=[])for i,a,b,g in [(12,623,710,653),(13,711,764,756),(14,765,839,789)]]
    data=[[],[]]
    for f in map(int,TIMES):
        t=spider(f);u=giant(f);c=cam(f,t,u)
        for i,(sk,sc,poses) in enumerate([(S,SS,t),(H,HS,u)]):
            data[i].append([poses[n] for n in sk.bones])
            m=landmarks(sk,sc,poses)
            actors[i]['frames'].append(dict(frame=f,world={n:p.round(7).tolist() for n,p in m.items()},xy={n:xy(c,p).round(3).tolist() for n,p in m.items()}))
        k=0 if f<=710 else 1 if f<=764 else 2
        shots[k]['track'].append(dict(frame=f,eye=c[0].tolist(),matrix=c[1].tolist(),lens=c[2]))
        if f in [623,631,639,653,672,683,698,708,711,740,756,785,823,839]:print(f,c[0].round(2),'Hskull',xy(c,m['skull']).round(1))
    assert np.isfinite(data).all()
    np.save(ART/'motions.npy',np.array(data))
    (ART/'timing.json').write_text(json.dumps(dict(actors=actors),separators=(',',':')))
    (ART/'stage.json').write_text(json.dumps(dict(sensor_width=36,dimensions=[3840,1608],cameras=shots),indent=1))
if __name__=='__main__':publish()

