"""Residual light cues for physically matched luminaires after low-resolution metering.
Fresh solve before each install. This changes only energy, not image structure."""
from pathlib import Path
import json,sys,os
def trim(name):
    file=Path('critique/Cues')/(name+'.json');data=json.loads(file.read_text())
    if data.get('trim_batch'):return
    groups=data['luminaire_groups']
    for cut in data['cuts']:
        step=cut['cut'];ev=0
        def fade(q,factor):
            for key,g in groups.items():
                if any(q in label for label in g):
                    cut['light_scale'][key]=round(float(cut['light_scale'].get(key,1))*factor,5)
        if name=='Pressure':
            if step in (63,65):
                fade('Broken ramp',.24);fade('Knuckle blade',.24);fade('Dust return',.061)
                fade('Back   /',.79);ev=-.38
            elif step==62:fade('Dust return',.53)
            elif step==64:ev=-.08
        if name in ('Snarl','Resolve'):
            fade('Cold return',.15);fade('Wet edge',.39);fade('Seam',.18);fade('brow rake',.89)
            fade('Through spill',1.37);fade('Stone fill',.73);fade('Window line',1.38);fade('Top •',.61)
            fade('Dental wash',.49);fade('Shoulder edge',.64)
            # Fine two-axis adjustment in units of the sensor width.
            cut['shift'][0]-=.025 if name=='Snarl' else .023
            cut['shift'][1]-=.005
            ev=.026
        cut['ev']={k:round(float(v)+ev,6) for k,v in cut['ev'].items()}
    data['trim_batch']='Silver 3';file.write_text(json.dumps(data,ensure_ascii=False,indent=1))
if __name__=='__main__':
    for name in sys.argv[1:]:trim(name)
