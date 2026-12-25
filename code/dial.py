"""Non-image, non-parametric lamp operator. Preserves each authored energy envelope.
Colour controls are applied to real lamps, in linear light."""
import json,math,bpy
from pathlib import Path
from lab import blocks
from cues import alter,animated
def apply(s,ctx,table=None):
    if table is None:table=Path('analysis/FocusCoefficients')/(ctx['take']+'.json')
    rec=json.loads(table.read_text());assert rec['take']==ctx['take'];units=rec['shots']
    changed=0;shades=0;keys=0
    for lamp in bpy.data.lights:
        rows={}
        for i,a,b,h in blocks(ctx):
            vals=units.get(str(i),{}).get('gains',{}).get(lamp.name,[1.0]*3)
            for k in range(a,b+1):rows[k]=vals
        if not rows or all(all(abs(x-1.)<.0005 for x in line) for line in rows.values()):continue
        if isinstance(animated(lamp,'energy'),str):continue
        held=bool(animated(lamp,'color'));base=lamp.color[:];gain={};hue={}
        old=None
        for frame,v in sorted(rows.items()):
            rgb=[base[i]*v[i] for i in range(3)]
            lum=max(.035,.25*v[0]+.561*v[1]+.189*v[2])
            mult=lum if held else max(lum,max(rgb))
            gain[frame]=mult
            if not held:hue[frame]=tuple(max(0.,min(1.,c/mult)) for c in rgb)
        result=alter(lamp,'energy',gain)
        if result in ('new','static','adjusted'):changed+=1
        if hue:
            if len(set(hue.values()))==1:lamp.color=next(iter(hue.values()))
            else:
                for k,v in hue.items():
                    if hue.get(k-1)==v and hue.get(k+1)==v:continue
                    lamp.color=v;lamp.keyframe_insert(data_path='color',frame=k,group='R3 / Gaffer');keys+=1
                if lamp.animation_data and lamp.animation_data.action:
                    for fc in lamp.animation_data.action.fcurves:
                        if fc.data_path=='color':
                            for kp in fc.keyframe_points:kp.interpolation='LINEAR'
            shades+=1
    s.frame_set(ctx['start']);bpy.context.view_layer.update()
    return dict(power_lamps=changed,color_lamps=shades,keys=keys,shots=list(units))
