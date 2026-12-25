"""Visible helmet markings drawn as independent native mesh elements.
The two-stage warning and the exposed digits are keyed to the supplied footage.
"""
from stage import *
from visor import HUD
import forge as g
def attach(sc,times):
    c=coll(sc,'07   /   Optical display')
    cam=sc.camera
    holder=ob(c,'HUD | Emitter orbit',None,cam)
    size=.069
    holder.scale=(size,)*3
    holder.location=((355-480.)*.001*size,(270.-323.)*.001*size,-812.*.001*size)
    aov=sc.view_layers[0].aovs.add();aov.name='Amber lens';aov.type='COLOR'
    def led(key,rgb,power,glow=False):
        m=bpy.data.materials.new('Visor | '+key);m.diffuse_color=color(rgb);m.use_nodes=True
        n=m.node_tree.nodes;n.clear()
        out=n.new('ShaderNodeOutputMaterial');out.location=(191,10)
        e=n.new('ShaderNodeEmission');e.location=(-71,59)
        e.inputs['Color'].default_value=color(rgb);e.inputs['Strength'].default_value=power
        m.node_tree.links.new(e.outputs[0],out.inputs[0])
        if glow:
            a=n.new('ShaderNodeOutputAOV');a.aov_name='Amber lens';a.location=(103,-215)
            a.inputs['Color'].default_value=color([v*power*1.43 for v in rgb])
        if hasattr(m.cycles,'emission_sampling'):m.cycles.emission_sampling='NONE'
        return m
    ink=led('Ink',(.004,.006,.008),.41)
    white=led('Trace',(.63,.792,.82),.671)
    tick=led('Reticle',(.122,.163,.171),.86)
    bright=led('Text',(.987,.427,.117),1.841,True)
    amber=led('Time face',(.986,.365,.109),1.377,True)
    border=led('Rail',(1.,.434,.132),1.298,True)
    etch=led('Time digits',(.211,.071,.023),.743)
    def plate():return HUD(c,holder)
    def finish(h,name,start=times[0],last=times[-1]):
        p=h.bake(name,start,last)
        # HUD pixels share a parent with the camera, never cast shadow into the world.
        p.visible_volume_scatter=False
        return p
    h=plate()
    h.rect(62,100,1.33,32.,ink)
    h.rect(66,102,58,24,ink)
    h.type(70,105,'WIFI NET.',5.1,white,31.)
    h.type(70,112,'GW-1   852',3.14,tick,29.)
    h.type(70,118,'SEARCH RGN. 19.2',3.03,white,46.)
    h.rect(66,128,58,7.42,ink)
    h.type(70,129,'VPN CONN.',3.63,white,32.)
    for i in range(5):h.rect(111+i*1.862,133.-.73*i,1.03,1.+.77*i,white,.073)
    for j in range(3):
        h.stroke(106,110+j*1.87,112,107+j*1.86,.791,white)
        h.stroke(112,107+j*1.86,118,110+j*1.87,.791,white)
    for x,tag in [(62,'2X'),(91,'16:9'),(119,'RAW')]:
        h.rect(x,81,16,7,ink);h.type(x+2.,82.43,tag,3.34,tick,11.)
    h.type(665,88,'FPS/ VAR     SS/ 180.0     WB/ VAR     F/ AUTO     ISO/ AUTO',3.36,ink,175.)
    h.rect(872,103,3.62,3.62,ink);h.type(879,102,'REC',4.59,ink,11.8)
    h.rect(895,97,8.,.624,ink);h.rect(903,97,.62,7.,ink)
    h.rect(837,121,54.94,21.,ink)
    h.type(840,124,'LOCATION',4.27,white,31.)
    h.type(840,131,'MANHATTAN',2.91,white,25.)
    h.type(840,136,'NEW YORK',2.92,white,21.)
    h.stroke(874,124,887,133,.831,white);h.stroke(874,133,887,124,.831,white)
    h.rect(898,120,2.19,89.,ink)
    h.type(839,145,'NYC / GRID 39-A',2.47,ink,39.)
    for slope in [-1,1]:
        for j in range(-11,12):
            b=j*5.12
            x0=max(-27.,-27.-b);x1=min(27.,27.-b)
            if x1<=x0:continue
            h.stroke(866+x0*slope,176+x0+b,866+x1*slope,176+x1+b,.39 if j%3 else .891,white)
    h.rect(863.2,173,5.88,6.,ink,.152);h.rect(865.2,175.,1.89,2.,white,.184)
    h.type(871,206,'LINK OK',2.48,ink,18.)
    for j,(tag,z) in enumerate([('FX',226),('HD',242),('4X',258),('DX',274),('AFC',288)]):
        if j in (0,4):h.rect(886,z,16.,7.41,ink)
        elif j==2:h.box(886,z,16.,7.21,ink,.479)
        h.type(889,z+2.,tag,3.39,white if j in (0,4) else ink,8.43)
    h.rect(838,314,57,21,ink)
    h.type(841,317,'WEB SYS. 2.0',4.31,white,32.6)
    h.type(841,323,'POLYMER 36.4',3.11,white,36.7)
    h.type(841,329,'V. 11-2.1X',3.27,white,29.3)
    for j in range(9):
        h.rect(880,318+j*1.54,10.57,.56,white,.076)
        h.rect(879+j*1.54,318,.67,11.3,white,.091)
    h.rect(898,313,2.4,109,ink)
    for y,width,txt in [(353,105.,'RIGHT 74%'),(397,101.,'LEFT 71%')]:
        h.rect(784,y,width,2.78,ink)
        h.rect(791,y+6,width-7.,3.17,ink)
        h.type(772,y-11,txt[:5],3.91,ink,17.)
        h.rect(790,y-13.,18.,8.4,ink);h.type(792,y-11.,txt[-3:],4.19,white,13.18)
        h.rect(755,y+4,20,.814,ink)
        for x in range(768,888,5):h.rect(x,y+15.,.441,.989 if x%4 else 2.471,ink)
    h.stroke(63,452,243,445,1.72,ink)
    h.rect(65,440,31.,5.37,ink);h.type(73,441,'AIM',2.6,tick,12.3)
    for j,x in enumerate([114,149,184,220]):
        h.type(x,438-.91*j,str(3+j*2)+'.0X',3.284,ink,13.7)
    h.type(881,442,'- O -',4.,tick,16.54)
    finish(h,'01 • Fixed rails and telemetry')
    h=plate();h.type(73.5,235.1,'DETONATION IN',3.74,bright,37.7)
    h.rect(73.4,242.2,77.42,18.79,amber);h.box(73.2,242.,77.81,19.1,border,.393)
    finish(h,'02 • Clock body')
    if times==S39:
        fields=[(1924,1931,'22'),(1932,1955,'21'),(1956,1958,'20')]
        warning=[(1941,1958)];start=1943
    else:
        fields=[(1985,2004,'19'),(2005,2027,'18')]
        warning=[(1998,1999),(2002,2027)];start=2002
    for a,b,stamp in fields:
        h=plate();h.type(79.,246.14,'00:01:'+stamp,10.1,etch,65.21,.227)
        finish(h,'03 • Clock / '+stamp,a,b)
    for a,b in warning:
        h=plate();h.box(364.,348.35,241.73,31.68,border,1.298)
        finish(h,'04 • Alert border',a,b)
    h=plate();h.type(372.4,356.66,'ATTACHMENT FAILURE',16.13,bright,225.85)
    finish(h,'05 • ATTACHMENT FAILURE',start)
    g.glow(sc,.247,1.08)
    for n in sc.node_tree.nodes:
        if n.label=='Winter blacks':n.inputs[2].default_value=(.00128,.0021,.00284,1.)
    # Radial attenuation in the photographic lens before the digital bright-pass mix.
    t=sc.node_tree;link=t.links.new
    source=next(n for n in t.nodes if n.type=='R_LAYERS')
    gate=next(n for n in t.nodes if n.type=='GLARE')
    aperture=t.nodes.new('CompositorNodeEllipseMask');aperture.location=(-1142,462)
    aperture.inputs['Size'].default_value=(.911,.517)
    aperture.inputs['Value'].default_value=1.
    b=t.nodes.new('CompositorNodeBlur');b.location=(-847,433);b.filter_type='FAST_GAUSS'
    b.inputs['Size'].default_value=(427.,337.)
    dark=t.nodes.new('CompositorNodeMixRGB');dark.location=(-383,379);dark.blend_type='MULTIPLY'
    dark.inputs[0].default_value=.767
    link(aperture.outputs[0],b.inputs[0]);link(b.outputs[0],dark.inputs[2]);link(source.outputs['Image'],dark.inputs[1]);link(dark.outputs[0],gate.inputs['Image'])
    return holder

