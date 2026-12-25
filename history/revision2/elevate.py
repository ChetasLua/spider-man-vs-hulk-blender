"""Supporting inserts: motivated light, lens registration and handling."""
from movement import V,R,X,Y,Z,ease,beat,rail,Tracks,Camera,find_cast
import atrium,math,bpy
from lighting import area
def mist(s,name,p,r,glow,rho,c='739eb6',drift=None):
    atrium.volume(name,c,glow,rho,fall=2.04)
    ob=atrium.mist(s.collection,atrium.ALL,name,p,r)
    if drift:
        a,b,vec=drift
        ob.keyframe_insert(data_path='location',frame=a)
        ob.location+=V(*vec);ob.keyframe_insert(data_path='location',frame=b)
        ob.scale=(1.4,1.25,1.16);ob.keyframe_insert(data_path='scale',frame=b)
        ob.scale=(.81,.89,.85);ob.keyframe_insert(data_path='scale',frame=a)
    return ob.name
def apply(s,ctx):
    take=ctx['take'];first,last=ctx['start'],ctx['end']
    if take not in ('Aftershock','Slab','Tether','Catch','Corridor'):return {}
    report={'actors':[],'preserved':[],'atmosphere':[],'lights':[]}
    marks=sorted([(m.frame,m.camera) for m in s.timeline_markers if m.camera],key=lambda pair:pair[0])
    banks={}
    def bank(o):
        if o not in banks:banks[o]=Tracks(o,first,last,{k for k,c in marks})
        return banks[o]
    cast=find_cast(s,bank,report)
    if take=='Aftershock':
        report['lights']+=[area(s,'Glass • scraped wire',(-.89,-.743,1.21),(-.2,0,.53),(.614,1.094),15.1,(.416,.806,1.),142),
           area(s,'Slab • shallow bounce',(.54,.663,.993),(.12,.07,.451),(.213,.717),6.71,(.834,.952,1.),121)]
        report['atmosphere'].append(mist(s,'Quartz • lift',(-.881,.442,.813),(.549,.982,1.3),.061,.032,'6e9ca8',(2808,2908,(.213,.132,.429))))
    if take=='Corridor':
        # A softening wall of backlit dust, plus two separate smoke tongues peeling off the shoulders.
        for i,(x,y,z) in enumerate([(-1.271,-21.91,1.16),(1.314,-22.269,1.43),(.18,-19.262,1.84)]):
            r=[(.981,1.73,2.13),(.787,.995,1.73),(3.77,2.67,2.77)][i]
            report['atmosphere'].append(mist(s,'Haze • conduit '+str(i),(x,y,z),r,(.124,.187,.057)[i],(.127,.17,.194)[i],('7593a2','b2c6cf','617a7c')[i],(770,835,((i-.9)*.234,-.315,.727))))
        for ob in s.objects:
            if ob.type=='LIGHT' and 'shutter • left' in ob.name:ob.data.energy*=.34
            if ob.type=='LIGHT' and 'cheek' in ob.name:ob.data.energy*=.71
    if take=='Tether':
        # Hanging, not uniformly scaled: wind carries the construction dust away from falling matter.
        report['atmosphere'].append(mist(s,'Masonry dust',(1.77,-2.47,-3.22),(1.72,1.614,3.318),.076,.071,'8d938f',(2518,2566,(-1.13,-.814,-1.687))))
    if take=='Slab':
        report['atmosphere'].append(mist(s,'Slab veil',(-.71,.41,2.211),(.66,1.07,1.13),.027,.036,'8bb6c4'))
    if take=='Catch':
        report['lights'].append(area(s,'Red bounce',(.87,-.301,2.387),(.02,0,1.61),(.351,.862),12.45,(.916,.363,.187),94))
    for f in range(first,last+1):
        if take=='Aftershock' and 2829<=f<=2848:continue
        ob=next((c for t,c in reversed(marks) if t<=f),s.camera)
        c=Camera(ob,bank(ob),bank(ob.data),f)
        if not c.usable:continue
        sp=cast[0].pose(f) if 0 in cast else None
        hx=hy=0.;sc=1.
        if take=='Tether':
            sc=1.127+.036*beat(f,2518,2534,2551,2567);hx=.016;hy=-.014
            for cu in bpy.data.curves if f==first else []:
                if 'strand' in cu.name.lower():cu.bevel_depth*=.67
        elif take=='Catch' and sp:
            w=beat(f,1151,1159,1165,1168)
            shoulder=sp.at('UpperArm.R')
            tgt=sp.at('Hand.R')+c.q@V(.079,-.129,-.007)
            sp.ik(-1,False,tgt,shoulder+c.q@V(-.31,-.42,.14),w,rebuild=True,keep_tip=True)
            sp.rotate('Head',sp.rot('Head')@R(2,16,4),w)
            sp.fingers(-1,(.256,.063,.223,.464,.416),8.2,w)
            sp.write();sc=.939;hx=-.019;hy=.009
        elif take=='Corridor':
            if f>=765:
                sc=1+.109*ease(f,796,815);hy=.023*beat(f,768,780,796,813)
            elif f>=711:hy=.008
        elif take=='Slab':sc=.957
        elif take=='Aftershock' and sp:
            if f<=2828:
                sp.rotate('Head',sp.rot('Head')@R(-19,-7,-6),.857)
                sp.fingers(-1,(.293,.08,.171,.254,.286),10.)
                hx=-.038;hy=.006
            else:
                w=beat(f,2849,2858,2871,2891)
                sp.rotate('Head',sp.rot('Head')@R(-7.,6.,-9.),w)
                sp.fingers(-1,(.27,.29,.33,.441,.52),6.,w)
                sp.fingers(1,(.152,.21,.24,.375,.444),9.,w)
                hx=.02*w;sc=1+.054*w
            sp.write()
        if abs(sc-1)>.00001 or take in ('Aftershock','Corridor'):c.write(l=sc*c.l)
        if hx or take in ('Aftershock','Corridor'):c.d.push('shift_x',f,(c.sx+hx,),(c.sx,))
        if hy or take in ('Aftershock','Corridor'):c.d.push('shift_y',f,(c.sy+hy,),(c.sy,))
    report['keys']=sum(item.commit() for item in banks.values())
    return report
