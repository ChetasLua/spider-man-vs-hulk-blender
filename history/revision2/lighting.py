"""Connect additional physical light sources to select stages. All locations world space, m."""
import bpy, math
from mathutils import Vector

def area(s,label,P,T,wh,W,rgb,spread=139):
    l=bpy.data.lights.new('Silver   /   '+label,type='AREA')
    l.color=rgb;l.energy=W;l.shape='RECTANGLE'
    l.size,l.size_y=wh;l.spread=math.radians(spread)
    o=bpy.data.objects.new(l.name,l);s.collection.objects.link(o)
    o.location=P;o.rotation_euler=(Vector(T)-Vector(P)).to_track_quat('-Z','Y').to_euler()
    return (o.name,list(P),list(wh),W)
def apply(s,ctx):
    take=ctx['take'];cards=[]
    if take in ('Snarl','Resolve'):
        cards.append(area(s,'Wet edge • collar',(.43,3.72,.401),(.051,3.315,-.024),(.038,.299),1.34,(.56,.824,1.),90))
        cards.append(area(s,'Cold return • ear',(-.329,3.631,.12),(-.087,3.319,.023),(.059,.219),.16,(.49,.77,1.)))
        cards.append(area(s,'Top • bone plane',(.069,3.242,.353),(.003,3.25,.04),(.227,.071),.185,(.78,.93,1.),103))
        for ob in s.objects:
            if ob.type!='LIGHT':continue
            if 'Stone fill' in ob.name:ob.data.energy*=.64
            if 'H2 • brow' in ob.name:ob.data.energy*=.84
        for ob in s.objects:
            if ob.type!='CAMERA':continue
            data=ob.data;factor=1.041 if take=='Resolve' else 1.012
            act=data.animation_data.action if data.animation_data else None
            if act and act.fcurves.find('lens'):
                for kp in act.fcurves.find('lens').keyframe_points:
                    kp.co.y*=factor;kp.handle_left.y*=factor;kp.handle_right.y*=factor
            else:data.lens*=factor
        # The incoming grazing light should live on the rim, not wash out
        # the shoulder. Balance the darker torn strap against the cheeks.
        for mat in bpy.data.materials:
            if not mat.use_nodes or not mat.name.startswith('H2.1'):continue
            shoulder='Skin' in mat.name
            nodes=mat.node_tree.nodes;links=mat.node_tree.links
            for bs in [n for n in nodes if n.type=='BSDF_PRINCIPLED']:
                if shoulder:
                    m=nodes.new('ShaderNodeMixRGB');m.name='Wet mantle | albedo';m.blend_type='MULTIPLY';m.inputs[0].default_value=1.;m.inputs[2].default_value=(.236,.258,.337,1.)
                    m.location=(bs.location.x-176,bs.location.y+275)
                    if bs.inputs['Base Color'].is_linked:links.new(bs.inputs['Base Color'].links[0].from_socket,m.inputs[1])
                    else:m.inputs[1].default_value=bs.inputs['Base Color'].default_value
                    links.new(m.outputs[0],bs.inputs['Base Color'])
                    if bs.inputs.get('Specular IOR Level'):bs.inputs['Specular IOR Level'].default_value=.185
                else:
                    if bs.inputs.get('Specular IOR Level'):bs.inputs['Specular IOR Level'].default_value=.37
        # Low, nearly horizontal silver edge against the canvas background.
        cards.append(area(s,'Seam',(.204,3.64,.127),(.151,3.28,-.06),(.022,.259),.49,(.63,.92,1.),81))
    if take=='Pressure':
        # Top light, flagged to expose the stone around the thumb. A slender
        # bevel of cool sky on the grounded wrist separates hand from palm.
        for nm,p,t,a,w,c in [
           ('Knuckle blade',(.74,.558,1.216),(.124,.14,.883),(.091,.616),27,(.72,.919,1.)),
           ('Broken ramp',(.917,.223,1.907),(.493,.081,.51),(.762,.43),66,(.94,1.,.974)),
           ('Dust return',(-1.34,1.939,2.39),(-.66,0.,.693),(.45,1.84),51,(.459,.747,1.))]:
            cards.append(area(s,nm,p,t,a,w,c,101))
            l=bpy.data.lights[cards[-1][0]]
            for f,m in [(2919,.21),(2958,.21),(2959,1.),(3001,1.),(3002,.38),(3033,.38),(3034,1.),(3131,1.)]:
                l.energy=w*m;l.keyframe_insert('energy',frame=f)
    if take=='Crush':
        for ob in s.objects:
            if ob.type=='LIGHT' and ('east return' in ob.name or 'ceiling well' in ob.name):ob.data.energy*=.57
            if ob.type=='LIGHT' and 'plasma bounce' in ob.name:ob.data.energy*=1.54
        cards.append(area(s,'Storm • fissure',(-1.75,-.33,2.16),(0,0,1.8),(.064,.92),7.9,(.24,.728,1.),93))
    if take=='Corridor':
        cards.append(area(s,'Cold shutter • left',(-1.452,-23.18,2.91),(0.,-22.863,2.283),(.084,1.015),48,(.53,.848,1.0),101))
        cards.append(area(s,'Rage • cheek',(.925,-23.92,2.793),(.1,-22.995,2.26),(.373,.838),13,(.965,1.,.867),94))
        cards.append(area(s,'Teeth • small source',(-.362,-24.213,1.489),(0,-23.375,2.112),(.244,.433),3.61,(.721,.887,1.),81))
    return {'additional_cards':cards}
