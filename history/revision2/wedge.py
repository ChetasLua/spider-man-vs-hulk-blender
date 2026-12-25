"""A neutral step wedge for Blender's per-camera display encoding.
Uses only generated numerical neutral samples, never a frame or user material.
The linked native timeline has a single display view, while the standalone stages
have individual looks and exposures. This converts grays through Blender's OCIO
view for an editable, approximate VSE display curve; AgX gamut mapping is not 1D.
"""
import bpy,os,sys,math,json,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];os.chdir(ROOT)
SAMPLE=(0,.012,.024,.038,.057,.079,.102,.126,.154,.188,.23,.278,.33,.392,.464,.55,.65,.756,.875,1.,1.15,1.33,1.56,1.84,2.2,2.65,3.2,3.87,4.7,5.8,7.15,9.)
def lin(x):return ((x+.055)/1.055)**2.4 if x>.04045 else x/12.92
def gather(sc,p):
    v=sc.view_settings
    h=4;w=len(SAMPLE)
    chart=bpy.data.images.new('Numerical neutral ramp only',width=w,height=h,float_buffer=True,alpha=False)
    chart.colorspace_settings.name='Linear Rec.709'
    chart.pixels[:]=[t for x in SAMPLE for t in (lin(x),lin(x),lin(x),1.)]*h
    chart.update();chart.save_render(str(p),scene=sc)
    loaded=bpy.data.images.load(str(p),check_existing=False);loaded.colorspace_settings.name='Non-Color'
    a=list(loaded.pixels[:])
    rgb=[[round(sum(a[4*(w*y+x)+c] for y in range(h))/h,6) for x in range(w)] for c in range(3)]
    bpy.data.images.remove(chart);bpy.data.images.remove(loaded)
    assert rgb[0][0]<.035 and .98<=rgb[0][-1]<=1.,(rgb[0][0],rgb[0][-1])
    return dict(look=v.look,view=v.view_transform,exposure=v.exposure,gamma=v.gamma,x=SAMPLE,rgb=rgb)
def build():
    cases=json.load(open('code/cases.json'))
    output={};prefix=Path('studio/Remaster')
    with tempfile.TemporaryDirectory() as target:
        for n in cases:
            fn=prefix/(n+'.blend')
            bpy.ops.wm.open_mainfile(filepath=str(fn.resolve()),load_ui=False,use_scripts=False)
            s=bpy.context.scene
            assert s['Take ID']==n and s.render.image_settings.file_format=='PNG'
            output[n]=d=gather(s,Path(target)/'calibration.png')
            print('TRANSFER',n,d['view'],d['look'],round(d['exposure'],3),d['gamma'],d['rgb'][0][14:21:2],flush=True)
    Path('critique/DisplayMap.json').write_text(json.dumps(output,indent=1))
    print('CALIBRATED',len(output),flush=True)
if __name__=='__main__':build()
