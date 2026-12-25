import bpy,sys,os
for name in ['Inversion','Breakout','Lattice','Snarl','Resolve']:
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath('studio/Remaster/'+name+'.blend'),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    print('WHO',name)
    if name in ('Snarl','Resolve'):
        for ob in s.objects:
            if ob.type=='MESH' and any(m and ('H2.1' in m.name or 'Silk' in m.name) for m in ob.data.materials):
                print('SET',ob.name,ob.data.name,len(ob.data.vertices),[round(x,3) for x in ob.dimensions],[round(x,3) for x in ob.matrix_world.translation],ob.parent and ob.parent.name)
        continue
    def note(o):
        return (o.name,o.data.name,len(o.data.splines[0].points) if o.data.splines else 0,o.parent and o.parent.name)
    print('INFO',len([o for o in s.objects if o.type=='CURVE']),[note(o) for o in s.objects if o.type=='CURVE'][:5])
    print('SET',[(o.name, o.type) for o in s.objects if any(n in o.name.lower() for n in ['trophy','redirection','retrieve','arrest','counterpull','level 28','transmitter'])][:13])
    if name=='Inversion':print('SET',[(o.name,o.type) for o in s.objects if any('stretched' in (sl.material.name.lower() if sl.material else '') for sl in o.material_slots)][:16])
