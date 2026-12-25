"""Short overhead broken slab, hanging cut rebar and a cold side light."""
from motion import *
from quarry import stone,Scree
def build(sc):
    c=col(sc,'02   /   Broken overhead bay')
    q=VIEWS[3143];rng=np.random.default_rng(66)
    mats=[stone('Bay | '+tag,c,tone) for tag,tone in [
          ('Smoked concrete',(.041,.056,.069)),('Flake',(.084,.092,.089)),('Oxidation',(.065,.062,.056)),('Spalling',(.026,.029,.031))]]
    blocks=Scree(mats,rng)
    for x,y,w,h,d,roll,i in [
       (752,139,208,115,4.6,12.,1),(909,159,74,329,4.541,34.,2),(735,64,214,37,4.323,12.,0),
       (865,227,178,43,4.317,36.,3),(714,209,166,24,4.42,7.,0),(158,110,419,56,4.38,23.,0),
       (72,148,327,31,4.32,18.,1),(226,82,24,297,4.44,-17.,3)]:
        blocks.block(q.p(x,y,d),np.array([w,.47*h,h])*d/F,(rng.uniform(-14,14),roll,rng.uniform(-9.,9.)),i,.141,4)
    for j in range(61):
        x=rng.uniform(-167.,1156.);y=rng.uniform(-67.,361.);d=rng.uniform(4.67,4.96)
        blocks.block(q.p(x,y,d),rng.uniform(.069,.186,3),rng.uniform(-47,49,3),int(rng.integers(0,4)),.157,3)
    for i in range(7):
        blocks.block(q.p(i*193-56,153,5.2),(.34,.126,.721),(0.,0.,0.),0,.12,2)
    cube=blocks.build('Bay | Fracture surfaces',c)
    steel=g.material('Bay | Cut steel',(.021,.027,.029),.587,.567,.91,.00045,886.)
    dark=g.material('Bay | Rubber tie',(.019,.019,.016),.19,.61,.56,.00031,637.)
    wires=g.Forge()
    for j in range(31):
        anchor=rng.choice([714,789,811,923,937])
        x,y=float(anchor+rng.uniform(-30,19)),rng.uniform(71,229)
        d=rng.uniform(4.19,4.36);rot=rng.uniform(12,32) if anchor==714 else rng.uniform(65,105)
        span=rng.uniform(37,141)
        z=math.sin(deg(rot));u=math.cos(deg(rot))
        for k in range(14):
            t=k/13.
            arc=t*span
            p=q.p(x+u*arc+5.1*math.sin(3.18*t+j),y+z*arc+2.3*math.cos(t*4.+j),d+.043*t)*1000.
            if k:wires.pin(prev,p,1.68 if j%4==0 else .984,steel if j%6 else dark,8)
            prev=p
    for j in range(6):
        p=q.p(636+j*4,52+j*9,4.251+j*.006)*1000.
        t=q.p(768+j*3,101+j*10,4.219+j*.006)*1000.
        wires.pin(p,t,1.27,steel,9)
    rods=wires.bake('Bay | Broken reinforcement and tails',c,width=0.,recalc=False)
    return [cube,rods]
def lights(sc):
    c=col(sc,'03   /   Light • reflected sky')
    g.world(sc,(.039,.055,.069),.049)
    # Meter-based adaptation of the Giant portrait key, reduced for the film's shaded side.
    def p(x,y,d):
        return V(((x-466)/250.*UNIT,B+(195.-d)/250.*UNIT,(155.-y)/250.*UNIT))
    for j,(tag,pt,energy,size,rgb) in enumerate([
      ('Distant haze',(1178,-321,615),16.1,.63,(.881,.978,1.)),('Stone fill',(-253,312,676),2.36,.934,(.497,.773,.898)),
      ('Window line',(1382,-137,-411),28.7,.58,(.697,.913,.991)),('Shoulder edge',(91,-341,-572),4.81,.541,(.481,.713,.861)),
      ('Iris card',(782,129,1026),.769,.058,(.851,.97,.991)),('Jaw bounce',(483,746,641),.614,.556,(.49,.754,.783)),
      ('Dental wash',(539,366,858),.533,.245,(.815,.973,.989))]):
        lamp=g.area('Sky | '+tag,c,p(*pt),p(481,211,176),energy*(.147 if j not in (2,4,6) else (.027 if j==2 else .539)),size,rgb)
        if j==4:lamp.visible_diffuse=False
        if j in (1,5):lamp.visible_glossy=False
    g.area('Bay | Through spill',c,(.632,3.662,.477),(.22,4.57,.041),1.61,.61,(.476,.679,.819))
def register(sc,actor,walls):
    handle=finish.slider(col(sc,'04   /   Finish • single-view calibration'))
    face=[o for o in actor if not any(t in o.name for t in ('Pectoral','Nape','Silk','Groom'))]
    shoulders=[o for o in actor if any(t in o.name for t in ('Pectoral','Nape','Silk'))]
    # Coverage is UV-frozen on the geometry at each named pose. The shader uses camera rays only.
    face_refs=[
      (3134,SRC/'Face3134.png',(189,69,741,470),[(3132,.969),(3134,.988),(3137,.91),(3140,.354),(3143,.0),(3187,.0)],1.),
      (3143,SRC/'Face3143.png',(136,69,724,470),[(3132,.0),(3135,.0),(3138,.487),(3143,.99),(3148,.931),(3152,.856),(3158,.814),(3161,.85),(3167,.0),(3187,.0)],1.),
      (3169,SRC/'Face3169.png',(154,69,750,470),[(3132,.0),(3160,.0),(3164,.527),(3169,.98),(3172,.931),(3175,.719),(3178,.0),(3187,.0)],1.),
      (3186,SRC/'Face3186.png',(187,69,767,470),[(3132,.0),(3175,.0),(3177,.424),(3179,.803),(3183,.921),(3186,.99),(3187,.967)],1.)]
    finish.calibrate(sc,face,face_refs,handle,'Face')
    torso=finish.calibrate(sc,shoulders,[(3143,SRC/'Strands3143.png',(0,69,960,470),.958,1.)],handle,'Harness')
    for m in torso:
        t=m.node_tree
        for n in t.nodes:
            if n.type=='TEX_IMAGE' and n.image and 'Harness /' in n.image.name:n.extension='EXTEND'
        core=next(n for n in t.nodes if n.type=='MIX_SHADER' and n.label=='Study / calibrated')
        socket=core.inputs[1].links[0].from_socket
        fade=t.nodes.new('ShaderNodeMixShader');fade.location=(core.location.x-243,core.location.y+311)
        shade=t.nodes.new('ShaderNodeBsdfDiffuse');shade.location=(core.location.x-472,core.location.y+362)
        shade.inputs[0].default_value=(.007,.014,.013,1.)
        fade.inputs[0].default_value=.836
        t.links.new(socket,fade.inputs[1]);t.links.new(shade.outputs[0],fade.inputs[2]);t.links.new(fade.outputs[0],core.inputs[1])
    finish.calibrate(sc,walls,[(3143,SRC/'Overhead3143.png',(0,69,960,321),.946,.99)],handle,'Rafters')
    return handle
