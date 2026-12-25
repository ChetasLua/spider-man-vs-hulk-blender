"""Native S62–S65 staging, four cameras sharing one pressure/contact solution.
Depth and hidden motion are reconstructed, not sourced from rig or camera files.
Kinematics are metric. Distal digits, pronation and palms are solved separately."""
from wide import *
ARCS=np.load(ART/'arcs.npy') if (ART/'arcs.npy').exists() else None
WIDE=np.load(ART/'wide.npy');G=np.load(ART/'gloves.npy');LOW=np.load(ART/'lower.npy')
RES=json.loads((ART/'residuals.json').read_text())
BODY=V(-1.632,.032,.783,76,92,66,2,78,48,1)
def blend(a,b,t):return a+(b-a)*t
def clean_res(name,shot,amount=.66):
    _,lo,hi,mid=STAGES[shot-62]
    q=np.array([RES[str(j)][name] for j in range(lo,hi+1)])
    q=gaussian_filter1d(q,amount,axis=0,mode='nearest')
    return q[np.clip(np.arange(F0,F1+1)-lo,0,len(q)-1)]
def travel():
    c=np.zeros((COUNT,3))
    for shot in (63,64,65):
        _,lo,hi,mid=STAGES[shot-62]
        if shot==64:obs=clean_res('mask',shot,1.2)*.66
        else:
            obs=(clean_res('lens',shot,1.0)*.52+clean_res('far',shot,1.0)*.21+clean_res('chin',shot,1.0)*.27)
        for f in range(lo,hi+1):
            i=f-F0
            if shot==64:d=V(obs[i,0],0,-obs[i,1])/264.
            else:
                J=(uv(f,HEAD+np.array([T,Y])*.001)-uv(f,HEAD)).T*1000
                a=np.linalg.solve(J,obs[i]);d=T*a[0]+Y*a[1]
            c[i]=d
    for f0,f1 in [(3009,3015),(3056,3065)]:
        for f in range(f0,f1):c[f-F0]=blend(c[f0-F0],c[f1-F0],ramp(f,f0,f1))
    # The mask hits the slab before the cut. A small compliant recoil damps out.
    for f in range(2945,2955):
        c[f-F0]=c[2955-F0]*ramp(f,2945,2955)+N*.011*np.sin((f-2945)*1.1)*ramp(f,2945,2948)*ramp(-f,-2955,-2947)
    return c
SHIFT=travel()
FIST=clean_res('knuckles',64);BROW=clean_res('brow',64);EAR=clean_res('ear',64)
DASH=keys([(19,-.257,-.045,-.008,10,-17,14), (20,-.208,-.071,.011,10,-21,11),
           (22,-.105,-.082,.018,9,-25,6),(24,-.054,-.016,.067,8,-1,13),
           (26,-.033,.105,.020,5,20,-6),(27,-.014,.120,.015,2,26,-8),(29,-.031,.108,.029,5,22,-7),
           (33,-.065,.071,.079,9,17,-6),(39,-.098,.055,.113,12,10,-4),
           (42,-.084,.033,.093,10,6,-4),(45,-.025,.010,.036,5,4,1),(47,0,0,0,0,0,0)])
RIGHT=keys([(19,-.257,.173,.648,.48),(21,-.188,.190,.679,.22),(23,-.086,.258,.748,.41),
            (25,.026,.349,.841,.52),(27,.078,.416,.753,.58),(29,.074,.413,.758,.54),
            (34,.042,.317,.827,.49),(40,.048,.290,.865,.45),(43,.071,.308,.867,.37),
            (45,.085,.398,.832,.19),(47,.052,.433,.811,.19),(49,.035,.42,.814,.22)])
LEFT=keys([(19,.116,-.145,.800,.48),(21,.059,-.134,.751,.66),(23,.097,-.106,.767,.68),
           (25,.088,.035,.780,.57),(27,.122,.114,.764,.68),(29,.084,.107,.783,.73),
           (34,.073,.091,.849,.56),(40,.085,.039,.886,.42),(43,.101,-.007,.846,.24),
           (45,.105,-.064,.806,.20),(47,.091,-.092,.809,.16),(49,.086,-.078,.793,.24)])
PULL=series([(2919,0),(2980,0),(2988,.125),(2997,.689),(3004,.857),(3013,1.),(3050,1.),(3061,0.),(3075,0.),(3097,.07),(3107,.09),(3131,.08)])[:,0]
MIGRATE=series([(2919,0),(2980,0),(3004,.034),(3018,.301),(3048,.34),(3061,1.),(3131,1.)])[:,0]
PRESSURE=series([(2919,.0),(2968,.012),(2977,.0),(3002,.13),(3016,.38),(3037,.42),(3049,.51),(3063,.965),(3074,1.),(3103,.926),(3131,.905)])[:,0]
COVER=series([(2919,0),(3047,0),(3056,.24),(3060,.94),(3075,1.),(3131,1.)])[:,0]
GEAR=keys([(19,.152,.78),(21,.155,.93),(23,.245,.98),(26,.30,.99),(27,.345,.99),
           (29,.382,.79),(32,.365,.515),(36,.289,.44),(41,.211,.59),(44,.111,.89),(46,.08,.98),(48,.074,.994),(54,.046,.994)])
CROOK=keys([(19,.701,-.330,-.642,.601,.345,.68,.710,-.31,-.68,-.22,-.82,.61),
            (21,.756,-.265,-.601,.571,.195,.754,.516,-.47,-.74,-.17,-.81,.61),
            (23,.714,-.518,-.461,.546,.167,.826,.696,-.32,-.616,-.28,-.89,.57),
            (25,.84,.18,-.53,.53,.16,.812,.841,.14,-.462,.08,-.92,.44),
            (27,.82,.39,-.38,.20,.30,.94,.84,.289,-.421,.27,-.805,.47),
            (30,.915,.315,-.232,.171,.154,.939,.86,.42,-.318,.30,-.795,.49),
            (33,.883,.369,-.213,.157,.202,.979,.826,.35,-.472,.111,-.84,.499),
            (39,.818,.259,-.501,.436,.26,.84,.69,.04,-.71,-.32,-.54,.76),
            (43,.741,-.32,-.599,.438,.457,.8,.685,-.34,-.673,-.36,-.723,.631),
            (45,.748,-.441,-.437,.392,.666,.5,.65,-.41,-.743,-.238,-.779,.594),
            (48,.823,-.12,.042,-.04,.833,.58,.65,-.415,-.623,-.17,-.898,.515),
            (54,.86,-.08,.021,-.09,.813,.61,.71,-.47,-.52,-.14,-.766,.694)])
def soft_leg(sk,t,sc,s,foot,pole,angles):
    a=sfx(s);b='Thigh'+a;d='Shin'+a;e='Foot'+a
    hip=app(t['Pelvis'],sk.origin[b])*sc
    knee,end=ik(hip,foot,sk.thigh*sc,sk.calf*sc,pole)
    if sk.h and s<0:
        # The knee traces a fixed-height arc on the inside of the planted ankle.
        axis=norm(end-hip);center=hip+axis*((knee-hip)@axis);vertical=norm(Z-(Z@axis)*axis);side=np.cross(axis,vertical)
        radius=np.linalg.norm(knee-center);dh=np.clip((.204-center[2])/vertical[2],-radius*.998,radius*.998)
        sign=-1 if side[1]>0 else 1
        knee=center+dh*vertical+side*sign*np.sqrt(max(0,radius*radius-dh*dh))
    flex=norm(norm(knee-hip)-norm(end-knee))
    for n,p,q in [(b,hip,knee),(d,knee,end)]:
        t[n]=move(frame(p,q,s,flex)@sk.axes[n].T,sk.origin[n],p/sc)
    t[e]=move(R(*angles),sk.origin[e],end/sc)
    return [np.linalg.norm(end-foot),knee[2]]
def pitch_side(f,i):
    q=BODY.copy()
    # Breathing, a minute side slide and measured eyebrow movement.
    b=math.sin((f-3025)*.139);twitch=math.sin((f-3025)*.61)
    b2=math.sin((f-3025)*.171)
    q[2]+=.005*b2;q[4]+=.29*b;q[5]+=.34*b
    if f<3013 or f>3059:
        c=ramp(f,3060,3072) if f>3059 else ramp(-f,-3013,-3002)
    else:c=0.
    x,y=blend(.52*BROW[i]+.48*EAR[i],V(3.*b,-6.*b2),c)
    q[0]+=.00212*x;q[2]-=.00161*y
    q[5]+=.112*y;q[7]+=.105*x;q[8]+=.14*y-1.92*b+.25*twitch
    q[9]+=.079*y-.94*b2
    return q
def cage(i):
    wrist,A,c=grasp(PRESSURE[i])
    # Interpolating two articulated contact cages is nonlinear. Lift at the
    # mid-arc to clear the brow while the index rolls over the upper rim.
    arc=4*PRESSURE[i]*(1.-PRESSURE[i])
    wrist=wrist+(.011*arc)*A[:,0]
    return wrist,A,c
def giant(i):
    f=F0+i;late=ramp(f,2950,2972)
    q=blend(WIDE[min(i,35),:10],pitch_side(f,i),late)
    # The opening is a lower lunge on the rear knee. Compress the pelvis and
    # compensate in the spine so the brow remains over the victim's eyeline.
    recover=ramp(f,2941,2948)
    dip=(1.-recover)*(.177-.089*np.exp(-((f-2927)/2.6)**2))
    q[2]-=dip;q[5]-=dip*22.5
    q[2]-=.034*late;q[4]-=.66*late;q[7]-=9.9*late;q[8]+=1.05*late;q[0]-=.029*late
    t=trunk(q);root=anchors(t)
    data={}
    for s in (-1,1):
        a=sfx(s);sh=root['shoulder'+a];w,p=targets(min(f,2954),WIDE[min(i,35)])[s]
        turn=CROOK[i];u=0 if s>0 else 6
        M=frame_u(turn[u:u+3],turn[u+3:u+6],s)
        ctrl=fingers(GEAR[i,0 if s>0 else 1],5.8 if s>0 else .32)
        if s>0:
            # Two inclined reaches and the final wrap; the incoming hand and
            # final fingertip cage have different pronation.
            lead=ramp(f,2943,2947.35)
            fw,FM,fc=cage(i)
            if f>=2945:w=w+(SHIFT[i]+fw-hw)*lead
            M=mix(M,FM,lead);ctrl=blend(ctrl,fc,ramp(f,2944,2949))
            w+=V(.007,.109,.073)*math.exp(-((f-2921.6)/1.81)**2)
            w+=V(-.011,.023,.104)*math.exp(-((f-2923.04)/1.30)**2)
            theta=81.-41.*(ramp(f,3000,3018)-ramp(f,3050,3065))+2.5*math.sin((f-2977)*.096)
            pole=.5*(sh+w)+rotate(w-sh,theta)@V(0,-.1,-.45)
            p=blend(p,pole,ramp(f,2946,2959))
        else:
            # The stopped right fist falls a few centimetres before the hand is
            # held back. Smoothed measured knuckle travel controls that arrest.
            fx,fy=FIST[i];a0=math.sin((f-3025)*.154);a1=math.sin((f-3025)*.071)
            D=norm(V(.635+.048*a1,-.635,-.442-.00105*fy));U=V(-.06,-.733,.672)
            A=frame_u(D,rotate(D,3.*a0)@U,s)
            z=1.934+.029*a0-.00032*fy
            center=unproject(3025,144.+fx,56.+fy,z)
            goal=center-A[:,2]*.206-A[:,0]*.035
            le=ramp(f,2949,2970)
            p=blend(p,V(-1.50,-1.02,1.78)+V(.031*a0,0.,-.0014*fy),le)
            w=blend(w,goal,le);M=mix(M,A,le)
            ctrl=blend(ctrl,fingers(.987+.006*a0,.2),le)
            w+=V(.004,-.122,.058)*math.exp(-((f-2926.75)/1.25)**2)
        if f<2946 or s<0:_,w=ik(sh,w,H.upper*HS,H.lower*HS,p)
        if ARCS is not None and i<36:
            p=sh+rotate(w-sh,ARCS[0 if s<0 else 1,i])@(p-sh)
        arm=armature(t,H,HS,s,sh,w,p,M,ctrl)
        data['bend'+a]=arm['bend'];data['glide'+a]=arm['glide']
    data['plant.R']=soft_leg(H,t,HS,-1,V(-2.009,-.538,.28481),V(-1.251,-.46,.14),(87,128,0))
    data['plant.L']=soft_leg(H,t,HS,1,V(-.937,1.018,.127*HS),V(-1.093,.809,.854-dip*1.72),(102,0,0))
    return t,data
def spider(i):
    f=F0+i
    dx,dy,dz,a,yaw,roll=DASH[i];head=HEAD+SHIFT[i]+V(dx,dy,dz)
    pulse=.43*math.sin((f-2977)*.193)+.19*math.sin((f-2977)*.076)
    compression=1.-.67*ramp(a,2,9)
    Q=[R(-89,-63.4+a*.27-9.9*compression,4+roll*.20),R(-90,-69+a*.32+pulse*.14+3.07*compression,1.4+roll*.25),
       R(-90,-74.2+a*.62+pulse*.46+9.06*compression,1.8+.26*roll),R(-92,-73.4+a*.73+pulse*.69-23.81*compression,-.7+.44*roll),
       SUPINE@R(-8.+yaw,-9.7+a*.45,-1.9+roll)]
    t=rest_torso(S,SS,Q);translate(t,head/SS-app(t['Head'],SV))
    data={};marks=landmarks(S,SS,t)
    for s in (-1,1):
        name=sfx(s);sh=marks['shoulder'+name]
        if s<0:
            par=blend(G[0,0],G[0,1],MIGRATE[i]);par[1]+=.003*math.sin((f-2977)*.103)
            par[6:22:4]+=1.35*math.sin((f-2977)*.243)
            fw,FM,fc=cage(i)
            goal,orientation,d=redpose(par,s,w=fw+SHIFT[i],m=FM)
            goal+=FM[:,0]*.021*(4.*MIGRATE[i]*(1.-MIGRATE[i]))
            x=RIGHT[i]
            w=x[:3]+V(.0,.011,.046)*math.exp(-((f-2921)/1.48)**2)+V(-.041,.059,-.056)*math.exp(-((f-2944)/1.21)**2);U=V(-.27,.71,.721);D=V(.795,-.231,.293)
            p=blend(V(-.367,.419,.595),V(-.237,.432,.507)+.42*V(dx,dy,dz),ramp(f,2919,2926))
            p=blend(p,V(-.361,.303,.433),COVER[i])
            t0=ramp(f,2945.1,2954)
        else:
            aux=blend(G[1,0],G[1,1],COVER[i]);par=blend(aux,LOW[:28],PULL[i])
            par[6:22:4]+=1.49*math.sin((f-2977)*.241)
            goal,orientation,d=redpose(par,s,head=head)
            goal+=V(-.009,-.022,.027)*(4.*PULL[i]*(1.-PULL[i]))+V(.0,-.012,.005)*PULL[i]
            # Sliding the scapula takes part of the compression at the elbow.
            sh=sh+PULL[i]*LOW[28:31]
            x=LEFT[i];w=x[:3]+V(-.046,-.075,.055)*math.exp(-((f-2947)/1.77)**2);U=V(-.25,-.52,.783);D=V(.792,.364,.277)
            p=blend(V(-.238,-.414,.455)+.45*V(dx,dy,dz),V(-.173,-.331,.535),PULL[i])
            t0=ramp(f,2944.6,2951)
        w=blend(w,goal,t0)
        ctrl=blend(fingers(x[3],2.2),d,t0)
        A=mix(frame_u(D,U,s),orientation,t0)
        t['Clavicle'+name]=move(t['Chest'][:3,:3],S.origin['UpperArm'+name],sh/SS)
        arm=armature(t,S,SS,s,sh,w,p,A,ctrl)
        data['bend'+name]=arm['bend'];data['glide'+name]=arm['glide']
    kick=math.exp(-((f-2927)/3.6)**2);tense=math.exp(-((f-2949)/4.2)**2)
    data['plant.L']=soft_leg(S,t,SS,1,V(-.943,-.737,.076*SS),V(-.791,-.514,.335+.049*kick),(-29,0,0))
    data['plant.R']=soft_leg(S,t,SS,-1,V(-.883,.407,.076*SS),V(-.789,.348+.047*tense,.583+.078*kick),(-101,0,0))
    return t,data
def alongside(previous,newdir):
    z=norm(newdir);old=previous[:,2];axis=np.cross(old,z)
    if np.linalg.norm(axis)<1.e-7:return previous
    return rotate(axis,np.degrees(np.arccos(np.clip(old@z,-1.,1.))))@previous
def clean_roll(sk,poses):
    # Smooth torsion in a parallel-transport frame, never joint positions.
    # An IK pole flips close to full extension. Filtering global Euler values
    # would pull the hands apart; filtering roll preserves both endpoints.
    basis=list(sk.bones)
    poses=np.array(poses)
    for n,width in [('UpperArm.R',1.14),('Forearm.R',1.03),('UpperArm.L',1.09),('Forearm.L',.95),
                    ('Shin.R',.76),('Shin.L',.76),('Thigh.R',.8),('Thigh.L',.8)]:
        j=basis.index(n);m=poses[:,j];B=m[:,:3,:3]@sk.axes[n]
        roll=np.zeros(len(poses))
        for i in range(1,len(roll)):
            z=B[i,:,2];u=alongside(B[i-1],z)[:,0];v=B[i,:,0]
            roll[i]=roll[i-1]+np.degrees(np.arctan2(z@np.cross(u,v),u@v))
        add=gaussian_filter1d(roll,width,mode='nearest')-roll
        for i,delta in enumerate(add):
            d=B[i,:,2];p=sk.origin[n];q=app(m[i],p)
            m[i]=move(rotate(d,delta)@m[i,:3,:3],p,q)
    return poses
def entry(sk,sc,t,checks,f):
    m=landmarks(sk,sc,t);coords={k:v.round(6).tolist() for k,v in m.items()}
    return dict(frame=f,world=coords,xy={k:uv(f,v).round(2).tolist() for k,v in m.items()},checks=checks)
def export():
    data=[];actors=[]
    for sk,sc,evaluate in [(S,SS,spider),(H,HS,giant)]:
        motion=[];record=[]
        for i in range(COUNT):
            t,checks=evaluate(i)
            motion.append([t[n] for n in sk.bones]);record.append(entry(sk,sc,t,checks,i+F0))
        m=clean_roll(sk,motion);data.append(m)
        for n in ('bend.L','bend.R','glide.L','glide.R','plant.L','plant.R'):
            a=np.array([r['checks'][n] for r in record]);a=a if a.ndim==1 else a[:,0]
            print(sk.hero,n,'max',round(a.max(),4),'at',int(a.argmax()+F0),'fringe',round(a[36:].max(),4))
        actors.append(dict(label=sk.hero,scale=sc,bones=list(sk.bones),frames=record))
    np.save(ART/'motions.npy',np.array(data));(ART/'timing.json').write_text(json.dumps(dict(actors=actors),separators=(',',':')))
    v=to_scene()
    v['placeholders']={sk.hero:actor['frames'][3025-F0]['world'] for sk,actor in zip((S,H),actors)}
    (ART/'stage.json').write_text(json.dumps(v,indent=1))
if __name__=='__main__':export()
