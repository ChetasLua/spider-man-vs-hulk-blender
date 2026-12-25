"""Macroscopic 3D web plies. Individual twisting silk filaments follow a moving
wrist fitting. Replaces the overlit bundle at the barrel only, no matte or cards."""
import bpy,math,numpy as np
from mathutils import Vector,Matrix
from keyring import appearance,card
from math import pi,sin,cos
def material(i,glint=1.):
    shade=bpy.data.materials.new('R3 | Drawn silk • %d'%i);shade.use_nodes=True
    n=shade.node_tree.nodes;w=shade.node_tree.links.new
    bs=next(q for q in n if q.type=='BSDF_PRINCIPLED')
    for k,v in [('Base Color',(.305,.39,.455,1)),('Specular IOR Level',.62),('Roughness',.223),('Metallic',.43),('Anisotropic',.48),('Coat Weight',.29),('Coat Roughness',.174),('Emission Color',(.523,.74,.804,1))]:
        if bs.inputs.get(k):bs.inputs[k].default_value=v
    tc=n.new('ShaderNodeTexCoord');tc.location=(-1050,-80)
    noise=n.new('ShaderNodeTexNoise');noise.location=(-835,-80);w(tc.outputs['Object'],noise.inputs[0]);noise.inputs['Scale'].default_value=61.713;noise.inputs['Detail'].default_value=2.39
    curve=n.new('ShaderNodeValToRGB');curve.location=(-568,-69);w(noise.outputs[0],curve.inputs[0])
    r=curve.color_ramp;r.elements[0].position=.251;r.elements[0].color=(.044,.087,.127,1)
    r.elements[1].position=.719;r.elements[1].color=(.853,.906,.947,1);w(curve.outputs[0],bs.inputs['Base Color'])
    mult=n.new('ShaderNodeMath');mult.operation='MULTIPLY';mult.location=(-244,-351);w(curve.outputs[0],mult.inputs[0])
    mult.inputs[1].default_value=glint;w(mult.outputs[0],bs.inputs['Emission Strength']);return shade
def release(s):
    inst=next(o for o in s.objects if o.type=='EMPTY' and o.instance_collection and o.name.replace(' ','')=='Web/cast')
    col=inst.instance_collection
    old=[o for o in col.objects if o.type=='CURVE' and not o.name.startswith('R3') and o.data.splines and len(o.data.splines[0].points)==14]
    assert old
    knots={}
    for f in range(445,457):
        s.frame_set(f);bpy.context.view_layer.update()
        knots[f]=[np.array([o.matrix_world@p.co.xyz for p in o.data.splines[0].points],dtype='f') for o in old]
    for o in old:
        o.visible_camera=False;o.hide_render=True
        if o.animation_data and o.animation_data.action:
            for k in o.animation_data.action.fcurves:
                if k.data_path=='hide_render':k.mute=True
        o.hide_set(True) if o.name in bpy.context.view_layer.objects else None
    mats=[material(i,v) for i,v in enumerate((.127,.271,.395,.668,.89))]
    mx=0.
    for i in range(15):
        a=bpy.data.curves.new('R3 | Twist • %02d'%i,'CURVE');a.dimensions='3D';a.resolution_u=1
        a.bevel_depth=(.000293,.000426,.000245,.000388,.00036,.000259,.000272)[i%7]
        if i in (0,1):a.bevel_depth=.000517
        a.bevel_resolution=1;a.use_fill_caps=True
        o=bpy.data.objects.new(a.name,a);col.objects.link(o)
        a.materials.append(mats[(i*7+3)%5])
        sp=a.splines.new('POLY');sp.points.add(49)
        phase=2*pi*i/14.+sin(7.154*i)*.231
        for f,rods in knots.items():
            pts=rods[i%len(rods)];p=pts[0];end=pts[-1];q=end-p
            reach=float(np.linalg.norm(q));q=q/max(reach,.000001)
            b=np.cross(q,[0,0,1.]);b=b/max(.000001,np.linalg.norm(b));c=np.cross(q,b)
            ray=min(reach,.74);sgn=-1 if i%4==0 else 1
            for j,v in enumerate(sp.points):
                dist=ray*min(j,47)/47 if j<=47 else ray+(reach-ray)*((j-47)*.5)
                l=dist/(reach+.00001);u=13*l;idx=min(12,int(u));r=u-idx
                center=p+q*dist
                if j>47:center=pts[idx]*(1.-r)+pts[idx+1]*r
                theta=phase+sgn*(dist*102.18-2.52*(f-449)+.34*sin(dist*67.1+phase))
                rad=(.00158+.00128*sin(i*2.6)**2+.00162*cos(17.31*dist+i)**2)*min(1.,dist*53)
                if i>10:rad*=1.29
                swing=min(1.,dist*14.)*min(1.,max(0.,1.-l)*4.)
                w=rad*(.36 if i<2 else 1.)*(b*math.cos(theta)+c*math.sin(theta))
                wobble=swing*((.00092*b)*sin(61.3*dist-(f-449)*1.82)+(.00074*c)*cos(73.7*dist-.97*f))
                v.co=(*[float(m) for m in center+w+wobble],1.);v.radius=.51+.59*abs(sin(j*1.04+i))**.4
                v.keyframe_insert('co',frame=f,group='Strand dynamics')
            mx=max(mx,float(np.linalg.norm(np.asarray(sp.points[0].co[:3])-pts[0])))
        if a.animation_data:
            for c in a.animation_data.action.fcurves:
                for k in c.keyframe_points:k.interpolation='LINEAR'
    return {'plies':15,'anchor_error_mm':mx*1000.,'instanced':inst.name}
def stretch(s,t):
    # Reduce width and excessive glow of taut cords. Each remains an actual
    # geometric strand. Modulate its radius at each existing control vertex.
    count=0;uniq=set()
    for o in list(bpy.data.objects):
        if o.type!='CURVE' or not o.active_material or o.data.as_pointer() in uniq:continue
        name=o.active_material.name.lower()
        if not any(k in name for k in ('silk    /    stretched','milk glass fibre','web •','webbing •','silk •','silk   /   aramid','anchoring thread','web    /    white')):continue
        if 'glove' in o.name.lower():continue
        if o.data.bevel_depth>.017:continue
        uniq.add(o.data.as_pointer());count+=1
        if t=='Corridor':
            q=.92 if 'ankle' in o.name.lower() else 1.13
        else:q=.692 if o.data.bevel_depth>.0035 else .879
        if o.data.animation_data and o.data.animation_data.action:
            for fc in o.data.animation_data.action.fcurves:
                if fc.data_path=='bevel_depth':
                    for k in fc.keyframe_points:
                        k.co.y*=q;k.handle_left.y*=q;k.handle_right.y*=q
        o.data.bevel_depth*=q
        for sp in o.data.splines:
            for k,p in enumerate(sp.points):
                p.radius*=.566+.486*abs(math.sin(1.837*k+1.619*count))**.63
    return {'native_lines':count}
def apply(s,ctx):
    t=ctx['take']
    if t=='FirstStrike':return release(s)
    if t in ('Corridor','Lattice','Inversion','Gravity','Breakout','Collision','Pressure','Arrival','Burst','Tether','Clap','Recovery','Rush','Snarl','Resolve'):return stretch(s,t)
    return {}
