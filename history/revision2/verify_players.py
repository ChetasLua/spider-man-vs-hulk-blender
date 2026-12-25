from pathlib import Path
import quickjs,json,os
root=Path(__file__).resolve().parents[1]
os.chdir(root)
sim="""
function elem(id){return {id,readyState:3,currentTime:0,duration:149.190708,videoWidth:3840,videoHeight:2160,addEventListener(){},setAttribute(){},append(){},pause(){},classList:{toggle(){}}}}
const els={},document={createElement:elem,getElementById(id){return els[id]||(els[id]=elem(id))}},window={addEventListener(){}},location={hash:'#f3143'};
function cancelAnimationFrame(){}
"""
check="""
if(cur!==3143||shot.n!==66||plan.length!==70||buttons.length!==70)throw Error('hero');
let previous=null, found=[];
for(let i=1;i<=3577;i++){
 seek(i);
 if(fr(vids[0].currentTime)!==i||fr(vids[1].currentTime)!==i||cur!==i||shot.a>i||shot.b<i)throw Error('clock '+i);
 const link=by('stage').href;
 if(previous!==link)found.push([i,link]);
 previous=link;
}
for(let i=0;i<buttons.length;i++){
 buttons[i].onclick();if(cur!==plan[i].a)throw Error('button '+i);
 by('mark').onclick();if(cur!==plan[i].hero)throw Error('mark '+i);
}
JSON.stringify(found);
"""
for tag in ('','_Performance'):
    html=Path('critique/Compare'+tag+'.html').read_text()
    src=html.split('<script>')[1].split('</script>')[0]
    ctx=quickjs.Context()
    ctx.eval(sim);ctx.eval(src)
    changes=json.loads(ctx.eval(check))
    manifest=json.load(open('critique/Full_3D'+tag+'_audit.json'))
    for frame,fn in changes:
        chosen=(Path('critique')/fn).resolve()
        assert chosen.exists(),fn
        if frame<=3453:
            stage=next(i['stage'] for i in manifest['conform'] if i['frame_in']<=frame<=i['frame_out'])
            assert chosen==Path(manifest['stages'][stage]['path']).resolve(),(frame,fn,stage)
    assert dict(changes)[3132]==('Alternates/Performance.blend' if tag else '../studio/Remaster/Snarl.blend')
    print('PLAYER_OK',tag,3577,'frames / 70 shot starts and heroes /',len(changes),'stage links / 2 clocks')
