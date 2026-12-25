"""S55: soft daylight wrapping around the deltoid, chalk on skin, cut back
the distracting electrical core. All materials use the original stage geometry."""
import bpy,numpy as np
from mathutils import Vector
from keyring import scale,card
import anatomy_hulk as H,titan
from types import SimpleNamespace
from express import read,write
def apply(s,ctx):
    if ctx['take']!='Breach' or s.get('Brake'):return {}
    f=2687;s.frame_set(f);bpy.context.view_layer.update()
    ret={'lights':[],'cast':[],'errors':[]}
    group=bpy.data.collections.new('16   /   Broken window');s.collection.children.link(group)
    recv=bpy.data.collections.new('16   /   In the daylight')
    for o in H._objects(s):
        fam,label=titan._identity(o) or (None,None)
        if fam not in ('live','insert'):continue
        recv.objects.link(o)
        if label in ('body','hand','face','head','nail'):
            p=SimpleNamespace(o=o,n=len(o.data.vertices),v=H._basis(o.data))
            c=read(p,H.COLOUR);oil=read(p,H.SHEEN);b=read(p,H.RELIEF)
            if c is None:continue
            ret['cast'].append([o.name,label,len(c)])
            x,y,z=p.v.T
            n=H._field(x,y,z,.048,845);d=H._field(x,y,z,.118,429)
            dust=H.sat((n+.56*d-.08)*1.41)
            c=H.mul(c,1.+.14*n+.08*d)
            c=H.mix(c,(.27,.31,.225),dust*.087)
            write(p,H.COLOUR,c*np.array((1.071,1.005,.978),'f'))
            if oil is not None:write(p,H.SHEEN,oil*.811+.015*n)
            if b is not None:write(p,H.RELIEF,b*.927+.21*dust)
            for m in o.data.materials:
                if not m or not m.use_nodes or m.get('brake_detail'):continue
                nt=m.node_tree;bs=next((node for node in nt.nodes if node.type=='BSDF_PRINCIPLED'),None)
                if not bs:continue
                m['brake_detail']=True
                xyz=nt.nodes.new('ShaderNodeTexCoord');xyz.location=(-1600,-2700)
                v=nt.nodes.new('ShaderNodeTexNoise');v.location=(-1350,-2700);v.label='Burnished sweat and caked dust'
                v.inputs['Scale'].default_value=47.;v.inputs['Detail'].default_value=5.3;v.inputs['Roughness'].default_value=.63
                nt.links.new(xyz.outputs['Generated'],v.inputs['Vector'])
                b=nt.nodes.new('ShaderNodeBump');b.location=(-890,-2700);b.inputs['Strength'].default_value=.49;b.inputs['Distance'].default_value=.0089
                nt.links.new(v.outputs[0],b.inputs['Height'])
                if bs.inputs['Normal'].is_linked:nt.links.new(bs.inputs['Normal'].links[0].from_socket,b.inputs['Normal'])
                nt.links.new(b.outputs[0],bs.inputs['Normal']);nt.links.new(b.outputs[0],bs.inputs['Coat Normal'])
                base=bs.inputs['Base Color']
                if base.is_linked:
                    y=nt.nodes.new('ShaderNodeValToRGB');y.location=(-940,-3080);nt.links.new(v.outputs[0],y.inputs[0]);e=y.color_ramp.elements
                    e[0].position=.275;e[0].color=(.32,.344,.296,1.);e[1].position=.723;e[1].color=(1.43,1.46,1.38,1.)
                    n=nt.nodes.new('ShaderNodeMixRGB');n.blend_type='MULTIPLY';n.location=(-560,-2880);n.inputs[0].default_value=.89
                    nt.links.new(base.links[0].from_socket,n.inputs[1]);nt.links.new(y.outputs[0],n.inputs[2]);nt.links.new(n.outputs[0],base)
    def sun(k,a,b,d,w,t,c,r):
        src=card(s,group,55,k,a,b,d,w,c,t,r,.69)
        src.light_linking.receiver_collection=recv
        ret['lights'].append([src.name,w])
    sun('Rim across trapezius',(-2.41,2.28,-8.19),(-1.21,.62,-7.9),1.14,15.81,40,(1.,.921,.772),.64)
    sun('Flexor bounce',(-.94,1.98,-6.43),(-.478,.345,-7.312),1.08,4.81,39,(.803,.911,.977),1.67)
    sun('Broken hairlight',(-2.15,1.88,-8.78),(-1.21,.55,-7.95),1.08,47.4,52,(.783,.883,.992),.36)
    sun('Cut the silhouette',(-2.83,.72,-6.084),(-2.09,-.641,-7.58),1.16,7.4,56,(1.,.864,.658),.36)
    for o in s.objects:
        if o.type!='LIGHT':continue
        for tag,w in [('Rake   /   warm edge',1.085),('Front   /   eye bounce',.813),('Left   /   reflected sky',.657),('GX • corona',.529),('Crown   /   Ion spill',.67)]:
            if tag in o.name:scale(o.data,'energy',w)
    for m in bpy.data.materials:
        if not m.use_nodes:continue
        if any(z in m.name.lower() for z in ('plasma','charge','filament arc','corona','barium','spark','fused','arc •')):
            for q in m.node_tree.nodes:
                if q.type=='EMISSION' and not q.inputs[1].is_linked:q.inputs[1].default_value*=.364
    for o in s.objects:
        if 'Radial sparks' in o.name or 'Crown   /   Glow' in o.name or 'Crown   /   White' in o.name:
            if hasattr(o.data,'materials'):
                for m in o.data.materials:
                    if not m or not m.use_nodes:continue
                    for b in m.node_tree.nodes:
                        if b.type=='EMISSION' and not b.inputs[1].is_linked:b.inputs[1].default_value*=.38
    for o in s.objects:
        if o.type=='LIGHT' and ('Fused contacts' in o.name or 'GX • corona' in o.name):scale(o.data,'energy',.46)
    card(s,group,55,'Balcony return',(.97,1.08,-6.09),(.38,.22,-7.01),1.08,.88,(.895,.949,1.),59,1.082,.7)
    scale(s.camera.data,'shift_x',1.,-.0059)
    scale(s.camera.data,'shift_y',1.,.0042)
    scale(s.camera.data,'lens',.986)
    s['Brake']='1.3';s.frame_set(ctx['start']);return ret
