"""Apply a numeric camera and light cue file to editable Blender properties.
Nothing sampled at individual pixel locations is passed to Blender. No texture maps,
no masks, no external drivers. Preserve existing keyed photometric envelopes.
"""
import bpy,math,json
from pathlib import Path
def xyz_action(data):
    if not getattr(data,'animation_data',None):return []
    a=data.animation_data.action
    if not a:return []
    if hasattr(a,'fcurves'):return list(a.fcurves)
    return [curve for l in a.layers for st in l.strips for s in getattr(st,'channelbags',[]) for curve in s.fcurves]
def animated(data,field):
    q=data.animation_data
    if q and any(d.data_path==field for d in q.drivers):return 'driven'
    if q and q.nla_tracks:return 'nla'
    return next((c for c in xyz_action(data) if c.data_path==field and not c.mute),None)
def alter(data,field,values,scale=True):
    act=animated(data,field)
    if isinstance(act,str):return act
    if not values:return 'none'
    base=getattr(data,field)
    times=sorted(values)
    if scale and max(abs(v-1) for v in values.values())<.001:return 'steady'
    if not scale and max(abs(v) for v in values.values())<.0001:return 'steady'
    if act:
        # Integrate change into each key (including the half-frame shot guards).
        # For very sparse lamp tracks include the sides of cue changes before scaling.
        old={float(pt.co[0]):float(pt.co[1]) for pt in act.keyframe_points}
        sample={float(k):act.evaluate(float(k)) for k in times if (k==times[0] or k==times[-1] or values.get(k-1)!=values[k] or values.get(k+1)!=values[k]) and k not in old}
        for t,v in sample.items():
            z=act.keyframe_points.insert(t,v,options={'FAST'});z.interpolation='LINEAR'
        for point in act.keyframe_points:
            f=int(round(point.co[0]));v=values.get(f)
            if v is None:continue
            x=point.co[1];l=point.handle_left[1];r=point.handle_right[1]
            if scale:point.co[1]=x*v;point.handle_left[1]=l*v;point.handle_right[1]=r*v
            else:point.co[1]=x+v;point.handle_left[1]=l+v;point.handle_right[1]=r+v
        act.update()
        return 'adjusted'
    if len(set(values.values()))==1:
        v=values[times[0]]
        setattr(data,field,base*v if scale else base+v);return 'static'
    for k in times:
        v=values[k]
        if values.get(k-1)==v and values.get(k+1)==v:continue
        setattr(data,field,base*v if scale else base+v)
        data.keyframe_insert(data_path=field,frame=k)
    curve=animated(data,field)
    if curve and not isinstance(curve,str):
        for p in curve.keyframe_points:p.interpolation='LINEAR'
    return 'new'
def insert_grade(s):
    s.use_nodes=True;s.render.use_compositing=True;g=s.node_tree
    end=next((n for n in g.nodes if n.type=='COMPOSITE' and getattr(n,'is_active_output',True)),None)
    if not end:end=next((n for n in g.nodes if n.type=='COMPOSITE'),None)
    if not end:end=g.nodes.new('CompositorNodeComposite')
    old=end.inputs['Image'].links[0].from_socket if end.inputs['Image'].is_linked else g.nodes.new('CompositorNodeRLayers').outputs['Image']
    x,y=end.location
    mix=g.nodes.new('CompositorNodeMixRGB');mix.name='R2 | White balance';mix.label='White point / RGB gain';mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1.
    mix.use_clamp=False;mix.location=(x+10,y)
    exposure=g.nodes.new('CompositorNodeExposure');exposure.name='R2 | Iris trim';exposure.label='Exposure / stops';exposure.location=(x+241,y)
    gamma=g.nodes.new('CompositorNodeGamma');gamma.name='R2 | Toe';gamma.label='Toe / 18% pivot';gamma.location=(x+470,y)
    end.location=(x+712,y)
    for src,to in [(old,mix.inputs[1]),(mix.outputs[0],exposure.inputs[0]),(exposure.outputs[0],gamma.inputs[0]),(gamma.outputs[0],end.inputs['Image'])]:g.links.new(src,to)
    return mix.inputs[2],exposure.inputs[1],gamma.inputs[1]
def install(s,c):
    address=Path(c['root'])/'critique'/'Cues'/(c['take']+'.json')
    j=json.loads(address.read_text())
    assert j['take']==c['take']
    cuts=j['cuts'];groups=j['luminaire_groups']
    lamps={};changes={};corr={};seen=set()
    for cut in cuts:
        for k,names in groups.items():
            gain=cut['light_scale'].get(k,1.)
            for name in names:
                if name=='_world_':continue
                lamps.setdefault(name,{}).update({f:gain for f in range(cut['first'],cut['last']+1)})
        s.frame_set((cut['first']+cut['last'])//2);camera=s.camera
        if not camera:continue
        cam_name=camera.data.name
        if any(abs(t)>.00001 for t in cut['shift']) and not camera.data.type=='PANO':
            for m,prop in enumerate(('shift_x','shift_y')):
                corr.setdefault((cam_name,prop),{}).update({f:cut['shift'][m] for f in range(cut['first'],cut['last']+1)})
    for lamp,vs in lamps.items():
        if not bpy.data.lights.get(lamp):continue
        obj=bpy.data.lights[lamp]
        changes[lamp]=alter(obj,'energy',vs)
        if not animated(obj,'color') and not obj.use_nodes:
            tint=[sum(x['illuminant'][k]*(x['last']+1-x['first']) for x in cuts)/max(1,sum(x['last']+1-x['first'] for x in cuts)) for k in range(3)]
            obj.color=tuple(min(1,max(0,v*t**.47)) for v,t in zip(obj.color,tint))
    for (name,key),vs in corr.items():
        # Ensure non-shifted cuts sharing a lens return to the original sensor centre.
        full={f:vs.get(f,0.) for f in range(c['start'],c['end']+1)}
        changes[name+' | '+key]=alter(bpy.data.cameras[name],key,full,False)
    wb,stop,contrast=insert_grade(s)
    bg=next((n for n in s.world.node_tree.nodes if n.type=='BACKGROUND'),None) if s.world and s.world.use_nodes else None
    ambient=None
    if bg and 'Rsky' in groups and not bg.inputs['Strength'].is_linked and not animated(s.world.node_tree,bg.inputs['Strength'].path_from_id('default_value')):
        ambient=bg.inputs['Strength'].default_value
    for cut in cuts:
        a,b=cut['first'],cut['last']
        sky=cut['light_scale'].get('Rsky',1.)
        wb.default_value=tuple(v**.58 for v in cut['illuminant'])+(1.,)
        contrast.default_value=cut['gamma']
        for t in (a,b):
            wb.keyframe_insert('default_value',frame=t)
            contrast.keyframe_insert('default_value',frame=t)
            if ambient is not None:
                bg.inputs['Strength'].default_value=ambient*sky
                bg.inputs['Strength'].keyframe_insert('default_value',frame=t)
        frames={int(f):v for f,v in cut['ev'].items()}
        frames[a]=frames[min(frames)];frames[b]=frames[max(frames)]
        for f,v in sorted(frames.items()):
            stop.default_value=v+(1/contrast.default_value-1)*math.log2(.18)
            stop.keyframe_insert('default_value',frame=f)
    for tree in (s.node_tree,s.world.node_tree if s.world and s.world.use_nodes else None):
        if not tree:continue
        for az in xyz_action(tree):
            if 'R2 |' in az.data_path or (ambient is not None and tree==s.world.node_tree and az.data_path==bg.inputs['Strength'].path_from_id('default_value')):
                for p in az.keyframe_points:p.interpolation='LINEAR'
    s.frame_set(c['start']);bpy.context.view_layer.update()
    return dict(controls=changes,lights=len(lamps),gate_channels=len(corr),cuts=len(cuts),balance='RGB and gamma, one tilt per cut; exposure interpolated in stops',world=ambient is not None)
