"""An exhausted gauntlet breaks a contact under the window; shafts of sky graze
the rubble. Camera and negative lighting only, with all effects in the 3D set."""
import bpy,random,math
from mathutils import Vector
from keyring import card,scale,appearance
from lab import SHOTS
def burnt(s,group,report):
    r=random.Random(204)
    def incandescent(tag,hue,w):
        m=bpy.data.materials.new('17   /   '+tag);m.use_nodes=True
        tree=m.node_tree;tree.nodes.clear()
        e=tree.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(*hue,1.)
        target=tree.nodes.new('ShaderNodeOutputMaterial');target.location=(255,0)
        tree.links.new(e.outputs[0],target.inputs[0])
        for f,q in [(2806,.16),(2808,.82),(2810,.26),(2811,.31),(2813,.829),(2814,1.),(2815,.31),(2816,.71),(2818,.052),(2819,.341),(2821,.027),(2823,.07),(2824,.0)]:
            e.inputs[1].default_value=w*q;e.inputs[1].keyframe_insert('default_value',frame=f)
        return m
    amber=incandescent('Copper • molten', (1.,.236,.032),46.)
    blue=incandescent('Plasma • return', (.084,.824,1.),5.6)
    white=incandescent('Magnesium • core', (1.,.65,.318),23.)
    m=s.camera.matrix_world.normalized().copy()
    spot=m@Vector((.481,.317,-1.945))
    def stroke(name,points,w,mat,a,b,travel=None):
        d=bpy.data.curves.new(name,'CURVE');d.dimensions='3D';d.bevel_depth=w;d.bevel_resolution=1;d.use_fill_caps=True
        c=d.splines.new('POLY');c.points.add(len(points)-1)
        for j,p in enumerate(points):
            c.points[j].co=(*(m.to_3x3()@Vector(p)),1.)
            c.points[j].radius=r.uniform(.78,1.21)*(.64 if j in (0,len(points)-1) else 1.)
        o=bpy.data.objects.new(name,d);group.objects.link(o);d.materials.append(mat)
        o.location=spot;appearance(o,a,b)
        if travel:
            for f,h in [(a-1,-.21),(a,.0),((a+b)//2,.48),(b,.9),(b+1,1.12)]:
                o.location=spot+m.to_3x3()@(travel*h+Vector((0.,-.105*h*h,.0)))
                o.keyframe_insert('location',frame=f,group='Hot fallout')
    for i in range(56):
        a=r.randrange(2806,2820);b=min(a+r.randint(2,6),2822)
        p=Vector((r.uniform(-.047,.038),r.uniform(-.019,.023),r.uniform(-.02,.013)))
        v=Vector((r.uniform(-.19,.13),r.uniform(-.173,.126),r.uniform(-.074,.062)))
        stroke('17   /   Spark', [p,p+v*r.uniform(.033,.136)],r.uniform(.00021,.00117),amber if i%6 else white,a,b,v)
    for i in range(14):
        a=r.randint(2809,2816);b=min(a+r.randint(1,4),2823)
        j=i%3;A=Vector((-.082,.028,.0));B=Vector((.067,-.008,-.021));C=Vector((.046,-.032,.011))
        src,dst=((A,B),(B,C),(C,A))[j];line=[src]
        for k in range(1,19):line.append(src.lerp(dst,k/19.)+Vector((r.uniform(-.014,.014),r.uniform(-.012,.013),r.uniform(-.006,.011))))
        line.append(dst);stroke('17   /   Short circuit',line,r.uniform(.00063,.00127),blue,a,b)
    point=card(s,group,59,'Dying lamp',(.481,.317,-1.872),(.483,.263,-1.982),.097,1.,(.128,.85,1.),46,1.,.55,mode='POINT')
    point.data.shadow_soft_size=.066
    for f,v in [(2806,.15),(2809,.043),(2811,.24),(2813,2.6),(2814,2.1),(2815,1.43),(2817,.706),(2822,.18),(2824,0.)]:
        point.data.energy=v;point.data.keyframe_insert('energy',frame=f)
    report.update(arcs=14,metal=56,point=list(spot))
def apply(s,ctx):
    t=ctx['take']
    if t not in ('Aftershock','Hammer') or s.get('Wick'):return {}
    ret={'errors':[],'changes':{}}
    group=bpy.data.collections.new('17   /   The cut above');s.collection.children.link(group)
    for n in ([59,61] if t=='Aftershock' else [62]):
        f=SHOTS[n-1]['hero'];s.frame_set(f);bpy.context.view_layer.update()
        def put(*args):return card(s,group,n,*args)
        c=s.camera
        if n==59:
            burnt(s,group,ret)
            put('Under glass',(-.292,.313,-1.024),(-.047,-.088,-1.723),.522,.28,(.625,.836,1.),87,.525)
            put('Left cuff • strip',(-.68,.211,-1.411),(-.27,.057,-1.754),.177,.42,(.658,.754,.944),56,1.683)
            put('Rim under the nape',(.411,.184,-1.805),(.041,.082,-1.736),.164,.111,(.863,.936,1.),72,.661)
            scale(c.data,'dof.aperture_fstop',.774)
            scale(c.data,'shift_x',1.,-.016)
            scale(c.data,'shift_y',1.,-.012)
            scale(c.data,'lens',1.039)
        if n==61:
            put('Severed armature',(-1.,.338,-1.791),(-.304,-.112,-1.4),.425,2.23,(.803,.944,1.),51,.641)
            put('Ceiling reflector',(-.082,.514,-1.283),(-.097,.096,-1.38),.327,.67,(.835,.89,.946),56,1.8)
            put('North sky through dust',(-1.229,.813,-2.75),(-.614,.254,-2.044),.831,10.5,(.728,.924,1.),59,1.36)
            scale(c.data,'shift_x',1.,-.008)
            scale(c.data,'shift_y',1.,.005)
            scale(c.data,'lens',.975)
            scale(c.data,'dof.aperture_fstop',.691)
        if n==62:
            put('Broken lintel',(-2.137,1.214,-5.614),(-.296,-.056,-4.984),1.497,1.27,(.775,.881,1.),67,.514)
            put('Sill',(-2.935,.162,-4.559),(-1.378,-.42,-5.17),1.29,1.82,(.761,.883,1.),72,1.91)
            put('Right bounce',(.196,.124,-3.01),(-.231,.05,-4.463),1.81,.097,(.751,.913,1.),88,.64)
            scale(c.data,'dof.aperture_fstop',.736)
            scale(c.data,'lens',.987)
            scale(c.data,'shift_x',1.,-.0149)
            scale(c.data,'shift_y',1.,.026)
    for o in list(s.objects):
        if o.type!='LIGHT':continue
        for key,w in [('Rake   /   west sun',.31 if t=='Aftershock' else .199),('Crown   /   Opening',.82),('Bounce   /   aperture',.849),('Window at floor level',1.382),('finger rake',.671),('torn aperture',.925),('61 • second bounce',.742),('blind side',.66),('West / knife through smoke',.306),('West / left rim',.476),('Pressure   /   hair edge',.64),('Wall   /   practical',.473),('Dust return',.734)]:
            if key.lower() in o.name.lower():
                scale(o.data,'energy',w);ret['changes'][o.name]=w;break
    if t=='Hammer':
        # Interleave sandstone, concrete & blue steel into the city's luminous haze
        for mat in bpy.data.materials:
            if not mat.name.startswith('City') or not mat.use_nodes:continue
            j=int(mat.name[-2:]) if mat.name[-2:].isdigit() else 13
            w=[.88,.893,.578,1.13,.48,.642,.94,.517,.899,.621,.844,.674,.873,.696][j%14]
            for nd in mat.node_tree.nodes:
                if nd.type not in ('BSDF_PRINCIPLED','EMISSION'):continue
                for name in ('Emission Color','Color','Base Color'):
                    q=nd.inputs.get(name)
                    if q and not q.is_linked:
                        r,g,b,a=q.default_value
                        q.default_value=(r*w*(.94 if j%3 else 1.061),g*w,b*w*(1.048 if j%3 else .963),a)
    s.frame_set(ctx['start']);bpy.context.view_layer.update();s['Wick']='3.1';return ret
