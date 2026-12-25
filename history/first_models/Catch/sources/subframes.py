"""Independent subframe audit: bound hand/foot drift during a renderer's shutter."""
import bpy,sys,json
from mathutils import Vector
from pathlib import Path
r=Path(__file__).resolve().parents[1];s=bpy.context.scene
assert s.frame_start==2667 and s.frame_end==2701
sp=bpy.data.objects['RIG • Spider-Man'];h=bpy.data.objects['RIG • Hulk'];gx=bpy.data.objects['GX | CONTROL']
head=lambda o,name:o.matrix_world@o.pose.bones[name].head
def point(name):
    return gx.matrix_world.inverted_safe()@head(h,name)
s.frame_set(2678)
wrist=point('Hand.R');grip=point('Middle.03.R')
hl=head(h,'Foot.L');hr=head(h,'Foot.R')
s.frame_set(2695);sl=head(sp,'Foot.L')
result={key:[-1.,None] for key in ['Hulk_L_plant','Hulk_R_plant','Spider_Man_L_plant','socket_to_hand','opposing_wrist','middle_tip_root']}
def check(key,f,actual,expected):
    d=(actual-expected).length*1000.
    if d>result[key][0]:result[key]=[round(d,6),f]
samples=0
step=32 if '--fine' in sys.argv else 4
for tick in range(34*step+1):
    f=2667+tick/step
    s.frame_set(int(f),subframe=f-int(f));samples+=1
    check('Hulk_L_plant',f,head(h,'Foot.L'),hl)
    check('Hulk_R_plant',f,head(h,'Foot.R'),hr)
    check('socket_to_hand',f,gx.matrix_world.translation,head(sp,'Hand.R'))
    if f>=2695:check('Spider_Man_L_plant',f,head(sp,'Foot.L'),sl)
    if f>=2676:check('opposing_wrist',f,point('Hand.R'),wrist)
    if f>=2678:check('middle_tip_root',f,point('Middle.03.R'),grip)
out=dict(shutter_samples=samples,description='Maximum drift in mm and its frame, sampled at 1/%d frame.'%step+' Hand locations in GX local coordinates; feet in world coordinates.',checks=result)
print(json.dumps(out,indent=2))
(r/('proofs' if Path(bpy.data.filepath).name=='Catch.blend' else 'scratch')/'subframes.json').write_text(json.dumps(out,indent=2)+'\n')
