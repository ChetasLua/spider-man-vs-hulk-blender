"""Second-unit catches. Physical pier spacing, refocused lens, palm silhouette,
and wall crossbeams suspended by the weight-bearing web chord."""
from movement import V,X,Y,Z,R,ease,beat,rail,find_cast,Tracks,Camera
from air import focus
from lighting import area
from random import Random
from math import sin,cos,radians
import atrium as A
import bpy

def stair(sc,rec):
    for key,a,b,m,g in [('Dark','19202b','313f52',.4,(13.,12.,3.)),('Cold','3a464e','212d39',.54,(17.,2.,3.)),('Lip','455367','738390',.66,(13.,12.,7.))]:
        A.mat(key,a,.56,m,other=b,grain=g)
    d=A.Batch(sc.collection,'Skylight  /  stair bay',bevel=.007)
    for x,w in [(-1.303,1.409),(.564,.604),(2.09,.93)]:
        d.box((x,2.91,2.339),(w,.39,4.14),'Dark')
        for side in [-1,1]:
            d.box((x+side*w*.43,2.661,2.339),(.054,.22,4.14),'Cold')
            d.box((x+side*w*.49,2.701,2.339),(.039,.294,4.14),'Dark')
            d.box((x+side*w*.31,2.651,2.339),(.026,.088,4.14),'Cold')
            d.box((x+side*w*.44,2.548,2.339),(.011,.029,4.14),'Lip')
    for h in (1.79,2.176,2.569,2.953,3.337):
        d.box((0.,3.138,h),(5.44,.046,.025),'Cold')
    for o in sc.objects:
        if o.name.startswith(('Steel   /   horizontal','Scaffold')):o.hide_render=True;o.hide_viewport=True
    for sd in [-1,1]:
        d.bar((sd*1.44,1.51,1.41),(sd*.709,1.79,2.022),.028,.057,'Cold')
    d.finish()
    for o in sc.objects:
        if o.type=='LIGHT':
            o.data.energy*=.352
        if o.type=='MESH' and 'Southern skylight' in o.name:o.visible_diffuse=False;o.visible_glossy=False
    area(sc,'Blue above the sill',(.647,.207,1.81),(.16,-.19,1.6),(.179,.95),3.075,(.938,.674,.55),84)
    area(sc,'Dull return',(-1.175,-.781,1.597),(-.319,-.123,1.64),(.38,.491),2.04,(.313,.665,.932),75)

def cargo(sc,r):
    rand=Random(354);u=rand.uniform
    for k,a,b,m,sz in [('Shear','6e6c65','d5cabc',.02,3.4),('Powder','aca39a','615853',.07,5.38),
            ('Steel','46433f','1b1f20',.72,37.),('Line','b1bec6','9eafbf',.18,26.),('Slate','3e4547','727675',.165,7.)]:
        A.mat(k,a,.712 if m<.3 else .34,m,other=b,grain=(sz,sz,sz))
    ob=A.Batch(sc.collection,'Rear bay  /  western stringers',bevel=.009)
    for x in (-2.917,2.979):
        for j in range(4):
            ob.box((x,-.107,-1.98-j*3.06),(.219,.37,3.02),'Powder')
            for sd in [-1,1]:ob.box((x+sd*.119,-.243,-1.98-j*3.06),(.043,.122,3.02),'Shear')
    # All carriers are freely standing in world space, with actual steel inserts and torn edges.
    for i,(x,y,z,width,theta) in enumerate([(-.98,-2.157,-2.394,3.634,-1.24),(.45,-2.841,-3.85,3.4,.49),
         (-1.122,-2.544,-6.33,3.105,.846),(1.226,-2.318,-7.244,3.773,-1.21),(.112,-2.26,-9.54,2.87,-.378),
         (-1.776,-1.9,-11.46,3.91,.274),(.18,-2.877,-5.016,2.876,-.168)]):
        pivot=V(x,y,z);axis=V(cos(theta),u(-.29,.29),sin(theta)).normalized();up=axis.cross(Y).normalized()
        a=pivot-axis*width*.5;b=pivot+axis*width*.5
        mat='Shear' if i%2==0 else 'Powder'
        ob.bar(a,b,.276,.34,mat)
        ob.bar(a+up*.151,b+up*.151,.123,.409,'Powder')
        ob.bar(a-up*.077-Y*.205,b-up*.077-Y*.205,.08,.057,'Steel')
        for j in range(24):
            u0=u(-.53,.53)
            stone=pivot+axis*width*u0+up*u(.104,.227)+Y*u(-.17,.156)
            ob.box(stone,(u(.081,.202),u(.06,.217),u(.065,.113)),rand.choice(['Shear','Powder','Slate']),(u(-.44,.44),-theta+u(-.266,.266),u(-.26,.26)))
        for edge,sign in [(a,-1),(b,1)]:
            for k in range(8):
                start=edge+Y*u(-.133,.133)+up*u(-.14,.14)
                mid=start+axis*sign*u(.119,.45)-Z*u(.011,.068)
                ob.rod(start,mid,.0163,'Steel',6)
                ob.rod(mid,mid+V(u(-.115,.155),-.076,u(-.18,-.048)),.016,'Steel',6)
            for m in range(3):
                top=V(u(-1.28,1.39),u(-.011,.78),u(.039,.79));q=edge+V(u(-.14,.14),-.098,u(-.182,.168))
                a1=q.lerp(top,.63)+V(u(-.094,.079),u(-.212,-.058),-.043)
                ob.rod(q,a1,.00769,'Line',6);ob.rod(a1,top,.006,'Line',6)
    ob.finish();r['crossbeams']=7
    from elevate import mist
    mist(sc,'Pool of air',(-4.73,-2.66,-4.68),(9.31,1.341,9.703),.035,.025,'91b8c2')
    mist(sc,'Downdraft',(3.95,-1.63,-8.164),(1.55,1.341,3.703),.056,.037,'91b8c2',(2518,2566,(.13,.4,-1.92)))
    A.mat('Harbor','273a45',.469,.55,other='0e161f',grain=(1.,2.,5.))
    A.mat('Somber','1b2b36',.442,.345,em=.079)
    A.mat('Lamps','91b7c4',.599,.23,em=.81)
    B=A.Batch(sc.collection,'Down street  /  setback')
    for i,x in enumerate([18.48,24.074,30.985]):
        y=3.92+i*1.092;z=-3.166+2.66*i
        B.box((x,y,z-9.9),(5.09,5.16,19.95),'Harbor')
        for face in (-1,1):
            for a in range(19):
                xx=-2.276+a*.252
                pillar=V(x+xx,y-2.605,z-10.) if face>0 else V(x-2.566,y+xx,z-10.)
                B.box(pillar,(.035,.047,20.),'Slate')
                for b in range(16):
                    pt=pillar+(V(.114,0.,0.) if face>0 else V(0.,.12,0.))
                    pt.z=z-b*.918-.492
                    B.box(pt,(.203,.018,.668) if face>0 else (.075,.214,.656),'Somber' if u(0.,1.)>.037 else 'Lamps')
        for b in range(23):B.box((x,y,z-b*.918),(5.21,5.253,.055),'Slate')
        for j in range(5):
            B.box((x+u(-1.75,1.65),y+u(-1.73,1.72),z+.346),(.553,1.411,.591),'Powder')
    B.finish()
    area(sc,'Cornice return',(-1.928,-4.31,4.293),(.155,-.18,-.352),(4.33,3.61),421.,(.776,.878,1.))
    area(sc,'Stone edge',(-4.19,-6.51,-5.),(.683,-2.3,-5.),(2.31,4.33),565.,(.906,.889,.801))
def apply(scene,ctx):
    k=ctx['take'];first=ctx['start'];last=ctx['end']
    if k not in ('Catch','Tether'):return {}
    r={'actors':[],'preserved':[],'marks':{}}
    store={}
    def bank(o):
        if o not in store:store[o]=Tracks(o,first,last,{first})
        return store[o]
    cast=find_cast(scene,bank,r);o=scene.camera
    if k=='Catch':stair(scene,r)
    else:cargo(scene,r)
    for f in range(first,last+1):
        c=Camera(o,bank(o),bank(o.data),f)
        if not c.usable:raise RuntimeError(('camera',k))
        if k=='Catch':
            s=cast[0].pose(f);q=c.q
            d=(c.p-s.skull()).length
            a=ease(f,1155,1158);w=ease(f,1157,1163)
            x,y,phi=rail(f,[(1151,62,115,95),(1154,95,75,88),(1157,105,104,68),(1160,107,111,64),(1163,123,123,66),(1167,104,101,65)])
            goal=c.p+q@V((x-240+c.sx*480)*(d-.021)*c.width/(480*c.l),(100.-y+c.sy*480)*(d-.021)*c.width/(480*c.l),-.936*d)
            sh=s.at('UpperArm.R')
            s.ik(-1,False,goal,sh+q@V(-.349,-.108+.088*w,.216),a,rebuild=True,keep_tip=True)
            s.wrist(-1,q@V(.254,.917,.132),q@V(.593,-.682,-.213),.041*a)
            s.fingers(-1,(.247,.044,.149,.219,.229),11.38,w)
            s.rotate('Head',s.rot('Head')@R(3.,12.72,-16.),.677*w)
            s.ik(1,False,s.at('UpperArm.L')+q@V(.381,-.441,-.36),s.at('UpperArm.L')+q@V(.35,-.181,-.11),a,rebuild=True)
            drift=beat(f,1155,1157,1158,1162)
            follow=V(.554*drift,-.008*drift,.077*drift)
            s.move(follow);s.write()
            c.write(p=c.p+follow,l=c.l*(1.+.013*w))
            focus(c,d-.215+.126*a,1.453)
            if f in (1151,1157,1163):r['marks'][f]=[list(c.uv(s.at(pt))) for pt in ('Head','Hand.R','Forearm.R')]
        else:
            h=cast[1].pose(f);t=ease(f,2518,2566)
            target=h.skull()
            # The subject stays inside the shattered opening, not behind the upper matte.
            c.aim(target,V(-.204,.895,-.636),27.29+.67*t,29.1+1.*t,529.-3.*t,16.+29.*t,-.76+.35*t)
            focus(c,26.63,10.)
    r['keys']=sum(b.commit() for b in store.values())
    scene.frame_set(first);return r
