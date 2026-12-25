"""Athletic shoulder ride in metric carrier space; late frames leave the saddle."""
from pursuit import *
# Skull, hips, pelvis in H.Chest pre-skin space, body turn, lean and bank,
# then independent face turn/lean/bank. Lens and gait are not free variables.
RIDE=cues([
(520,850,196,680,187,-.285,.421,2.415,214,84,4,190,45,8),
(522,821,224,645,205,-.285,.462,2.369,217,88,6,197,52,10),
(524,808,238,629,218,-.253,.430,2.389,213,89,12,186,57,6),
(526,646,172,536,182,-.192,.345,2.413,191,77,17,179,49,4),
(528,430,70,406,158,-.19,.334,2.409,166,47,21,159,18,8),
(530,353,92,341,204,-.258,.332,2.347,126,36,8,109,0,5),
(532,331,115,323,238,-.31,.412,2.257,113,28,4,101,-1,-3),
(534,296,123,316,242,-.369,.430,2.199,113,35,-10,112,-4,-1),
(536,306,139,314,249,-.362,.438,2.161,119,41,-12,114,5,-8),
(538,340,146,334,252,-.327,.450,2.159,126,41,-13,131,13,-11),
(540,373,177,340,278,-.290,.528,2.155,139,53,-10,141,21,-12),
(542,409,167,350,284,-.24,.611,2.146,158,53,-9,172,19,2),
(544,465,111,363,277,-.13,.61,2.183,176,46,3,194,9,9),
(546,452,104,388,268,-.056,.531,2.203,191,42,-3,188,14,1),
(548,398,139,412,264,-.027,.455,2.175,197,25,-14,181,12,-4),
(550,412,178,424,295,-.125,.443,2.123,197,14,-20,178,25,-14),
(552,408,147,417,290,-.184,.453,2.171,182,11,-15,168,25,-12),
(554,376,103,397,265,-.199,.477,2.246,170,1,-18,143,7,-11),
(556,335,104,375,248,-.266,.513,2.254,158,-9,-18,131,0,-7),
(558,312,94,370,247,-.281,.502,2.280,134,-15,-22,98,-4,-8),
(560,309,96,365,249,-.316,.462,2.315,104,-13,-22,68,-5,-12),
(561,312,102,368,255,-.306,.446,2.31,107,-13,-22,65,-6,-13),
(562,319,107,372,258,-.299,.444,2.304,113,-13,-21,68,-6,-12),
(564,356,92,384,239,-.281,.443,2.265,136,-11,-19,87,-5,-11),
(566,409,95,410,235,-.263,.422,2.23,154,9,-18,131,4,-5),
(568,432,112,429,245,-.246,.411,2.211,176,28,-9,161,18,-3),
(570,443,119,407,264,-.222,.414,2.188,182,25,-5,168,20,-4)])
def rider(q,car):
    a,b,h,turn,bend,bank,gaze,pitch,tilt=q
    point=app(car['Chest'],V(a,b,h))*HS
    # Opening body lies almost horizontally over the back. The spine remains
    # bent as the pelvis falls down the shoulder. Use full rotations, not Euler
    # interpolation between local armature poses.
    rotations=[R(turn,bend*.73,bank*.82),R(turn,bend*.927,bank*.97),
               R(turn,bend,bank),R(.55*turn+.45*gaze,.75*bend+.25*pitch,.55*bank+.45*tilt),R(gaze,pitch,tilt)]
    return translate(rest_torso(S,SS,rotations),point/SS)
def body_shell(v):
    a=np.array([[0,.006,1.838,.431,.267,.395],[0,.002,2.116,.518,.302,.273],
                [.343,.016,2.173,.234,.295,.237],[0,-.061,2.346,.239,.246,.189]])
    d=v.copy();d[:,0]=np.abs(d[:,0])
    x=(d[:,None,:]-a[None,:,:3])/a[None,:,3:]
    return ((np.linalg.norm(x,axis=-1)-1.)*np.array([.291,.293,.246,.227])).min(axis=1)
def solve_ride(f,p):
    t=body(f);m=landmarks(H,HS,t);inv=np.linalg.inv(t['Chest']);q0=p[4:].copy()
    # Requested pixels are explicitly anchored in the supplied motion. Hidden
    # depths are constrained by the actual moving shoulders and sternum.
    def err(q,echo=False):
        t2=rider(q,t);a=landmarks(S,SS,t2)
        xy=uv(f,np.array([a['skull'],a['pelvis']])).ravel()
        marks=np.stack([a[k] for k in ('pelvis','spine','shoulder.L','shoulder.R','skull','neck')])
        marks=np.vstack([marks,app(t2['Chest'],S.chest)*SS])
        local=app(inv,marks/HS)
        r=np.array([.132,.117,.088,.088,.125,.102,.137])
        d1=body_shell(local)*HS-r;d2=np.linalg.norm(marks-m['skull'],axis=1)-.204-r
        cfg=np.array([.141,.093,.107,14.,17.,14.,19.,21.,15.])
        widths=V(9.,9.,16.,17.) if f<542 or f>548 else V(18.,19.,23.,18.)
        if echo:print(f,'head+hip',np.rint(xy).astype(int),'contacts',np.round(np.minimum(d1,d2),2))
        return np.r_[(q-q0)/cfg,(xy-p[:4])/widths,
                np.minimum(d1+.005,0)/.009,np.minimum(d2+.003,0)/.008,
                max(.312-q[1],0.)/.018,max(q[1]-.65,0.)/.024,max(abs(q[0])-.492,0.)/.021]
    result=least_squares(err,q0,max_nfev=27,loss='soft_l1',f_scale=2.)
    return result.x
def solve():
    solved=np.array([solve_ride(f,p) for f,p in zip(TIMES[:51],RIDE[:51])])
    q=RIDE[:51,4:];solved=q+gaussian_filter1d(solved-q,.94,axis=0,mode='nearest')
    np.save(ART/'ride.npy',solved)
    for i,p in enumerate(solved):
        f=F0+i
        if f%3 or f==570:
            if f not in (520,523,526,528,530,534,538,541,544,549,553,556,561,565,570):continue
        t=body(f);s=rider(p,t);m=landmarks(S,SS,s)
        print(f,'q',p.round(2).tolist(),'skull, pelvis, shoulder',np.rint(uv(f,np.array([m[k] for k in ('skull','pelvis','shoulder.L','shoulder.R')]))).astype(int).tolist())
if __name__=='__main__':solve()
