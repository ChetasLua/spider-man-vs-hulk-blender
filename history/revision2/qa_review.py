"""Offline logic checks, not a browser playback test. Requires quickjs."""
from pathlib import Path
import json,os,re,sys,quickjs
root=Path(__file__).resolve().parents[1];os.chdir(root)
page=Path('critique/Compare.html').read_text()
dataset=json.loads(page.partition('const {plan,segments}=')[2].partition(';\n')[0])
plan=dataset['plan'];segments=dataset['segments']
assert len(plan)==69
shots=json.load(open('analysis/shots.json'))[:69]
cut=json.load(open('code/cut.json'));cases=json.load(open('code/cases.json'))
table={k:n for n,v in cases.items() for k in v['clips']}
true=[table[c['name']] for c in cut for _ in range(c['first'],c['last']+1)]
assert [q['name'] for q in segments for _ in range(q['a'],q['b']+1)]==true
for a,b in zip(plan,shots):
    assert a['n']==b['id'] and a['a']==b['start'] and a['b']==b['end'] and a['a']<=a['hero']<=a['b']
for n in set(true):assert Path('studio/Remaster/'+n+'.blend').is_file(),n
ctx=quickjs.Context()
ids=re.findall(' id="(.*?)"',page)
ctx.eval("""
const ids="""+json.dumps(ids)+""";
const el=(id)=>({id,children:[],classList:{toggle(){}},listeners:{},value:1,
 setAttribute(k,v){this[k]=v},append(v){this.children.push(v)},addEventListener(k,fn){this.listeners[k]=fn},
 play(){this.paused=false;return {catch(){}}},pause(){this.paused=true},readyState:4,currentTime:0,duration:3577*1001/24000,
 videoHeight:2160,videoWidth:3840});
const elements=Object.fromEntries(ids.map(id=>[id,el(id)]));
const document={createElement:k=>el(k),getElementById:k=>elements[k]};
const location={hash:'#f496'},window=el('window');let task=null;
function requestAnimationFrame(fn){task=fn;return 1}
function cancelAnimationFrame(){task=null}
const performance={now:()=>500};
""")
ctx.eval(page.partition('<script>')[2].partition('</script>')[0])
ctx.eval("""
function check(x,m){if(!x)throw Error('Check failed: '+m)}
check(cur===496,'deep link');check(buttons.length===70,'keys');
for(let f=1;f<=3577;f++){
 seek(f);check(fr(a.currentTime)===f&&fr(b.currentTime)===f,''+f);
 check(shot.a<=f&&shot.b>=f,'shot '+f);
 const target=f>3453?'Full_3D':segments.find(z=>z.a<=f&&z.b>=f).name;
 check(by('stage').textContent===target+'.blend','stage '+f);
}
for(let n=0;n<70;n++){
 buttons[n].onclick();check(shot.n===n+1&&cur===plan[n].a,'go '+n);
 by('mark').onclick();check(cur===plan[n].hero,'mark '+n);
}
seek(130);by('loop').onclick();play();driver.currentTime=t(132);task();
check(cur===1&&run&&a.currentTime===b.currentTime,'loop');
halt();by('loop').onclick();by('forth').onclick();check(cur===132,'next');
by('prev').onclick();check(cur===131,'prev');
by('jump').valueAsNumber=2777;by('jump').value='2777';by('jump').onchange();check(cur===2777,'jump');
for(const k of ['a','b','s']){
 window.listeners.keydown({target:{tagName:'BODY'},key:k,preventDefault(){}});
 check(by('view').value===(k==='s'?'ab':k+'Only'),'screen '+k);
}
""")
print('REVIEW_CONTROL_CHECKS_OK',len(plan),len(set(true)),len(true),3577,'seeks; end, cuts, hero frames, loop, A/B, stage links')
