"""Native mesh, pressure, material and tactile layers for the macro inserts."""
from pathlib import Path
import json,bpy,numpy as np
ART=Path(__file__).resolve().parent
def weights(ob,names,matrix):
    ob.vertex_groups.clear()
    for i,name in enumerate(names):
        group=ob.vertex_groups.new(name=str(name));q=matrix[:,i]
        for v in np.unique(q):
            if v>0:group.add(np.flatnonzero(q==v).tolist(),int(v)/256.,'REPLACE')
def refresh(ob,pts):
    assert len(pts)==len(ob.data.vertices)
    ob.data.vertices.foreach_set('co',pts.astype('f').ravel())
    if 'sculpt_coords' in ob.data.attributes:ob.data.attributes['sculpt_coords'].data.foreach_set('vector',pts.astype('f').ravel())
    ob.data.update()
def build(shot,cast,rigs,timing,poses):
    pkg=np.load(ART/'tailor.npz')
    for j,k,part in [(0,'S','Glove'),(1,'H','Sculpted hand')]:
        for side in ('.R','.L'):
            p=part+side
            ob=cast[j].all_objects[k+'  /  '+p]
            refresh(ob,pkg[p+'/vertices']);weights(ob,pkg[p+'/groups'],pkg[p+'/weights'])
            sub=ob.modifiers.new('Knuckle skin • finish','SUBSURF');sub.levels=0;sub.render_levels=1
            old=cast[j].all_objects[k+'  /  '+('Glove web' if j==0 else 'Nails')+side]
            bpy.data.objects.remove(old,do_unlink=True)
    for name in ['H  /  Moss • body','H  /  Tension • raised veins','H  /  Sage • face']:
        m=bpy.data.materials[name]
        for n in m.node_tree.nodes:
            if n.type=='BUMP':n.inputs['Strength'].default_value*=1.345
    if (ART/'ornaments.npz').exists():ornaments(shot,cast,rigs)
    profile(cast)
def geometry(label,v,f,c,rig,names,w,material):
    m=bpy.data.meshes.new(label);o=bpy.data.objects.new(label,m);c.objects.link(o)
    m.vertices.add(len(v));m.vertices.foreach_set('co',v.astype('f').ravel())
    m.loops.add(len(f)*4);m.loops.foreach_set('vertex_index',f.astype('i').ravel())
    m.polygons.add(len(f));m.polygons.foreach_set('loop_start',np.arange(len(f),dtype='i')*4)
    m.polygons.foreach_set('use_smooth',np.ones(len(f),bool));m.update(calc_edges=True)
    a=m.attributes.new('sculpt_coords','FLOAT_VECTOR','POINT');a.data.foreach_set('vector',v.astype('f').ravel())
    m.materials.append(material);weights(o,names,w)
    o.parent=rig
    mod=o.modifiers.new('Follow skin • dual quaternion','ARMATURE');mod.object=rig;mod.use_deform_preserve_volume=True
    return o
def flat(name,col,rough,spec,metal=0):
    m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*col,1.)
    p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=m.diffuse_color
    p.inputs['Roughness'].default_value=rough;p.inputs['Specular IOR Level'].default_value=spec;p.inputs['Metallic'].default_value=metal
    return m
def ornaments(shot,cast,rigs):
    mats={'web':bpy.data.materials['S  /  Carbon • raised web piping'],
          'nail':flat('H  /  Worn keratin',(.136,.143,.078),.51,.32),
          'fold':flat('H  /  Secondary creases',(.034,.056,.031),.64,.17),
          'bank':bpy.data.materials['H  /  Moss • body'],
          'silk':flat('Web  /  Spent silk',(.087,.103,.112),.45,.33,.115),
          'hair':flat('H  /  Forearm down',(.024,.027,.015),.68,.13)}
    pkg=np.load(ART/'ornaments.npz')
    groups=[]
    for j in (0,1):
        q=bpy.data.collections.new('Insert detail   /   '+('Spider-Man' if j==0 else 'Hulk'))
        cast[j].children.link(q);groups.append(q)
    for i,part in enumerate(json.loads(str(pkg['manifest']))):
        j=part['actor'];label=part['name'];c=groups[j]
        o=geometry(label,pkg[f'{i}/v'],pkg[f'{i}/f'],c,rigs[j],part['groups'],pkg[f'{i}/w'],mats[part['material']])
        if part['material']=='nail':
            sub=o.modifiers.new('Free edge polish','SUBSURF');sub.levels=0;sub.render_levels=1
    tune_surfaces(cast)
def mix(tree,mode,amt,a,b,xy,name):
    n=tree.nodes.new('ShaderNodeMixRGB');n.location=xy;n.label=name;n.blend_type=mode;n.inputs[0].default_value=amt
    tree.links.new(a,n.inputs[1])
    if hasattr(b,'bl_idname'):tree.links.new(b,n.inputs[2])
    else:n.inputs[2].default_value=b
    return n.outputs[0]
def relief(tree,source,normal,strength,depth,where,name):
    b=tree.nodes.new('ShaderNodeBump');b.location=where;b.label=name
    b.inputs['Strength'].default_value=strength;b.inputs['Distance'].default_value=depth
    tree.links.new(source,b.inputs['Height'])
    if normal:tree.links.new(normal,b.inputs['Normal'])
    return b.outputs['Normal']
def noise(tree,source,scale,detail,where,tag):
    tex=tree.nodes.new('ShaderNodeTexNoise');tex.location=where;tex.label=tag
    tex.inputs['Scale'].default_value=scale;tex.inputs['Detail'].default_value=detail;tex.inputs['Roughness'].default_value=.64
    tree.links.new(source,tex.inputs['Vector'])
    return tex.outputs['Fac']
def ramp(tree,sig,col1,col2,lo,hi,where):
    g=tree.nodes.new('ShaderNodeValToRGB');g.location=where
    for v,col,x in zip(g.color_ramp.elements,(col1,col2),(lo,hi)):v.position=x;v.color=(*col,1.)
    tree.links.new(sig,g.inputs['Fac']);return g.outputs['Color']
def prev(node,slot):
    return node.inputs[slot].links[0].from_socket if node.inputs[slot].links else None
def epidermis(m,insert=False):
    tr=m.node_tree;p=tr.nodes.get('Principled BSDF')
    p.location=(572,5);tr.nodes.get('Material Output').location=(925,5)
    c=prev(p,'Base Color');normal=prev(p,'Normal')
    coords=tr.nodes.new('ShaderNodeAttribute');coords.attribute_name='sculpt_coords';coords.location=(-1510,-867)
    spot=noise(tr,coords.outputs['Vector'],182.,3.,(-1250,-886),'Oil glands • irregular tint')
    shade=ramp(tr,spot,(.38,.49,.31),(1.03,1.,.95),.345,.667,(-981,-853))
    c=mix(tr,'MULTIPLY',.52 if insert else .36,c,shade,(108,445),'Pore tint')
    pore=noise(tr,coords.outputs['Vector'],411.,3.6,(-1265,-1230),'Pebbled skin')
    normal=relief(tr,pore,normal,.29 if insert else .245,.00215,(-298,-737),'Follicle breaks')
    glint=ramp(tr,spot,(.323,.323,.323),(.61,.61,.61),.306,.729,(-984,-1192));tr.links.new(glint,p.inputs['Roughness'])
    if insert:
        axes=tr.nodes.new('ShaderNodeAttribute');axes.attribute_name='crease_axes';axes.location=(-1480,-1550)
        wave=tr.nodes.new('ShaderNodeTexWave');wave.location=(-1190,-1610);wave.label='Cross fibre relief'
        wave.wave_type='BANDS';wave.bands_direction='Z'
        for key,value in [('Scale',112.),('Distortion',8.42),('Detail',4.6),('Detail Scale',.893),('Detail Roughness',.718)]:wave.inputs[key].default_value=value
        tr.links.new(axes.outputs['Vector'],wave.inputs['Vector'])
        trace=tr.nodes.new('ShaderNodeAttribute');trace.attribute_name='crease_strength';trace.location=(-785,-1462)
        wet=tr.nodes.new('ShaderNodeMath');wet.operation='MULTIPLY';wet.location=(-544,-1378)
        tr.links.new(trace.outputs['Fac'],wet.inputs[0]);tr.links.new(wave.outputs['Fac'],wet.inputs[1])
        normal=relief(tr,wet.outputs[0],normal,.292,.00091,(91,-729),'Stratum • knuckle relief')
        band=ramp(tr,wet.outputs[0],(.49,.51,.39),(.98,1.,.95),.13,.56,(-567,-1084))
        c=mix(tr,'MULTIPLY',.154,c,band,(327,416),'Crease tints')
        p.inputs['Specular IOR Level'].default_value=.31
    c=mix(tr,'MULTIPLY',.68,c,(.793,.724,.84,1.),(194,766),'Olive mineral tint')
    tr.links.new(c,p.inputs['Base Color']);tr.links.new(normal,p.inputs['Normal'])
def tune_surfaces(cast):
    m=bpy.data.materials['H  /  Moss • body'];macro=m.copy();macro.name='H  /  Hand • crease field'
    epidermis(m);epidermis(macro,True)
    for suffix in ('.L','.R'):
        ob=cast[1].all_objects['H  /  Sculpted hand'+suffix];ob.data.materials[0]=macro
        rig=ob.parent;bone=rig.data.bones['Hand'+suffix]
        q=np.empty((len(ob.data.vertices),3),'f');ob.data.vertices.foreach_get('co',q.ravel())
        axis=np.array(bone.tail_local-bone.head_local);axis/=np.linalg.norm(axis)
        hand_up=np.array([0,-1.,0]);out=np.cross(hand_up,axis);out/=np.linalg.norm(out);out*=1 if suffix=='.L' else -1.
        v=np.einsum('ij,kj->ik',q-np.array(bone.head_local),np.stack([out,hand_up,axis]));assert np.isfinite(v).all()
        attr=ob.data.attributes.new('crease_axes','FLOAT_VECTOR','POINT');attr.data.foreach_set('vector',v.astype('f').ravel())
        a,b,d=v.T
        weight=.13+.67*np.clip((d-.114)*8.,0.,1.)
        weight+=.205*np.exp(-((d-.205)/.043)**2)+.17*np.exp(-((d-.31)/.047)**2)
        attr=ob.data.attributes.new('crease_strength','FLOAT','POINT');attr.data.foreach_set('value',weight.astype('f'))
    lens=bpy.data.materials['S  /  Eye • pearl ceramic'].node_tree.nodes.get('Principled BSDF')
    lens.inputs['Base Color'].default_value=(.276,.43,.489,1.);lens.inputs['Roughness'].default_value=.321
    lens.inputs['Emission Strength'].default_value=.137;lens.inputs['Emission Color'].default_value=(.283,.496,.588,1.)
    red=bpy.data.materials['S  /  Crimson • woven Lycra'];tree=red.node_tree;p=tree.nodes.get('Principled BSDF')
    ambient=prev(p,'Base Color');coord=tree.nodes.new('ShaderNodeAttribute');coord.attribute_name='sculpt_coords'
    coord.location=(-1370,-637);dust=noise(tree,coord.outputs['Vector'],126.,4.,(-1050,-648),'Abrasions • powdered stone')
    patina=ramp(tree,dust,(.265,.246,.261),(.993,.939,.92),.284,.662,(-676,-576))
    layer=mix(tree,'MULTIPLY',.51,ambient,patina,(42,335),'Textile • ground in dust')
    p.location=(312,16);tree.nodes.get('Material Output').location=(639,16);tree.links.new(layer,p.inputs['Base Color'])
    p.inputs['Roughness'].default_value=.563;p.inputs['Sheen Weight'].default_value=.031
    p.inputs['Specular IOR Level'].default_value=.181
def profile(cast):
    if (ART/'gaskets.npz').exists():
        with np.load(ART/'gaskets.npz') as pkg:
            for label in pkg.files:refresh(cast[0].all_objects['S  /  '+label],pkg[label])
    for ob in cast[1].all_objects:
        if not ob.name.startswith('H  /  Hair •'):continue
        v=np.empty((len(ob.data.vertices),3),'f');ob.data.vertices.foreach_get('co',v.ravel())
        z=np.clip((v[:,2]-2.627)/.21,0.,1.);z=z*z*(3.-2.*z)
        v[:,0]*=1.-.049*z;v[:,1]=-.073+(v[:,1]+.073)*(.949+.034*z);v[:,2]-=(.008 if ob.name.endswith("bed") else .0123)*z
        refresh(ob,v)
    for ob in cast[1].all_objects:
        if ob.name!='H  /  Mouth • individual teeth':continue
        shapes=ob.data.shape_keys
        for surface in ([ob.data.vertices]+([q.data for q in shapes.key_blocks] if shapes else [])):
            v=np.empty((len(surface),3),'f');surface.foreach_get('co',v.ravel())
            rows=v.reshape(-1,200,3);c=rows.mean(1,keepdims=True)
            rows[:]=c+(rows-c)*np.array([1.10,1.27,1.29]);rows[:,:,1]-=.00225
            surface.foreach_set('co',v.ravel())
    p=bpy.data.materials['H  /  Ivory'].node_tree.nodes.get('Principled BSDF')
    p.inputs['Emission Color'].default_value=(.194,.202,.148,1);p.inputs['Emission Strength'].default_value=.081
