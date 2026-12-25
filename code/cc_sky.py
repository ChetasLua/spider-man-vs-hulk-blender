"""cc_sky.py: overcast layered cloud deck for the camera only. A flat cloud plane seen in perspective, so the banks
compress toward the horizon. World light on the actors is untouched. Keyed per shot; off everywhere else."""
import bpy,json
SHOTS=json.load(open('analysis/shots.json'))[:69]
USE={'Lattice':[29,30,31,32,34,35,37],'Breakout':[23,24,25],'Collapse':[42,43,44],'Gravity':[45,48],'Breach':[55],'Hammer':[62],'Crush':[57,58],'Slab':[60],'Arrival':[38],'Collision':[]}
LOOK={'scale':.58,'lift':.15,'seed':(3.1,7.4,.0),'gain':1.}
def apply(s,c,use=None,look=None):
    take=c['take'];use=use or USE.get(take,[]);k=dict(LOOK,**(look or {}));w=s.world;t=w.node_tree
    if not use or t.nodes.get('CC deck'):return {'sky':0}
    bg=next(n for n in t.nodes if n.type=='BACKGROUND');old=bg.inputs['Color'].links[0].from_socket;L=t.links
    def N(kind,x,y,**kw):
        n=t.nodes.new('ShaderNode'+kind);n.location=(x,y)
        for a,b in kw.items():setattr(n,a,b)
        return n
    def M(op,a,b,x,y):
        n=N('Math',x,y,operation=op)
        for i,v in enumerate((a,b)):
            if v is None:continue
            if isinstance(v,(int,float)):n.inputs[i].default_value=v
            else:L.new(v,n.inputs[i])
        return n.outputs[0]
    g=N('TexCoord',-2600,-900);p=N('SeparateXYZ',-2400,-900);L.new(g.outputs['Generated'],p.inputs[0])
    z=M('MAXIMUM',p.outputs[2],0.,-2200,-1050);den=M('ADD',z,k['lift'],-2050,-1050)
    u=M('DIVIDE',p.outputs[0],den,-1900,-850);v=M('DIVIDE',p.outputs[1],den,-1900,-1000)
    q=N('CombineXYZ',-1750,-900);L.new(u,q.inputs[0]);L.new(v,q.inputs[1]);q.inputs[2].default_value=k['seed'][2]
    m=N('Mapping',-1600,-900);L.new(q.outputs[0],m.inputs[0]);m.inputs['Location'].default_value=(k['seed'][0],k['seed'][1],0);m.inputs['Scale'].default_value=(k['scale'],k['scale']*.8,1)
    def noise(sc,det,ro,dis,y):
        n=N('TexNoise',-1400,y);n.noise_dimensions='3D';L.new(m.outputs[0],n.inputs['Vector'])
        for a,b in (('Scale',sc),('Detail',det),('Roughness',ro),('Distortion',dis)):n.inputs[a].default_value=b
        return n.outputs[0]
    big=noise(.55,5.,.5,.55,-800);mid=noise(1.7,11.,.6,.35,-1050);fine=noise(6.,8.,.62,.2,-1300)
    d=M('ADD',M('ADD',M('MULTIPLY',big,.52,-1200,-800),M('MULTIPLY',mid,.36,-1200,-1000),-1050,-900),M('MULTIPLY',fine,.12,-1200,-1200),-900,-950)
    r=N('ValToRGB',-740,-900);cr=r.color_ramp
    pts=[(.385,(.095,.145,.170)),(.445,(.20,.272,.300)),(.482,(.37,.445,.462)),(.514,(.62,.685,.678)),(.552,(1.0,1.015,.925)),(.615,(1.42,1.39,1.19))]
    while len(cr.elements)<len(pts):cr.elements.new(.5)
    for e,(a,b) in zip(cr.elements,pts):e.position=a;e.color=(*b,1.)
    L.new(d,r.inputs[0])
    el=N('MapRange',-740,-1200);L.new(p.outputs[2],el.inputs[0])
    for i,x in enumerate((0.,.07,1.,0.),1):el.inputs[i].default_value=x
    e2=M('MULTIPLY',M('POWER',el.outputs[0],1.7,-560,-1200),.55,-420,-1200)
    hz=N('MixRGB',-280,-950);L.new(e2,hz.inputs[0]);L.new(r.outputs[0],hz.inputs[1]);hz.inputs[2].default_value=(1.30,1.34,1.20,1.)
    top=N('MapRange',-740,-1420);L.new(p.outputs[2],top.inputs[0])
    for i,x in enumerate((.05,.42,1.,.58),1):top.inputs[i].default_value=x
    tn=N('MixRGB',-120,-1000,blend_type='MULTIPLY');tn.inputs[0].default_value=1.;L.new(hz.outputs[0],tn.inputs[1]);L.new(top.outputs[0],tn.inputs[2])
    lp=N('LightPath',-300,-600);sw=N('Value',-300,-480);sw.name='CC deck';sw.label='Overcast deck / shots'
    o=sw.outputs[0]
    o.default_value=0.;o.keyframe_insert('default_value',frame=c['start']-3)
    for q0 in SHOTS:
        if q0['end']<c['start'] or q0['start']>c['end']:continue
        o.default_value=1. if q0['id'] in use else 0.
        for f in (q0['start']-.49,q0['end']+.49):o.keyframe_insert('default_value',frame=f)
    ad=t.animation_data
    acts=ad.action.fcurves if hasattr(ad.action,'fcurves') else []
    for fc in acts:
        if 'CC deck' in fc.data_path:
            for kp in fc.keyframe_points:kp.interpolation='CONSTANT'
    f=M('MULTIPLY',lp.outputs['Is Camera Ray'],o,-120,-560)
    mx=N('MixRGB',60,-500);L.new(f,mx.inputs[0]);L.new(old,mx.inputs[1]);L.new(tn.outputs[0],mx.inputs[2]);L.new(mx.outputs[0],bg.inputs['Color'])
    return {'sky':use}
