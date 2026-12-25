"""Breaker dust in actual three-dimensional bounded volumes.
Three animated lobes of dust in the backlight are world anchored. No cards."""
import bpy, math
from mathutils import Vector, Euler
from keyring import appearance, card
def apply(s,ctx):
    if ctx['take']!='Corridor' or s.get('Steam line'):return {}
    s.frame_set(789);bpy.context.view_layer.update()
    cam=s.camera.matrix_world.normalized().copy()
    col=bpy.data.collections.new('18  /  Pressure drop • release');s.collection.children.link(col)
    audit={'plumes':0}
    def wisp(index,origin,scale,delta,power,smoke,tint,twist=0.):
        tag='S14 | Rupture • '+str(index)
        m=bpy.data.materials.new(tag);m.use_nodes=True
        tree=m.node_tree;tree.nodes.clear()
        def node(t,x,y):
            p=tree.nodes.new('ShaderNode'+t);p.location=(x,y);return p
        def link(a,b):tree.links.new(a,b)
        def arg(n,k,v):
            if hasattr(v,'node'):link(v,n.inputs[k])
            else:n.inputs[k].default_value=v
        def op(kind,a,b,x,y):
            n=node('Math',x,y);n.operation=kind;arg(n,0,a);arg(n,1,b);return n.outputs[0]
        uv=node('TexCoord',-1720,300).outputs['Generated']
        dist=node('VectorMath',-1510,300);dist.operation='DISTANCE'
        arg(dist,0,uv);arg(dist,1,(.5,.5,.5))
        edge=op('MULTIPLY',dist.outputs['Value'],2.04,-1270,260)
        ramp=op('MAXIMUM',op('SUBTRACT',1.,edge,-1070,290),0.,-875,243)
        mask=op('POWER',ramp,1.07,-686,315)
        drift=node('VectorMath',-1550,-38);drift.operation='ADD';arg(drift,0,uv)
        for f,t in [(765,0.),(809,.184),(839,.39)]:
            arg(drift,1,(index*1.681+.022*t,-.17*t,-t));drift.inputs[1].keyframe_insert('default_value',frame=f)
        n=node('TexNoise',-1310,-7);n.noise_dimensions='3D';arg(n,0,drift.outputs[0])
        arg(n,'Scale',5.23);arg(n,'Detail',3.5);arg(n,'Roughness',.631);arg(n,'Distortion',.291)
        grain=op('MAXIMUM',op('SUBTRACT',n.outputs[0],.314,-1030,-36),0.,-794,-48)
        body=op('MULTIPLY',mask,grain,-477,94)
        strength=op('MULTIPLY',body,power,-252,84)
        density=op('MULTIPLY',body,smoke,-250,-164)
        fog=node('VolumePrincipled',0,170)
        arg(fog,'Density',density);arg(fog,'Color',(.406,.543,.58,1));arg(fog,'Anisotropy',.117)
        arg(fog,'Emission Color',(*tint,1.));arg(fog,'Emission Strength',strength)
        out=node('OutputMaterial',351,117);link(fog.outputs[0],out.inputs['Volume'])
        m.cycles.volume_step_rate=.5
        me=bpy.data.meshes.new(tag);me.from_pydata([(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)],[],[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]);me.update();me.materials.append(m)
        o=bpy.data.objects.new(tag,me);col.objects.link(o)
        o.display_type='WIRE';o.visible_shadow=False;o.visible_diffuse=False;o.visible_glossy=False
        o.rotation_euler=(cam.to_quaternion()@Euler((.027,.018,twist)).to_quaternion()).to_euler()
        for frame,t in [(765,-.319),(789,0.),(810,.528),(825,.84),(839,1.)]:
            o.location=cam@(Vector(origin)+Vector(delta)*t)
            o.scale=Vector(scale)*(1.+.292*t)
            o.keyframe_insert(data_path='location',frame=frame);o.keyframe_insert(data_path='scale',frame=frame)
        appearance(o,765,839);audit['plumes']+=1
    wisp(1,(1.13,-.263,-3.61),(.825,1.49,.661),(.092,.601,-.331),1.246,5.41,(.69,.846,.889),-.327)
    wisp(2,(-1.198,-.199,-3.354),(1.026,1.311,.613),(-.167,.382,-.441),.237,7.69,(.483,.752,.83),.289)
    wisp(3,(.157,-.12,-4.98),(2.72,1.661,.677),(-.317,.262,.021),.072,6.72,(.448,.667,.726),.012)
    card(s,col,14,'Smoke • rim across shoulder blade',(.93,.73,-3.421),(.457,-.021,-1.902),.471,4.18,(.936,.964,.938),66,1.57)
    card(s,col,14,'Smoke • flare on threads',(-.679,.563,-2.653),(-.119,-.031,-1.861),.163,.532,(.625,.845,1),55,.694)
    # The rope snaps taut, leaves fibres behind, then creeps out of the light.
    # Use the real web controls, not the renderable world nor the compositor.
    hits=0
    for o in list(s.objects):
        if o.type!='CURVE' or not o.active_material:continue
        if not any(n in o.active_material.name.lower() for n in ['filament','silk','webbing','web •','milk glass','anchoring thread']):continue
        if not (0.00008<o.data.bevel_depth<.009) or 'glove' in o.name.lower():continue
        if o.data.get('Filament glint'):continue
        bpy.context.view_layer.update()
        if not o.hide_render:
            for spline in o.data.splines:
                for ii,q in enumerate(spline.points):
                    q.radius*=1.18+.742*(math.sin(float(ii*1.51+hits*3.11))**8)
            hits+=1;o.data['Filament glint']=True
    audit['fuzz']=hits
    s['Steam line']='3 suspended, stirred volumes • S14'
    s.frame_set(ctx['start']);bpy.context.view_layer.update();return audit
