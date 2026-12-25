"""Sequence lab stages. The dry render is used for measurement only; final printing always
starts from the newly reopened, re-audited, fully local Blender file. No preview plates.
"""
import os,sys,time,json,argparse,traceback,subprocess
from pathlib import Path
from farm import blender,log,CASES,ROOT
os.chdir(ROOT)
def run(a):
    bad=[];t=time.monotonic()
    for name in a.takes:
        if a.deadline and time.time()>=a.deadline:break
        try:
            phase=time.monotonic();base=Path('work/lab')/name;base.mkdir(parents=True,exist_ok=True)
            opts=['--take',name,'--threads',a.threads,'--scale',a.scale,'--samples',a.samples,'--kind',a.kind]
            if a.classic_mask:opts+=['--classic-mask']
            if a.simple:opts+=['--simple']
            if a.modules is not None:opts+=['--modules',a.modules]
            if a.phase in ('all','build','meter','clean'):
                mode=a.phase if a.phase!='all' else 'build'
                blender('lab',['--mode',mode]+opts,base/(mode+'.log'),a.threads)
                log('STAGE_OK',name,mode,round(time.monotonic()-phase,2))
            if a.phase in ('all','final'):
                if not a.fixed:
                    with (base/'solve.log').open('w') as f:
                        p=subprocess.run([sys.executable,'-u','code/solver.py',name],stdout=f,stderr=subprocess.STDOUT)
                    if p.returncode:raise RuntimeError((name,'meter fitting',(base/'solve.log').read_text()[-500:]))
                options=['--mode','final','--take',name,'--threads',a.threads,'--scale',a.proof_scale,'--samples',a.proof_samples,'--kind',a.show]
                if a.show!='none':options+=['--show']
                else:options[-1]='single'
                blender('lab',options,base/'final.log',a.threads)
                log('FINAL_OK',name,round(time.monotonic()-phase,2),Path('studio/Remaster/'+name+'.blend').stat().st_size)
        except Exception as e:
            traceback.print_exc();bad.append(name);log('BAD',name,str(e)[-460:])
    log('COMPLETED',a.phase,round(time.monotonic()-t,2),'issues',bad)
    if bad:raise SystemExit(1)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--phase',default='all',choices=['meter','clean','all','final','build'])
    p.add_argument('--threads',type=int,default=10);p.add_argument('--deadline',type=int,default=0)
    p.add_argument('--scale',type=int,default=15);p.add_argument('--samples',type=int,default=9)
    p.add_argument('--proof-scale',type=int,default=25);p.add_argument('--proof-samples',type=int,default=8)
    p.add_argument('--show',default='single',choices=['none','single','std','check','dense'])
    p.add_argument('--kind',default='std',choices=['std','single','dense','check'])
    p.add_argument('--modules');p.add_argument('--classic-mask',action='store_true');p.add_argument('--simple',action='store_true');p.add_argument('--fixed',action='store_true')
    p.add_argument('takes',nargs='+',choices=list(CASES))
    run(p.parse_args())
