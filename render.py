"""Render frames of the film with Blender.

  blender -b --factory-startup -P render.py -- --frames 2737
  blender -b --factory-startup -P render.py -- --shots 5 40 --scale 50
  blender -b --factory-startup -P render.py                      (the whole film, 3,453 frames at 4K)

Options
  --frames 100 200-240   frame numbers and ranges
  --shots 5 40           shot numbers, see film.json
  --scale 25             percent of 4K, default 100
  --samples 16           Cycles samples per pixel, default 16
  --device auto          auto, optix, cuda, hip, metal, oneapi or cpu
  --out frames           output folder
Frames that already exist are skipped, so you can stop and start again, or split the work over machines.
"""
import bpy, sys, json, time, argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FILM = json.loads((ROOT / 'film.json').read_text())


def wanted(a):
    if not a.frames and not a.shots:
        return set(range(1, FILM['action_frames'] + 1))
    out = set()
    for item in a.frames or []:
        lo, _, hi = item.partition('-')
        out |= set(range(int(lo), int(hi or lo) + 1))
    for s in FILM['shots']:
        if s['shot'] in (a.shots or []):
            out |= set(range(s['first'], s['last'] + 1))
    return out


def pick_device(want):
    prefs = bpy.context.preferences.addons['cycles'].preferences
    order = ['OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'] if want == 'auto' else [want.upper()]
    for kind in order:
        if kind == 'CPU':
            break
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.refresh_devices()
        on = [d for d in prefs.devices if d.type == kind]
        for d in prefs.devices:
            d.use = d.type == kind
        if on:
            return 'GPU', kind + ' ' + ', '.join(d.name for d in on)
    if want not in ('auto', 'cpu'):
        raise SystemExit('No %s device found' % want)
    return 'CPU', 'CPU'


def setup(scene, samples, scale, device):
    """The settings used for the finished film."""
    r, c = scene.render, scene.cycles
    r.engine = 'CYCLES'
    c.device = device
    c.samples = samples
    c.use_adaptive_sampling = samples > 10
    c.adaptive_threshold = .012
    c.adaptive_min_samples = min(8, samples)
    c.use_denoising = True
    c.denoiser = 'OPENIMAGEDENOISE'
    c.denoising_use_gpu = device == 'GPU'
    c.denoising_prefilter = 'FAST'
    c.denoising_quality = 'HIGH'
    c.use_auto_tile = False
    c.max_bounces = min(max(2, c.max_bounces), 3)
    c.glossy_bounces = min(2, c.glossy_bounces)
    c.diffuse_bounces = 1
    if scene.name.startswith(('67', '69')):          # glass and eye close-ups
        c.max_bounces = max(5, c.max_bounces)
        c.glossy_bounces = 3
    r.use_sequencer = False
    r.use_persistent_data = True
    r.resolution_percentage = scale
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.color_depth = '8'
    r.use_file_extension = True
    r.use_stamp = False
    r.compositor_device = device


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--frames', nargs='+')
    p.add_argument('--shots', nargs='+', type=int)
    p.add_argument('--scale', type=int, default=100)
    p.add_argument('--samples', type=int, default=16)
    p.add_argument('--device', default='auto')
    p.add_argument('--out', default='frames')
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    need = wanted(a)
    todo = {}
    for s in FILM['shots']:
        for f in range(s['first'], s['last'] + 1):
            if f in need and not (out / ('%04d.png' % f)).is_file():
                todo.setdefault(s['stage'], []).append(f)
    missing = [t for t in todo if not (ROOT / 'studio/Stages' / (t + '.blend')).is_file()]
    if missing:
        raise SystemExit('Missing stages: %s\nRun: python3 get_files.py --stages %s' % (', '.join(missing), ' '.join(missing)))
    print('FRAMES', sum(map(len, todo.values())), 'STAGES', len(todo), flush=True)
    for stage, frames in todo.items():
        bpy.ops.wm.open_mainfile(filepath=str(ROOT / 'studio/Stages' / (stage + '.blend')), load_ui=False, use_scripts=False)
        scene = next(s for s in bpy.data.scenes if s.get('Take ID') == stage)
        bpy.context.window.scene = scene
        device, name = pick_device(a.device)
        setup(scene, a.samples, a.scale, device)
        print('STAGE', stage, len(frames), 'frames on', name, flush=True)
        for f in frames:
            t = time.time()
            part = out / ('part_%04d.png' % f)
            scene.frame_set(f)
            scene.render.filepath = str(part)
            bpy.ops.render.render(scene=scene.name, write_still=True)
            part.replace(out / ('%04d.png' % f))
            print('FRAME', f, 'stage', stage, '%.1f s' % (time.time() - t), flush=True)
    print('DONE', out, flush=True)


try:
    main()
except SystemExit:
    raise
except BaseException:
    import traceback
    traceback.print_exc()
    sys.exit(1)
