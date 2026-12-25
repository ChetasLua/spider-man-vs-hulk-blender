"""Helix • the landing and the two subjective inserts."""
from keyring import scale,card
import bpy,math,numpy as np
from mathutils import Vector
from lab import SHOTS
def apply(s,ctx):
    if ctx['take'] not in ('Arrival','Relay','Reseat') or s.get('Helix'):return {}
    n={'Arrival':38,'Relay':39,'Reseat':41}[ctx['take']]
    g=bpy.data.collections.new('20    /    The receiver');s.collection.children.link(g)
    f=SHOTS[n-1]['hero'];s.frame_set(f);bpy.context.view_layer.update()
    ret={'lights':{},'edits':[],'errors':[]}
    c=s.camera
    def put(*args):return card(s,g,n,*args)
    if n==38:
        # Existing bronze cuff stays locked to the forearm through the landing.
        # Parallax separates the two silhouettes from the moving district.
        scale(c.data,'dof.aperture_fstop',2.675)
        scale(c.data,'lens',1.029)
        scale(c.data,'shift_x',1.,-.039)
        scale(c.data,'shift_y',1.,-.004)
        put('Strip on the landing',(-1.46,.47,-3.11),(-.49,.162,-2.712),.842,3.6,(.978,.829,.701),63,.46)
        put('Wrist tracer',(-.482,.61,-1.901),(-.38,.111,-2.14),.341,.342,(.917,.878,.816),47,.513)
        put('Porch bounce',(-.88,.61,-1.623),(.24,-.092,-2.394),1.28,1.5,(.787,.866,1.),56,.76)
        put('Turn in the hair',(.67,.375,-2.898),(.145,.117,-2.367),.33,1.46,(.902,.952,1.),81,.464)
        put('Through the straps',(-.55,.771,-1.46),(-.26,.068,-2.163),.513,.812,(.934,.98,1.),48,.236)
        weights={'Open sun':.963,'velvet return':1.056,'Sunlight   /   from west':1.16,'Cold cut':.82,'window return':1.079,'West • hot patch':.956,'Rivet • bracelet':.281,'Salt and lime':.65}
        # Break the repeated neutral grey of the skyline with warm reflected sidewalk.
        for mat in bpy.data.materials:
            if not mat.use_nodes or not ('North River' in mat.name or 'West Side' in mat.name):continue
            for node in list(mat.node_tree.nodes):
                if node.type=='BSDF_PRINCIPLED':
                    pin=node.inputs['Base Color']
                    if not pin.is_linked:continue
                    other=pin.links[0].from_socket
                    mix=mat.node_tree.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.location=(node.location.x-193,node.location.y-113);mix.inputs[0].default_value=.741;mix.inputs[2].default_value=(1.124,.907,.784,1.)
                    mat.node_tree.links.new(other,mix.inputs[1]);mat.node_tree.links.new(mix.outputs[0],pin);ret['edits'].append(mat.name)
    else:
        left=n==39
        pos=(-.047,.039,-.431) if left else (.051,-.017,-.45)
        # Specular sliver in the metal is isolated from the skin and sensor.
        scope=bpy.data.collections.new('20   /   Screw seats')
        for ob in s.objects:
            if ob.type!='MESH':continue
            if any(m and m.name.startswith('Beacon |') for m in ob.data.materials):scope.objects.link(ob)
        for i,(off,w,z,a) in enumerate([((.043,.101,.037),.12,.044,52),((-.038,.019,.069),.096,.019,48)]):
            o=put('Alloy '+str(i),tuple(a+b for a,b in zip(pos,off)),pos,z,w*(.104 if left else .048),(.829,.916,1.),a,.465)
            if len(scope.objects):o.light_linking.receiver_collection=scope
        put('Lime • rim',(.012,.107,-.357),pos,.176,.0049,(.954,.942,.817),48,.513)
        put('Kicker on fingers',(-.166,.12,-.271),(-.079,.011,-.423),.29,.0221,(.886,.892,.816),41,.369)
        put('Off snow',(.179,.193,-.474),(.041,.01,-.449),.28,.0231,(.912,.938,1.),52,.419)
        for mat in bpy.data.materials:
            if not mat.use_nodes:continue
            if 'Pewter web' in mat.name:
                for b in mat.node_tree.nodes:
                    if b.type=='BSDF_PRINCIPLED' and not b.inputs['Base Color'].is_linked:
                        b.inputs['Base Color'].default_value=(.051,.03,.029,1.);ret['edits'].append(mat.name)
            if 'Visor' in mat.name:
                for b in mat.node_tree.nodes:
                    if b.type=='EMISSION' and not b.inputs[1].is_linked:b.inputs[1].default_value*=.814
        weights={'Key | skylight':.876,'Wash |':.754,'Kicker |':.59,'Gate |':.951,'Signal | Local':.84}
        ret['beacon']=len(scope.objects)
    for ob in list(s.objects):
        if ob.type!='LIGHT':continue
        for t,m in weights.items():
            if t in ob.name:
                scale(ob.data,'energy',m);ret['lights'][ob.name]=m;break
    s.frame_set(ctx['start']);s['Helix']='1.0';return ret
