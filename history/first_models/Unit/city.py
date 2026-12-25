"""Procedure-built skyline, window grids and illuminated low cloud. No image datablocks."""
from atelier import *
from dress import axis,locate,k
from math import tan,cos,sin,radians
def light(col,n,type,loc,watts,rgb,size=.26,aim=None):
    d=bpy.data.lights.new(n,type);d.energy=watts;d.color=rgb;ob=obj(n,d,col,loc)
    if type=='SUN':d.angle=radians(size)
    elif type=='AREA':
        if isinstance(size,tuple):d.size,d.size_y=size;d.shape='RECTANGLE'
        else:d.size=size;d.shape='DISK'
    else:d.shadow_soft_size=size
    if aim:ob.rotation_euler=(Vector(aim)-ob.location).to_track_quat('-Z','Y').to_euler()
    return ob
def base_world(s,power=.357,direct=1.261,storm=False):
    s.world.use_nodes=True;t=s.world.node_tree;t.nodes.clear()
    coord=node(t,'TexCoord',-1425,80).outputs['Generated'];vec=node(t,'SeparateXYZ',-1190,526,{0:coord})
    z=op(t,'ADD',-821,648,op(t,'MULTIPLY',-1004,627,vec.outputs['Z'],-1.68),.47)
    large=node(t,'VectorMath',-1187,78);large.operation='MULTIPLY';large.inputs[1].default_value=(1.56,1.46,4.71);t.links.new(coord,large.inputs[0])
    fog=tex(t,-917,116,large.outputs[0],1.38,9,.63)
    cloud=tex(t,-917,-177,large.outputs[0],5.136,8,.571)
    cumul=mix(t,'MIX',-731,53,.39,fog,cloud)
    air=ramp(t,-496,428,[(.026,(.183,.29,.427)),(.371,(.316,.52,.729)),(.451,(1.19,1.48,1.461)),
          (.476,(1.741,1.844,1.626)),(.544,(1.296,1.516,1.498)),(.613,(.843,1.247,1.381)),
          (.774,(.521,.911,1.064)),(.931,(.317,.586,.76))],z,'EASE')
    curve=ramp(t,-382,152,[(.277,(.132,.197,.233)),(.39,(.318,.473,.48)),(.482,(.713,.816,.831)),
         (.531,(1.169,1.067,.989)),(.637,(1.571,1.328,1.092)),(.777,(1.81,1.658,1.384))],cumul,'EASE')
    if storm:
        large.inputs[1].default_value=(2.96,2.87,11.43)
        air=ramp(t,-417,792,[(.16,(.16,.225,.276)),(.284,(.213,.296,.354)),(.39,(.489,.617,.669)),(.448,(1.217,1.428,1.411)),(.483,(2.241,2.39,1.97)),(.553,(1.568,1.872,1.814)),(.669,(.831,1.084,1.126)),(.811,(.51,.726,.868)),(.931,(.368,.607,.763))],z,'EASE')
        curve=ramp(t,-376,-498,[(.26,(.149,.177,.226)),(.367,(.294,.384,.444)),(.437,(.413,.57,.663)),(.497,(1.053,1.174,1.206)),(.556,(1.823,1.796,1.616)),(.619,(2.847,2.72,2.34)),(.73,(3.212,3.07,2.846))],cumul,'EASE')
    color=mix(t,'MULTIPLY',-97,372,.941,air,curve)
    path=node(t,'LightPath',-228,-184)
    pow1=op(t,'ADD',193,-13,op(t,'MULTIPLY',-12,-78,path.outputs['Is Camera Ray'],direct-power),power)
    bg=node(t,'Background',328,319,{0:color,1:pow1})
    out=t.nodes.new('ShaderNodeOutputWorld');out.location=(675,318);t.links.new(bg.outputs[0],out.inputs[0])
def skyline_mat(name,pitch,contrast=1.):
    m,t,out=ntmat(name);m.diffuse_color=(.24,.396,.473,1)
    geo=node(t,'NewGeometry',-1586,310)
    sep=node(t,'SeparateXYZ',-1390,336,{0:geo.outputs['Position']})
    plane=op(t,'ADD',-1138,402,sep.outputs[0],sep.outputs[1])
    def bands(v,f,y,hi):
        v=op(t,'MULTIPLY',-922,y,v,f)
        fract=op(t,'FRACT',-722,y,v)
        return op(t,'LESS_THAN',-522,y,fract,hi)
    mask=op(t,'MULTIPLY',-236,463,bands(plane,1.57/pitch,551,.681),bands(sep.outputs['Z'],1./pitch,389,.636))
    brick=node(t,'SeparateXYZ',-1306,-164,{0:geo.outputs['True Normal']})
    dot=op(t,'ADD',-865,-312,op(t,'MULTIPLY',-1064,-123,brick.outputs[0],.163),op(t,'MULTIPLY',-1064,-386,brick.outputs[1],-.186))
    dot=op(t,'ADD',-692,-318,dot,op(t,'MULTIPLY',-893,-523,brick.outputs[2],.283))
    wear=tex(t,-1012,44,geo.outputs['Position'],2.86/pitch,4,.733)
    glitter=ramp(t,-746,61,[(.22,.36),(.4,.84),(.59,1.198),(.655,1.468),(.724,3.)],wear)
    base=node(t,'VertexColor',-621,-528);base.layer_name='Bank'
    mult1=op(t,'SUBTRACT',-21,131,op(t,'ADD',-268,-45,op(t,'ADD',-494,-34,.716,dot),op(t,'MULTIPLY',-470,133,glitter,.37)),op(t,'MULTIPLY',-238,313,mask,.578*contrast))
    spectral=mix(t,'MULTIPLY',174,154,1.,base.outputs[0],mult1)
    finish(t,out,node(t,'Emission',426,212,{0:spectral,1:.911}))
    m.cycles.emission_sampling='NONE'
    return m
def district(c,view,name='Hudson',levels=None,x0=-226,x1=726,energy=1.,phase=0.,street=False):
    # span: nominal screen level, jitter, horizontal spacing, axial distance, aerial attenuation
    if levels is None:levels=[(82,7,1.71,331.,.81),(96,11,2.9,238.,.731),(108,14,4.15,161.,.56),(128,21,6.51,103.,.43),(159,33,10.22,77.,.21),(209,29,15.67,57.,.136)]
    F=view['lens']*480/36.
    swatches=[(.304,.41,.53),(.387,.496,.574),(.381,.486,.531),(.376,.391,.371),(.548,.577,.582),(.247,.326,.424),
              (.314,.352,.371),(.719,.642,.596),(.611,.417,.306),(.393,.323,.286),(.619,.726,.754),(.309,.538,.686),(.123,.198,.281)]
    for k2,(y0,dev,step,d,atten) in enumerate(levels):
        b=Batch(name+'   /   %02d'%k2,c)
        tints=[]
        pitch=max(.044,(step*d/F)*(.066 if street else .118))
        m=skyline_mat(name+'   /   facade %02d'%k2,pitch,1.-.233*atten)
        for row in range(3):
            x=x0+U(-9.,11.)
            while x<x1:
                start=len(b.v)
                depth=d*(1.+row*.108)+U(-.031,.081)*d
                span=step*U(.48,1.327)
                width=span*depth/F
                top=y0+U(-dev,dev)+dev*(1-row)*.55
                if R()<.058:top-=span*U(.721,3.021)
                pos=locate(view,x,top,depth);h=(width*12.+depth*.166)
                w2=width*U(.741,1.327)
                p=Vector((pos[0],pos[1],pos[2]-h*.5))
                typ=C(swatches)
                shift=U(.65,1.33)
                rgb=tuple((v*shift*(1.-atten)+w*atten)*energy for v,w in zip(typ,(.683,.839,.916)))
                if street:
                    fac=U(.33,1.15)
                    az=int(x*.021)%12
                    if az in [4,5,6] and R()<.74:
                        rgb=C([(.197,.168,.16),(.172,.116,.089),(.178,.247,.276),(.096,.166,.161),(.151,.239,.278)])
                    haze=atten*.763
                    rgb=tuple((v*fac*(1.-haze)+w*haze)*energy for v,w in zip(rgb,(.361,.58,.746)))
                    if R()<.087:rgb=tuple(q*1.978 for q in rgb)
                b.box(p,(width,w2,h),m)
                if R()<.517:
                    b.box(pos+Vector((0.,0.,width*.174)),(width*.712,w2*.669,width*.386),m)
                if R()<.174:
                    b.pole(pos,pos+Vector((0,0,width*U(.643,1.683))),.017*width,.005*width,m,6)
                if step>4.15:
                    b.box(pos,(width*1.025,w2*1.029,.064*width),m)
                    for q in range(I(2,4)):
                        box=pos+Vector((U(-.34,.34)*width,U(-.371,.32)*w2,.055*width))
                        b.box(box,(width*U(.141,.317),w2*U(.162,.239),width*.127),m)
                    if R()<.418:b.pole(pos+Vector((width*.223,0.,.04)),pos+Vector((width*.223,0.,.543*width)),.142*width,.158*width,m,7)
                tints.extend([rgba(rgb)]*(len(b.v)-start))
                x+=span*U(.962,1.393)
        o=b.finish();att=o.data.color_attributes.new(name='Bank',type='FLOAT_COLOR',domain='POINT')
        import numpy as np
        att.data.foreach_set('color',np.asarray(tints,dtype='f').ravel())
        o.visible_diffuse=False;o.visible_shadow=False;o.visible_transmission=False
def wind(c,label,point,dims,shade,density,angle=.0,glow=.0,scale=3.2,anisotropy=.24):
    m,t,out=ntmat(label+'   /   density')
    pos=node(t,'TexCoord',-1196,333).outputs['Generated']
    rel=node(t,'VectorMath',-968,393,{0:pos,1:(.5,.5,.5)});rel.operation='DISTANCE'
    field=ramp(t,-678,482,[(0.,1.03),(.21,.73),(.337,.461),(.49,0.)],rel.outputs['Value'],'EASE')
    large=tex(t,-1005,-14,pos,scale,7,.68)
    mask=ramp(t,-715,2,[(.224,.0),(.395,.013),(.491,.33),(.583,1.566),(.728,3.042)],large,'EASE')
    mult=op(t,'MULTIPLY',-369,256,field,mask)
    factor=op(t,'MULTIPLY',-177,338,mult,density)
    signal=op(t,'MULTIPLY',-177,138,mult,glow)
    vol=node(t,'VolumePrincipled',196,186,{'Density':factor,'Color':rgba(shade),'Anisotropy':anisotropy,
        'Emission Strength':signal,'Emission Color':rgba(shade)})
    t.links.new(vol.outputs[0],out.inputs['Volume'])
    cube=Batch(label,c);cube.box((0,0,0),dims,m)
    o=cube.finish();o.location=point;o.rotation_euler=(.0,angle,.0);o.display_type='WIRE';o.hide_select=True
    return o

