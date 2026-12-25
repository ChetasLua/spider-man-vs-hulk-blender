import sys,os,bpy,json,time,math,re,numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];os.chdir(ROOT);sys.path.insert(0,str(ROOT/'code'));sys.dont_write_bytecode=True
from lab import openfile,lampconfig,loadmods,audit,atomic,CASES,blocks,select,SHOTS
from mathutils import Vector,Matrix,Quaternion,Euler
from collections import Counter
def seed(t):
    path=Path('../Fight_Native_R2_1232')
    return path/('critique/Alternates/Performance.blend' if t=='Snarl' else 'studio/Remaster/'+t+'.blend')
def vec(v,n=3):return [round(p,n) for p in v]
def opens(t):return openfile(seed(t))

import argparse
def prooftake(t,c,mod,args,frames):
    s=opens(t) if not args.read else openfile(Path(args.read)/(t+'.blend'))
    out=Path(args.root)/args.label;out.mkdir(parents=True,exist_ok=True)
    s.frame_set(c['start']);report=loadmods(s,c,mod);atomic(out/(t+'.json'),report)
    a=audit(s);print('AUDIT',t,a['vertices'],flush=True)
    if args.save:
        from lab import publish
        publish(s,c,Path(args.save)/(t+'.blend'))
    if not frames:return
    gpu=lampconfig(s,args.samples,12,args.pct);print('OPTIX',gpu,flush=True)
    for n in frames:
        dt=time.monotonic();s.frame_set(n);bpy.context.view_layer.update();r=s.render
        r.filepath=str((out/('%04d.png'%n)).resolve())
        bpy.ops.render.render(write_still=True,scene=s.name)
        print('PROOF',n,t,s.camera.name,round(time.monotonic()-dt,2),flush=True)
def run():
    a=argparse.ArgumentParser()
    a.add_argument('--read');a.add_argument('--save');a.add_argument('--label',required=True);a.add_argument('--root',default='work/proof')
    a.add_argument('--mods',default='');a.add_argument('--pct',type=int,default=25);a.add_argument('--samples',type=int,default=6)
    a.add_argument('--takes',nargs='+');a.add_argument('--frames',nargs='*',type=int);a.add_argument('--solo',action='store_true')
    args=a.parse_args(sys.argv[sys.argv.index('--')+1:])
    for t in args.takes or CASES:
        c=CASES[t];frames=[n for n in args.frames if any(b<=n<=e for _,b,e,_ in blocks(c))] if args.frames!=None else select(c,'single' if args.solo else 'check')
        if not args.takes and not frames:continue
        prooftake(t,c,args.mods.split(','),args,frames)
if __name__=='__main__':run()
