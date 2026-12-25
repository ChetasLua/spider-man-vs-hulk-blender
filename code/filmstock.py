"""Shared edit decision and neutral optical gate, no image inputs.
One removable video-sequencer RGB modifier per camera take. Black bars retain the source framing."""
from pathlib import Path
import json,os
SHOTS=json.load(open('analysis/shots.json'))[:69]
def pieces(takes):
    out=[]
    for a in takes:
        for c in SHOTS:
            lo=max(a['first'],c['start']);hi=min(a['last'],c['end'])
            if hi<lo:continue
            out.append(dict(a,source_first=a['first'],source_last=a['last'],first=lo,last=hi,shot=c['id']))
    return out
def lens(strip,source_h,values):
    strip.transform.scale_x=strip.transform.scale_y=1.
    strip.transform.offset_x=strip.transform.offset_y=0.
    strip.crop.min_y=strip.crop.max_y=max(0,(source_h-1604)//2)
    strip.blend_type='REPLACE'
    if not values:return
    strip.color_saturation=float(values['saturation'])
    strip.use_linear_modifiers=False
    modifier=strip.modifiers.new('DI  /  Optical printer','CURVES')
    mapping=modifier.curve_mapping;mapping.initialize()
    for c,points in enumerate(values['rgb']):
        q=mapping.curves[c];q.points[0].location=(0.,float(points[0]));q.points[-1].location=(1.,float(points[-1]))
        for x,y in zip(values['x'][1:-1],points[1:-1]):q.points.new(float(x),float(y))
        for t in q.points:t.handle_type='VECTOR'
    mapping.update()
def readtrim(name):
    return json.load(open('critique/'+name+'/Trim.json'))['shots'] if name else {}
