"""Make OBJECT and CAMERA slots independent without changing sample values.
Some earlier stages packed both into one layered Action. Keep the original on unedited takes.
"""
import bpy
def apply(s,ctx):
    audit=[]
    for ob in s.objects:
        if ob.type!='CAMERA':continue
        for item in (ob,ob.data):
            ad=item.animation_data
            if not ad or not ad.action or len(ad.action.slots)<2:continue
            a=ad.action;own=ad.action_slot
            ident=own.identifier
            times=[ctx['start'],(ctx['start']+ctx['end'])//2,ctx['end']]
            b=a.copy()
            for slot in list(b.slots):
                if slot.identifier!=ident:b.slots.remove(slot)
            assert len(b.slots)==1
            b.name='Track   |   '+item.name+' : '+own.target_id_type
            ad.action=b;ad.action_slot=b.slots[0]
            props=sorted(set(z.data_path for z in b.fcurves))
            audit.append([item.name,ident,props,len(b.fcurves)])
    bpy.context.view_layer.update()
    print('NATIVE_SPLIT',audit,flush=True)
    return audit
