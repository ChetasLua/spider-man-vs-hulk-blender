"""Shots 42 to 44: torn wall instead of flying plates, rough billows, neutral stone."""
import bpy,random,math
from mathutils import Vector as V,Euler
from cc_kit import *
def apply(s,ctx):
    if ctx['take']!='Collapse' or s.get('CC'):return {}
    now=s.frame_current;out={'off':0};col=group(s,'CC / Collapse');rng=random.Random(43);u=rng.uniform
    names=lambda *k:[o for o in bpy.data.objects if any(x in o.name for x in k)]
    # 43: the loose plates and the glassy chips leave; two plates stay seated as the wall
    for o in names('limestone cassette'):
        n=int(o.name.split('cassette')[1].split('.')[0])
        if n in(10,11):
            s.frame_set(2067);loc,rot=o.location.copy(),o.rotation_euler.copy();loc.y+=.17
            for fc in (o.animation_data.action.fcurves if o.animation_data and o.animation_data.action else []):
                if fc.data_path in('location','rotation_euler'):fc.mute=True
            o.location=loc;o.rotation_euler=rot
        else:off(o,2067,2123)
        out['off']+=1
    for o in names('Spitting stone','43  •  Falling'):off(o,2067,2123)
    for o in names('torn facing plants','lattice of fractured'):off(o,2067,2123)
    for o in names('Rupture   /   20','Rupture   /   210','Rupture   /   211'):off(o,2067,2123)
    core=next((o for o in names('unreleased core')),None)
    if core:
        for v in core.data.vertices:
            if v.co.y<-.1:v.co.y=-.1
    for m in bpy.data.materials:
        if not m.use_nodes:continue
        if any(k in m.name for k in('Billow 43','masonry cloud','chalk plume','limestone • 43','Storm   /')):
            for n in m.node_tree.nodes:
                if n.bl_idname=='ShaderNodeVolumePrincipled':
                    n.inputs['Color'].default_value=(.15,.148,.142,1)
    L=Lens(s,2100);Y=-.165
    void=mat('Torn void',(.006,.007,.008),.95,0);rim=mat('Torn edge',(.075,.077,.076),.9,9.,.6,.02);pale=mat('Fresh break',(.25,.245,.23),.9,14.,.4,.01)
    def rip(name,px,birth,dep=.0,amp=.17):
        pts=jag([V((x,y)) for x,y in px],4,amp,rng);W=[L.plane(p.x,p.y,1,Y-dep) for p in pts]
        h=Heap(name,[void,rim,pale]);h.poly(W,0);c=sum(W,V())/len(W)
        for i,p in enumerate(W):
            q=W[(i+3)%len(W)];t=(q-p);inn=(c-p).normalized();r=u(.02,.07)
            if i%2==0:h.rock(p+V((0,-.012,0)),r,1 if i%7 else 2,rng,(1,.45,1))
            if i%5==0:
                tip=p+inn*u(.06,.22)+V((0,-u(.01,.09),0));j=len(h.v)
                h.v+=[tuple(p),tuple(q),tuple(tip),tuple((p+q)/2+V((0,-.05,0)))];h.f+=[(j,j+1,j+2),(j,j+3,j+2),(j+3,j+1,j+2)];h.k+=[1,1,1]
        return h.done(col,(birth,2123))
    rip('Low rip',[(396,205),(394,172),(408,150),(414,168),(430,132),(441,150),(455,158),(470,126),(486,120),(490,205)],2067)
    rip('Upright seam',[(383,-4),(392,-4),(396,20),(405,34),(399,52),(406,72),(396,84),(389,60),(394,44),(384,22)],2078)
    rip('Failing bay',[(268,205),(266,150),(284,118),(300,92),(322,80),(344,90),(366,76),(388,94),(392,140),(390,205)],2082,.01,.13)
    # seated facing over the loose core at the right edge
    face=mat('Facing right',(.235,.232,.222),.86,5.,.32,.008);joint=mat('Facing joint',(.03,.031,.032),.95,0)
    h=Heap('Seated facing',[face,joint])
    def plate(q,k,y):h.poly([L.plane(a,b,1,y) for a,b in q],k)
    plate([(392,-40),(620,-60),(620,320),(392,220)],1,-.135)
    plate([(396,-40),(620,-60),(620,20),(396,80)],0,-.15)
    plate([(396,84),(620,24.5),(620,320),(396,220)],0,-.15)
    plate([(288,-60),(392,-40),(392,220),(288,200)],1,-.134)
    for q in([(290,-60),(337,-52),(337,74),(290,86)],[(340,-52),(389,-44),(389,60),(340,73)],[(290,90),(352,74),(352,240),(290,240)],[(355,73),(389,64),(389,240),(355,240)]):plate(q,0,-.146)
    h.done(col,(2067,2123))
    # dust pours out of the bay and later swallows the frame
    grey=(.2,.195,.186);w=lambda x,y,d=.45:L.plane(x,y,1,-d)
    smoke(col,'Bay dust',(2076,2123),[(2076,w(335,120),(.25,.2,.3),6.),(2084,w(332,135),(.72,.4,.75),9.),(2100,w(330,150),(.86,.5,.95),9.),(2110,w(320,140),(1.25,.75,1.25),8.),(2123,w(300,150,.8),(1.8,1.1,1.7),7.)],grey,3.1,3.3,emit=.06,edge=.5,power=2.7)
    smoke(col,'Bay trailing dust',(2080,2123),[(2080,w(350,150),(.3,.2,.4),6.),(2090,w(345,185),(.6,.4,.8),8.),(2104,w(320,190),(.9,.5,1.),8.),(2123,w(280,190,.8),(1.6,.9,1.4),7.)],(.24,.236,.228),5.7,3.4,emit=.06,edge=.5,power=2.7)
    smoke(col,'Rip dust',(2067,2123),[(2067,w(425,180,.3),(.42,.2,.36),7.),(2078,w(415,185,.35),(.5,.25,.4),5.),(2095,w(420,200,.35),(.4,.2,.3),3.),(2108,w(400,130,.6),(.9,.5,.9),5.),(2123,w(390,120,.7),(1.2,.6,1.2),7.)],grey,8.3,2.6,emit=.06)
    stone=[mat('Grit dark',(.05,.052,.053),.9,8.),mat('Grit grey',(.13,.13,.125),.9,8.)]
    for j,(f,x,y,sx,sy) in enumerate([(2067,425,150,40,30),(2076,330,110,55,30),(2082,350,130,50,40),(2090,320,110,55,35),(2098,340,120,60,40),(2104,330,90,70,45),(2110,310,90,90,60),(2114,360,80,80,60)]):
        for b in range(3):
            c=w(x+u(-10,10),y+u(-10,10),.35);h=Heap('Fragments %d.%d'%(j,b),stone)
            for k in range(30):
                p=w(x+u(-sx,sx),y+u(-sy,sy),u(.25,.8));r=.008+.036*u(0,1)**4;h.rock(p,r,k%3==0,rng,(1,.6,.8))
            o=h.done(col,(f,2123),c);fall(o,f,2123,c,(u(-.9,.2),u(-1.6,-.4),u(-.4,.6)),(u(-.6,.6),u(-.8,.8),u(-.6,.6)))
    # 44: rough brown billows on the windward edge of the column
    L=Lens(s,2161);warm=(.82,.71,.61);dark=(.5,.445,.41)
    for i,(x,y,z,r,c,d) in enumerate([(292,18,89,5.6,warm,.5),(268,48,90,4.6,warm,.42),(300,62,88,5.2,dark,.6),(262,82,90,3.6,warm,.4),(282,110,89,4.6,dark,.6),(330,30,84,6.4,dark,.6),(350,80,82,6.6,dark,.6),(318,130,86,5.,dark,.6),(370,140,80,6.,dark,.55),(262,132,90,2.8,dark,.5),(395,50,77,6.,dark,.45),(290,172,88,4.4,dark,.45)]):
        p=L.at(x,y,z);b=2119+i%5*3
        smoke(col,'Billow %02d'%i,(2124,2187),[(b-3,p+V((0,3.,7)),(r*.2,)*3,.0),(b+8,p+V((0,1.6,4.6)),(r*.62,)*3,d*1.2),(2161,p,(r,r,r),d*.8),(2188,p+V((.4,-2.2,-5.2)),(r*1.28,)*3,d*.85)],c,11+i*1.37,2.5,emit=.045 if i%2 else .07,edge=.5,power=2.3)
    # 42: neutral stone at right, darker curls, brighter sky and pier
    for o in names('42  •  Open casement','42  •  A grip'):
        if o.type!='MESH':continue
        for i,m in enumerate(o.data.materials):
            if not m or not m.use_nodes:continue
            for n in m.node_tree.nodes:
                if n.type=='BSDF_PRINCIPLED' and not n.inputs['Base Color'].is_linked:
                    a=n.inputs['Base Color'].default_value;g=.3*a[0]+.59*a[1]+.11*a[2];n.inputs['Base Color'].default_value=(g*1.02*.6+a[0]*.4,g*.6+a[1]*.4,g*.96*.6+a[2]*.4,1)
                if n.type=='VALTORGB':
                    for e in n.color_ramp.elements:
                        a=e.color;g=.3*a[0]+.59*a[1]+.11*a[2];e.color=(g*1.03,g,g*.95,1)
    for o in names('On the cornice   /   window return'):
        if o.type=='LIGHT':gain(o,2.4,2028,2066)
    for o in names('hot tendons 42','air bounce 42'):
        if o.type=='LIGHT':gain(o,.8,2028,2066)
    nt=s.world.node_tree;bg=next(n for n in nt.nodes if n.type=='BACKGROUND');lk=bg.inputs[0].links[0];src=lk.from_socket
    lp=nt.nodes.new('ShaderNodeLightPath');hv=nt.nodes.new('ShaderNodeMixRGB');hv.blend_type='MULTIPLY';hv.inputs[2].default_value=(1.62,1.52,1.46,1)
    ma=nt.nodes.new('ShaderNodeMath');ma.operation='MULTIPLY';nt.links.new(lp.outputs['Is Camera Ray'],ma.inputs[0])
    for f,x in ((2027,1.),(2066,1.),(2067,0.),(2188,0.)):ma.inputs[1].default_value=x;ma.inputs[1].keyframe_insert('default_value',frame=f)
    for fc in nt.animation_data.action.fcurves:
        if ma.name in fc.data_path:
            for k in fc.keyframe_points:k.interpolation='CONSTANT'
    nt.links.new(ma.outputs[0],hv.inputs[0]);nt.links.new(src,hv.inputs[1]);nt.links.new(hv.outputs[0],bg.inputs[0])
    s['CC']='collapse';s.frame_set(now);return out
