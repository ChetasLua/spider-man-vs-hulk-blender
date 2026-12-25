"""Build the release guide and shot index from the sealed audit and critic returns."""
import json,os,math
from pathlib import Path
base=Path(__file__).resolve().parents[1];os.chdir(base)
qa=Path('critique')
def load(name):return json.loads((qa/name).read_text())
def pair(a,b,k,dec=3):
    return f"{a[k]:.{dec}f} | {b[k]:.{dec}f}"
def write(path,lines):Path(path).write_text('\n'.join(lines)+'\n')
def main():
    before=load('Before_overall.json');after=load('Revised_overall.json');tests=load('Verification.json')
    stages=load('Full_3D_audit.json');project=tests['project'];n=stages['stats']
    assert len(stages['stages'])==project['stage_files']==34
    assert not any(stages['excluded'].values()) and tests['movie_sha256']
    a=load('Before_shots.json');b=load('Revised_shots.json');plan=json.loads(Path('analysis/shots.json').read_text())[:69]
    clips=stages['conform'];assert len(clips)==74
    uhd=load('UHD_samples.json')
    wf=load('NativeWitness/Witness.json');w=wf['tests']
    assert wf['master_sha256']==stages['sha256']==tests['master_sha256']
    better=sum(b[t]['mae']<a[t]['mae'] for t in b)
    pc=100*(before['mae']-after['mae'])/before['mae']
    bad=[v['frame'] for v in w if v['review']]
    items=[]
    for key,label in [('Final','Still pairs'),('Motion','Four-frame sequences'),('Detail','Unscaled detail crops')]:
        x=load(f'Screening/{key}/Review.json')
        items.append(f'| [{label}](../critique/Screening/{key}/Review.json) | {x["correct_reference"]} / {x["interleaved"]} | {x["controls_correct"]} / {x["controls"]} |')
    lines=['# Spider-Man vs Hulk · Native 3D', '',
        '[Watch the updated 4K cut](Performance_Cut_4K.mp4) · [Open the matching Blender timeline](Full_3D_Performance.blend) · [Compare with the source](../critique/Compare_Performance.html) · [See the 3D camera moves](Camera_Studies_4K.mp4)', '',
        '## Recommended edition · Performance', '',
        'The last review led to a new Hulk close-up in shot 66. The [56-frame insert](Shot_66_Performance_4K.mp4) replaces frames 3132–3187, starting at 02:10.589. The [updated master](Full_3D_Performance.blend) links 33 stages in **studio/Remaster** and one in **critique/Alternates**, so keep all three folders in place. Open [Performance.blend](../critique/Alternates/Performance.blend) directly to work on the face. The new master opens at 3143 so the changed shot is easy to find. Go to frame 1 for the beginning.', '',
        'The blind close-up reviewer preferred the new performance in 8/8 triplets and correctly picked the source in 8/8. [Compare six moments](../critique/Alternates/After66.jpg) or [read the observations](../critique/Critic_Notes.md). The change is limited to one shot. Its luma error went from 13.35 to 13.17 and its structural similarity from 0.4844 to 0.5004. [Shot measurements](../critique/Alternates/Metrics66.json) · [All shots](../critique/Performance_shots.json) · [Full cut](../critique/Performance_overall.json)', '',
        'The alternate edit was reopened and [audited in Blender](../critique/Full_3D_Performance_audit.json). Both versions use Blender-rendered pictures and Blender encoding. The two independently encoded picture streams were joined at keyframes without transcoding. [Full-resolution decoded hashes](../critique/Alternates/Conform66.json) confirmed all 3,521 unaffected pictures are identical to the scored Blender cut and all 56 replacements match the new render. [Master frame check](../critique/Alternates/Performance_check.json) · [Scene audit script](Audit_performance.py) · [38 file hashes](Performance_SHA256.txt). From the revision2 folder: `shasum -a 256 -c delivery/Performance_SHA256.txt`.', '',
        '## Scored edition · earlier full cut', '',
        '[Watch the scored cut](Native_Remaster_4K.mp4) · [Open its Blender timeline](Full_3D.blend) · [Compare both clips](../critique/Compare.html) · [See all 69 shots](../critique/Shot_Report.md)', '',
        'The following instructions, blind tests and statistics cover the scored edition unless specified. The two editions have identical timing and picture dimensions.', '',
        '**This is a 3D reconstruction, not a 1:1 match.** It keeps the supplied timing and cut order. The face and hand sculpts, body silhouettes, contact poses, motion blur, practical lights, smoke and destruction still differ. A single viewpoint does not specify an entire environment or the backs of the models.', '',
        f'**Picture:** {tests["movie"]["seconds"]:.3f} seconds · 3840 × 2160 · H.264 · 24000/1001 fps · silent. Frames 1–3453 contain the action; 3454–3577 preserve the reference’s closing black hold. The widescreen picture is letterboxed within UHD.', '',
        '## Open and edit','',
        '1. Keep the **delivery** and **studio** folders together under the same parent. The 34 stage files under [studio/Remaster](../studio/Remaster/) are linked by relative path. The master does not need any video, reference, Python module or external texture to render.',
        f'2. Use Blender {stages["blender"]}. For the complete 74-strip timeline, open **Full_3D.blend** in the Video Sequencer. It links the original scenes, not proxies. Open a single stage instead for faster work. The full background audit peaked at {stages["peak_rss_mb"]/1024:.1f} GiB of process memory.',
        '3. Open a stage directly, use the original timeline frame number and switch to the active camera (Numpad 0). Edit the armature, lens, set or lights in that stage. Work on a copy to preserve the checksum set. Save the stage and reopen the master to see changes. F12 renders the selected frame on the configured device. Use the MP4 for real-time playback.',
        '4. Re-rendering the master at its native 32-sample stage settings can differ slightly from the viewing copy. The latter uses the farm’s denoised Cycles PNG renders and Blender’s video sequencer, with a fixed RGB curve and saturation adjustment per shot. The linked timeline approximates individual AgX views with calibrated curves.',
        '', '## Inspect the geometry','',
        '[Moving-camera clay proof](Camera_Studies_4K.mp4) · [Camera and clay tests](../critique/OffAxis/NativeProof.jpg) show the same poses from different viewpoints. Try [Recovery](../studio/Remaster/Recovery.blend) at frame 496, [Catch](../studio/Remaster/Catch.blend) at 1163, [Gravity](../studio/Remaster/Gravity.blend) at 2309 or [Hammer](../studio/Remaster/Hammer.blend) at 2933.',
        '',f'The reopened [scene audit](../critique/Full_3D_audit.json) counted {n["meshes"]:,} mesh datablocks, {n["vertices"]:,} vertices, {n["rigs"]} armatures, {n["bones"]:,} bones, {n["cameras"]} cameras and {n["lights"]} lights across the linked files. These are datablock counts, not unique characters. It found no movie clips, non-scene strips, texture images, image shader nodes, UV projection modifiers or audio.',
        '', 'To repeat the inspection, open the master and run the [read-only Blender auditor](Audit_native.py) in Blender’s Text Editor. The file also gives a background command. It checks the loaded scene, linked stages and strip types without rendering.', '', 'Source pixels appear in comparison material only. The supplied video was used for measurements and review. The viewer reads it separately from the Downloads folder. If the file has moved, select it using **Local files & playback**. A/B/S switch layouts, the arrow keys step one frame and [ / ] navigate shots.',
        '', '## Did the reviewers distinguish them?', '',
        'Each test used a separate blind AI reviewer. For a real pair the task was to pick the reference. Control pairs contained two copies of one image or sequence. The numbers below count correct identifications, **not** similarity percentages. The still and motion tests use reduced previews; detail uses 680 × 358 crops at native pixel scale. Movement was judged from sequences of four stills, not real-time playback.', '',
        '| Set | Reference identified | Control identified |','|:--|--:|--:|',*items,
        '', '[Read the observations](../critique/Critic_Notes.md) · [See the shot-by-shot results](../critique/Shot_Report.md)', '',
        '## Picture measurements', '',
        '| Across the action | Earlier 3D | This cut |','|:--|--:|--:|',
        f'| Mean absolute luma error / 255 ↓ | {pair(before,after,"mae")} |',
        f'| Structural similarity ↑ | {pair(before,after,"ssim",4)} |',
        f'| Temporal difference error ↓ | {pair(before,after,"temporal")} |', '',
        f'{"Lower" if pc>=0 else "Higher"} average luma error by {abs(pc):.1f}%. {better} of 69 shots improved on this measure. All 3,453 action frames were evaluated on aligned 480 × 200 proxies; structural and temporal tests use 240 × 100. Both sides use the same crop and scale; no image alignment or time shift was applied. Neither metric proves likeness. Separately, 69 full-aperture frame samples averaged {uhd["means"]["luma_mae"]:.2f}/255 luma error at 3840 × 1600.',
        '', '## Technical checks', '',
        f'**{tests["status"]}.** See [verification](../critique/Verification.md) and [file hashes](SHA256.txt). Run `shasum -a 256 -c delivery/SHA256.txt` in the revision2 folder before changing the project.',
        '', f'The master was reopened and rendered at {len(w)} independent witness frames. Mean RGB difference vs decoded viewing copy at 480 × 200: {sum(v["mae_rgb"] for v in w)/len(w):.2f}/255. Witness flags: {", ".join(map(str,bad)) or "none"}. See [first five](../critique/NativeWitness/Comparison_01.jpg), [last five](../critique/NativeWitness/Comparison_02.jpg) and the [measurements](../critique/NativeWitness/Witness.json). This checks the edit against the viewing copy, **not** against the source.',
        '', '[Frame provenance](../critique/Negative/Ledger.jsonl) · [Camera-original hashes](../critique/Negative/CameraOriginals.jsonl) · [Tone curves](../critique/Negative/Trim.json) · [Reference measurements](../critique/Revised_overall.json)',
        '', 'The internal work folders, experiments and earlier comparison sheets are not part of the delivered scene. An alternate opening light and cloth study is saved separately as [Daybreak](../critique/Alternates/Daybreak.blend).']
    write('delivery/Start_Here.md',lines)
    index=['# Shot index · Spider-Man vs Hulk','', '[Shot 66 · updated comparison](Compare_Performance.html#f3143) · [New performance stage](Alternates/Performance.blend). The table below refers to the earlier scored edition. All other shots are unchanged.', '',
            '[Back to the guide](../delivery/Start_Here.md) · [Synchronized player](Compare.html) · [Frame data](Revised_frames.csv) · [UHD samples](UHD_samples.json)', '',
            'Select a title to open the comparison on its hero frame. Select a stage to edit it directly in Blender. The same stage can supply more than one shot. Frame numbers are inclusive, indexed from 1. The MAE columns compare the earlier and revised 3D versions with the supplied film. Lower is closer. The last column links to the rendered comparison sheet.',
            '', '| Shot | Frames | Title | Blender | MAE before → now | SSIM | Sheet |', '|---:|:---|:---|:---|---:|---:|:---|']
    for entry in plan:
        i=entry['id'];hero=entry['hero'];j=str(i);prev=a[j];now=b[j];page=1+(i-1)//6
        names=list(dict.fromkeys(g['stage'] for g in clips if g['shot']==i))
        assert names and any(g['frame_in']<=hero<=g['frame_out'] for g in clips if g['shot']==i)
        links=' · '.join(f'[{n}](../studio/Remaster/{n}.blend)' for n in names)
        index.append(f'| {i:02d} | {entry["start"]}–{entry["end"]} | [{entry["title"]}](Compare.html#f{hero}) | {links} | {prev["mae"]:.1f} → {now["mae"]:.1f} | {now["ssim"]:.3f} | [F{hero:04d}](Review/Board_{page:02d}.jpg) |')
    index+=['','Frames 3454–3577: [closing black hold](Compare.html#f3454).']
    write('critique/Shot_Report.md',index)
    print('BOOK',len(index),len(lines),better,pc,flush=True)
if __name__=='__main__':main()
