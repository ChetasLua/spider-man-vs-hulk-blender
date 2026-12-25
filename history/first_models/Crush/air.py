"""Procedural high-rise sky, bent overhead cabling, natural side and arc spill."""
from cue import *
import forge as g
import random
def sky(scene):
    w=bpy.data.worlds.new('Altitude  |  stratocumulus');scene.world=w;w.use_nodes=True
    n=w.node_tree.nodes;n.clear();l=w.node_tree.links.new
    def node(t,x,y):
        o=n.new('ShaderNode'+t);o.location=(x,y);return o
    tc=node('TexCoord',-1910,340)
    sep=node('SeparateXYZ',-1520,430)
    l(tc.outputs['Generated'],sep.inputs[0])
    stretch=node('VectorMath',-1610,50);stretch.operation='MULTIPLY';stretch.inputs[1].default_value=(1.1,1.36,4.17)
    l(tc.outputs['Generated'],stretch.inputs[0])
    wisps=node('TexNoise',-1350,5);wisps.inputs['Scale'].default_value=1.42
    wisps.inputs['Roughness'].default_value=.416;wisps.inputs['Detail'].default_value=3.42
    l(stretch.outputs[0],wisps.inputs[0])
    shape=node('Math',-1060,355);shape.operation='MULTIPLY_ADD'
    shape.inputs[1].default_value=.39
    l(wisps.outputs[0],shape.inputs[0]);l(sep.outputs['Z'],shape.inputs[2])
    x=node('Math',-1020,116);x.operation='MULTIPLY_ADD'
    x.inputs[1].default_value=.172
    l(sep.outputs['X'],x.inputs[0]);l(shape.outputs[0],x.inputs[2])
    m=node('MapRange',-750,349)
    l(x.outputs[0],m.inputs[0]);m.inputs[1].default_value=-.033;m.inputs[2].default_value=.542
    ramp=node('ValToRGB',-497,357)
    cr=ramp.color_ramp;cr.interpolation='EASE'
    for e,pos,clr in zip(cr.elements,[.09,.977],[(1.683,1.96,1.614,1.),(.135,.281,.311,1.)]):
        e.position=pos;e.color=clr
    cr.elements.new(.413).color=(.894,1.172,1.067,1.)
    cr.elements.new(.716).color=(.293,.533,.587,1.)
    l(m.outputs[0],ramp.inputs[0])
    ray=node('LightPath',-540,-110)
    power=node('Math',-235,84);power.operation='MULTIPLY_ADD'
    power.inputs[1].default_value=1.84;power.inputs[2].default_value=.034
    for f,exp in [(2747,1.82),(2778,1.82),(2779,1.13),(2797,1.23),(2805,.982)]:
        power.inputs[1].default_value=exp;power.inputs[1].keyframe_insert(data_path='default_value',frame=f)
    l(ray.outputs['Is Camera Ray'],power.inputs[0])
    bg=node('Background',17,381)
    l(ramp.outputs[0],bg.inputs[0]);l(power.outputs[0],bg.inputs[1])
    dest=node('OutputWorld',311,382);l(bg.outputs[0],dest.inputs['Surface'])
def rig(sc):
    sky(sc)
    c=col(sc,'07   /   Atmosphere   •   keyed practicals')
    g.area('Sky  |  window edge',c,(-1.49,2.74,2.065),(0.,1.59,0.),227.,2.24,(.811,.978,.911),1.576)
    g.area('Sky  |  east return',c,(1.543,2.85,1.061),(0.,1.75,.15),66.1,1.417,(.544,.711,.819),1.718)
    g.area('Sky  |  ceiling well',c,(-.264,1.26,2.21),(0.,1.52,0.),23.,2.042,(.593,.818,.981),1.061)
    g.area('Sky  |  low fill',c,(.353,.041,-.081),(0.,1.655,.082),3.83,1.143,(.542,.741,.921),.523)
    g.area('Sky  |  negative side',c,(-.829,-.056,.582),(-.044,.51,-.098),1.363,.881,(.531,.739,.806),.426)
    # Local arcs also contribute to the surface response; two practicals follow the hand.
    for j in range(2):
        l=g.point('Sky  |  moving spill '+str(j),c,O,0.,.052 if not j else .089,(.091,.848,1.))
        for f in ALL:
            q=C[f]
            if q.A:
                p=q.close(383 if not j else 93,186 if not j else 378,.465 if not j else .53)
            else:
                p=q.wide(-47 if not j else 58,-76 if not j else 45,-.036)
            weight,=interp([(2747,.73),(2750,.97),(2753,.56),(2757,.91),(2759,.63),(2763,.91),
                (2766,.61),(2769,.824),(2774,1.),(2778,.751),(2779,.651),(2785,.74),
                (2789,.863),(2793,.601),(2794,.726),(2796,1.17),(2797,2.71),(2799,6.33),(2801,3.36),(2803,1.11),(2805,.723)],f)
            key(l,f,p)
            l.data.energy=(2.24 if q.A else 2.57)*(1. if not j else .742)*weight**1.71*(.92+.17*math.sin(f*11.46+j))
            l.data.keyframe_insert(data_path='energy',frame=f)
    # Blue return from the charged sleeve falls across the fronts of the fingers.
    spill=g.point('Sky  |  plasma bounce',c,O,0.,.082,(.106,.963,.922))
    for f in ALL:
        q=C[f];p=q.close(372,262,.317) if q.A else q.wide(49,16,-.246)
        key(spill,f,p)
        v=interp([(2747,.238),(2759,.333),(2764,.39),(2771,.568),(2778,2.611),(2779,.82),(2787,.989),(2794,1.451),(2797,2.14),(2804,1.16)],f)[0]
        spill.data.energy=v*(1.+.22*math.sin(f*6.99));spill.data.keyframe_insert(data_path='energy',frame=f)
    # A white strip reflected in the crown and the near lens; its intensity drops across the cut.
    strip=g.area('Sky  |  indirect edge',c,(-.31,.206,.21),(.013,.41,-.075),0.,.187,(.291,1.,.894),.093)
    for f,t in [(2747,.371),(2759,.55),(2763,.778),(2771,1.629),(2775,1.873),(2778,2.69),(2779,.061),(2805,.018)]:
        strip.data.energy=t;strip.data.keyframe_insert(data_path='energy',frame=f)
    catch=g.area('Sky  |  shoulder kicker',c,(.122,1.213,.161),(.186,.917,-.122),0.,.146,(.253,.923,.85),.041)
    for f,t in [(2747,0.),(2778,0.),(2779,1.14),(2784,.727),(2787,.41),(2792,4.04),(2794,5.179),(2797,6.314),(2799,.817),(2805,0.)]:
        catch.data.energy=t;catch.data.keyframe_insert(data_path='energy',frame=f)
    lamp=g.point('Sky  |  white rupture',c,O,0.,.2,(.545,1.,.881))
    for f,n in [(2747,0.),(2794,0.),(2795,1.),(2796,7.),(2797,88.),(2798,1091.),(2799,2749.),(2800,1318.),(2801,334.),(2802,14.8),(2803,11.5),(2805,4.1)]:
        key(lamp,f,C[f].wide(-21,-27,-.216) if f>=2779 else O)
        lamp.data.energy=n;lamp.data.keyframe_insert(data_path='energy',frame=f)
    hot=g.point('Sky  |  arc welder',c,O,0.,.058,(1.,.472,.127))
    for f,n in [(2747,0.),(2748,.15),(2750,.51),(2753,.01),(2759,0.),(2761,.84),(2762,1.22),
        (2763,2.77),(2765,.44),(2767,0.),(2771,.0),(2772,.14),(2773,1.05),(2775,.0),
        (2779,.0),(2785,.472),(2788,.0),(2792,.0),(2794,1.51),(2796,2.99),(2799,.0),(2802,2.971),(2805,.49)]:
        q=C[f];key(hot,f,q.close(420,67,.389) if q.A else q.wide(-44,-111,-.107))
        hot.data.energy=n;hot.data.keyframe_insert(data_path='energy',frame=f)
    cabling(c)
def cabling(c):
    co=g.material('Atrium  |  frayed conduit',(.029,.039,.037),.41,.356,.777,.00027,736.)
    rng=random.Random(4507)
    for first,last,n in [(2747,2778,1),(2779,2805,29)]:
        q=g.Forge();chart=C[2759 if first==2747 else 2794]
        for j in range(n):
            if first==2747:
                x0,y0=932,16;x1,y1=932,228
            else:
                x0=rng.uniform(736,975);y0=rng.uniform(-145,8)
                x1=x0+rng.uniform(7,97);y1=rng.uniform(119,258) if j<9 else rng.uniform(87,146)
            amp=rng.uniform(3,16);t0=rng.uniform(0,math.pi)
            rd=rng.uniform(.0024,.0073);d=rng.uniform(3.19,3.81)
            for k in range(24):
                t=k/23.
                v=chart.p(x0+(x1-x0)*t+amp*np.sin(t*5+t0)+2*np.sin(t*17),
                     y0+(y1-y0)*t+(.0 if j<9 else 78*math.sin(math.pi*t)),
                     d+.21*t)*1000.
                if k:q.pin(old,v,rd*1000.,co,7)
                old=v
        p=q.bake('Cables  |  '+str(first),c,width=0.,recalc=False)
        hide_outside(p,first,last)
def post(sc):
    sc.use_nodes=True;n=sc.node_tree.nodes;n.clear();l=sc.node_tree.links.new
    rl=n.new('CompositorNodeRLayers');rl.location=(-853,201);rl.scene=sc
    g=n.new('CompositorNodeGlare');g.location=(-607,195)
    g.glare_type='FOG_GLOW';g.quality='HIGH'
    g.inputs['Threshold'].default_value=1.69;g.inputs['Smoothness'].default_value=.31
    g.inputs['Size'].default_value=.516;g.inputs['Strength'].default_value=1.029
    l(rl.outputs['Image'],g.inputs['Image'])
    # Wider optical bloom around the induction field.
    h=n.new('CompositorNodeGlare');h.location=(-364,201)
    h.glare_type='FOG_GLOW';h.quality='MEDIUM'
    h.inputs['Threshold'].default_value=3.91;h.inputs['Smoothness'].default_value=.42
    h.inputs['Size'].default_value=.823;h.inputs['Strength'].default_value=.779
    l(g.outputs[0],h.inputs['Image'])
    # Brightest four frames remain in the shot. Optical veiling rises and falls inside the cut.
    def mix(src,pos,base,key):
        m=n.new('CompositorNodeMixRGB');m.blend_type='ADD';m.location=pos
        m.inputs[2].default_value=(*base,1.)
        for f,t in key:
            m.inputs[0].default_value=t;m.inputs[0].keyframe_insert(data_path='default_value',frame=f)
        l(src,m.inputs[1]);return m.outputs[0]
    top=mix(h.outputs[0],(-122,202),(.028,.191,.219),[(2747,.083),(2759,.061),(2764,.199),(2767,.098),(2778,.063),(2779,.064),
        (2793,.135),(2795,.391),(2797,.793),(2798,1.),(2800,1.),(2802,.39),(2805,.172)])
    top=mix(top,(8,201),(1.17,3.19,2.54),[(2747,.0),(2795,.0),(2796,.025),(2797,.276),(2798,.79),(2799,.963),(2800,.82),(2801,.32),(2802,.024),(2804,.0)])
    # Apply the film gate after the glare, leaving the 278-line mattes intact.
    st=n.new('CompositorNodeSetAlpha');st.mode='APPLY';st.location=(301,201)
    l(top,st.inputs['Image']);l(rl.outputs['Alpha'],st.inputs['Alpha'])
    out=n.new('CompositorNodeComposite');out.location=(533,201)
    l(st.outputs[0],out.inputs['Image'])

