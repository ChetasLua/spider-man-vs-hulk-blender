"""Stepped limestone curtain wall with recessed upper sashes, profiled jambs and sheared slab edges."""
from atelier import *
from math import sqrt
class Kit:
    def __init__(self):
        self.light=self.block('Silver oyster',(.436,.421,.356),.613)
        self.mid=self.block('Limestone',(.247,.253,.242),.793)
        self.dark=self.block('Weathered limestone',(.107,.119,.111),.915)
        self.concrete=substance('Structural frames',(.219,.213,.187),.763,.0,1.22,.017,.892)
        self.lightconcrete=substance('Fractured lintel',(.365,.342,.297),.814,.0,1.82,.011,.649)
        self.basalt=substance('Aggregate',(.088,.094,.104),.771,.0,1.76,.036,.886)
        self.clay=substance('Brick fill',(.236,.11,.071),.782,.0,1.68,.019,.734)
        self.duct=solid('Scoring   /   reveal',(.019,.024,.027),.76)
        self.silver=solid('Extruded aluminium',(.263,.318,.346),.378,.843)
        self.white=solid('White anodised trim',(.531,.562,.581),.353,.611)
        self.steel=solid('Rolled steel',(.068,.073,.073),.417,.772)
        self.blind=solid('Canvas   /   blinds',(.265,.252,.211),.784)
        self.iron=solid('Pitted rebar',(.061,.036,.024),.613,.517)
        self.black=solid('Hall   /   shadow',(.0076,.011,.0116),.691)
        self.glass=[solid('Thermal glazing  %02d'%i,m,.151+i*.009,.551) for i,m in enumerate([
            (.007,.017,.026),(.011,.033,.047),(.021,.046,.059),(.023,.038,.046),(.061,.097,.106),(.079,.119,.146)])]
        self.ice=solid('Specular fracture',(.141,.234,.31),.107,.851)
        self.lightglass=[glow('Occupied   /   %02d'%j,m,p) for j,(m,p) in enumerate([
            ((1.,.655,.376),1.21),((.452,.611,.762),1.03),((.951,.409,.213),1.27),((.316,.705,.988),.828)])]
        self.void=solid('Behind wall',(.011,.014,.015),.892)
        self.grains=[self.concrete,self.lightconcrete,self.basalt,self.mid,self.dark]
    def block(self,title,rgb,dirt=.73):
        mat,t,out=ntmat('Ashlar   /   '+title);mat.diffuse_color=rgba(rgb)
        p=node(t,'NewGeometry',-1766,126).outputs['Position']
        co=node(t,'SeparateXYZ',-1542,437,{0:p})
        flow=node(t,'VectorMath',-1490,44)
        flow.operation='MULTIPLY';flow.inputs[1].default_value=(7.4,7.4,.655);t.links.new(p,flow.inputs[0])
        drips=tex(t,-1269,116,flow.outputs[0],1.417,5,.653)
        courses=op(t,'FRACT',-1073,638,op(t,'MULTIPLY',-1267,638,co.outputs['Z'],1./.844))
        streak=ramp(t,-804,605,[(0.,.514),(.136,.276),(.337,.116),(.681,.087),(.956,.169),(.99,.261)],courses,'EASE')
        stain=ramp(t,-926,87,[(.291,.923),(.417,.517),(.52,.014),(.651,0.)],drips)
        leak=op(t,'MULTIPLY',-578,288,streak,stain)
        macro=tex(t,-1263,-180,p,2.71,7,.76)
        stone=tex(t,-1272,-461,p,61.,6,.72)
        inset=tex(t,-1252,-784,p,203.,3,.68)
        layer=mix(t,'MIX',-932,-162,.452,macro,stone)
        combined=op(t,'SUBTRACT',-408,112,layer,op(t,'MULTIPLY',-572,-82,leak,.65))
        mortar=ramp(t,-158,281,[(.02,mult(rgb,.061)),(.274,mult(rgb,1.-dirt)),(.41,mult(rgb,.563)),(.532,mult(rgb,.982)),(.694,mult(rgb,1.43)),(.771,mult(rgb,1.66))],combined,'EASE')
        foot=node(t,'Bump',-761,-369,{'Height':macro,'Distance':.026,'Strength':.31})
        pores=node(t,'Bump',-358,-321,{'Height':stone,'Distance':.0097,'Strength':.548,'Normal':foot.outputs[0]})
        chisel=node(t,'Bump',-21,-313,{'Height':inset,'Distance':.00261,'Strength':.44,'Normal':pores.outputs[0]})
        finish(t,out,node(t,'BsdfPrincipled',311,168,{'Base Color':mortar,'Normal':chisel.outputs[0],'Specular IOR Level':.261,'Roughness':.716}))
        return mat
def facade(c,kit,title,rows,cols,offset=(0,0,0),angle=0.,broken=None,dim=False,detailed=False,riser=3.52,span=2.716,shafts=(),trim=True):
    """+Y is the interior. A floor is at each integral world rise and the first sill is +.69m."""
    k=kit
    stone=Batch(title+'   /   panels',c,.0054 if detailed else 0.)
    backing=Batch(title+'   /   grouting',c)
    glass=Batch(title+'   /   glass',c)
    brass=Batch(title+'   /   window bars',c)
    ruin=Batch(title+'   /   shear faces',c)
    dims=[k.dark,k.mid,k.dark,k.mid,k.dark] if dim else [k.mid,k.light,k.mid,k.mid,k.light,k.mid]
    grout=k.duct if dim else k.dark
    for j in rows:
        foot=j*riser
        for h in cols:
            x=h*span
            if broken and broken(h,j):
                backing.box((x,5.248,foot+.5*riser),(span+.02,.34,riser+.04),k.black)
                backing.box((x,2.618,foot-.131),(span,5.143,.189),k.basalt)
                if R()<.37:
                    backing.box((x+U(-.941,.962),1.811,foot+1.67),(.16,.19,3.71),k.steel,(U(-.61,.31),U(-.23,.19),.15))
                for _ in range(24 if detailed else 8):
                    size=U(.086,.427)
                    ruin.chip((x+U(-.49,.49)*span,U(-.37,.51),foot+U(-.094,.15)),(size*1.34,size*1.56,size*.758),C(k.grains),(R(),R(),R()),I(5,7))
                for _ in range(6 if detailed else 2):
                    pt=Vector((x+U(-1.23,1.23),U(-.146,.173),foot-.079))
                    end=pt+Vector((U(-.387,.417),U(-1.32,-.41),U(-.786,.284)))
                    backing.pole(pt,end,U(.009,.023),.013,k.iron,6)
                continue
            no_window=h in shafts
            backing.box((x,.451,foot+riser*.5),(span+.002,.141,riser+.007),k.duct)
            if not no_window:
                half=.618;vp=2.29
                tint=C(k.glass[:4] if dim else k.glass)
                if R()<(.043 if dim else .023):tint=C(k.lightglass)
                glass.box((x,.211,foot+.673+.5*vp),(2.*half,.032,vp+.021),tint)
                if R()<.27:
                    drop=U(.08,.87);glass.box((x,.164,foot+.673+vp-drop*.5),(2*half,.022,drop),C([k.steel,k.blind,k.silver]))
                for sign in (-1,1):
                    brass.box((x+sign*(half-.024),.073,foot+.66+vp*.5),(.047,.236,vp),k.silver)
                    backing.box((x+sign*(half+.035),.142,foot+.68+vp*.5),(.063,.461,vp),k.dark)
                paint=C([k.white,k.silver,k.silver,k.silver])
                brass.box((x,.022,foot+.659),(half*2+.142,.381,.082),paint)
                for n in range(6):
                    z=foot+.694+vp*n/5.
                    brass.box((x,.077,z),(half*2,.103,.033 if n%5 else .056),paint)
                brass.box((x,.116,foot+.683+vp*.5),(.031,.081,vp),paint)
                if detailed:
                    for n in [1,4]:
                        brass.box((x,.046,foot+.631+vp*n/5.),(half*2,.087,.016),k.steel)
                    if R()<.13:
                        brass.box((x,-.189,foot+.761),(half*2,.579,.034),k.silver,(.571,0,0))
                for sign in (-1,1):
                    left=half*sign
                    w=.5*span-half
                    for n in range(4):
                        yr=U(-.015,.012)
                        u=foot+riser*(n+.5)*.25
                        stone.box((x+left+sign*w*.5,yr+.041,u),(w-.014,.277,riser*.25-.013),C(dims))
                for v,top in [(.33,.641),(3.252,.496)]:
                    stone.box((x,.041,foot+v),(2*half-.013,.276,top),C(dims))
                for side in (-1.,1.):
                    backing.box((x+side*(span*.25+half*.5),.244,foot+.5*riser),(span*.5-half,.181,riser),grout)
            else:
                for n in range(4):
                    for ii in [-1.,1.]:
                        stone.box((x+ii*span*.25,.045+U(-.013,.009),foot+riser*(n+.5)*.25),(span*.5-.014,.27,riser*.25-.011),C(dims))
                backing.box((x,.237,foot+.5*riser),(span,.162,riser),k.dark)
            if trim and (h%4==1 or h in shafts):
                x1=x+span*.5
                stone.box((x1,-.139,foot+.5*riser),(.276,.284,riser-.012),C(dims))
                brass.box((x1-.098,-.298,foot+.5*riser),(.066,.112,riser-.021),k.dark)
                brass.box((x1+.074,-.292,foot+.5*riser),(.079,.071,riser-.025),C(dims))
                if detailed:brass.box((x1,-.276,foot+.5*riser),(.026,.094,riser-.022),k.duct)
            if j%6==4:
                stone.box((x,-.094,foot+.158),(span+.006,.247,.166),C(dims))
                brass.box((x,-.19,foot+.291),(span+.006,.124,.048),k.dark)
    records=[]
    for g in [stone,brass,glass,backing,ruin]:
        o=g.finish()
        if not o:continue
        o.location=offset;o.rotation_euler.z=radians(angle);records.append(o)
    return records

