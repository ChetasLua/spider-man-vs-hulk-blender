"""Turn rendered frames into the finished film: grade, lens softness, grain, letterbox, sound.

  python3 finish.py                          frames/ -> out/film.mp4 (needs every frame)
  python3 finish.py --shots 40 --out s40.mp4 one shot, with its piece of the sound
  python3 finish.py --stills out/stills      graded PNGs of whatever frames are there

Every number comes from film.json. Any render scale works.
Needs numpy, opencv-python and ffmpeg (or the imageio-ffmpeg package).
"""
import argparse, json, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent
FILM = json.loads((ROOT / 'film.json').read_text())
FPS = '24000/1001'
LUMA = np.array([.2126, .7152, .0722], 'f4')


def ffmpeg():
    exe = shutil.which('ffmpeg')
    if exe:
        return exe
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def member(v, red):
    """How much each pixel belongs to the suit red, or to the olive skin."""
    r, g, b = v[..., 0], v[..., 1], v[..., 2]
    if red:
        x = ((r - np.maximum(g, b)) / np.maximum(r, .02) - .30) / .32
    else:
        d = np.maximum(g, .02)
        x = (np.minimum((g - r) / d + .02, (g - b) / d) - .03) / .16
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x) * np.clip((v.max(-1) - .05) / .12, 0, 1)


def grade(rgb, t):
    """Saturation, one tone curve per channel, then two small hue-limited trims."""
    y = (rgb * LUMA).sum(-1, keepdims=True)
    x = np.clip(y + t['saturation'] * (rgb - y), 0, 1)
    v = np.stack([np.interp(x[..., i], t['x'], t['rgb'][i]) for i in range(3)], -1).astype('f4')
    for red, main, key in ((True, 0, 'red'), (False, 1, 'olive')):
        gain, p, q = t['secondary'][key]
        a, b = [i for i in range(3) if i != main]
        w, base, u = member(v, red), v[..., main], v.copy()
        u[..., main] = base * (1 + w * gain)
        u[..., a] = v[..., a] + w * base * p
        u[..., b] = v[..., b] + w * base * q
        v = np.clip(u, 0, 1)
        if red:                                       # keep the red from turning pink
            v[..., 2] -= w * np.maximum(v[..., 2] - t['secondary']['red_blue_over_green'] * v[..., 1], 0)
    return v


def finish(path, shot, frame):
    img = cv2.imread(str(path))
    if img is None:
        raise SystemExit('Cannot read ' + str(path))
    x = img[..., ::-1].astype('f4') / 255
    h, w = x.shape[:2]
    k = w / 3840
    keep = min(h, round(1604 * k / 2) * 2)            # the picture gate
    z = (h - keep) // 2
    x = grade(x[z:z + keep], shot['grade'])
    s = shot['softness'] * k
    if s >= .25:
        x = cv2.GaussianBlur(x, (0, 0), s, borderType=cv2.BORDER_REPLICATE)
    if shot['grain'] > .1:
        n = np.random.default_rng(frame).standard_normal((keep, w), 'f4')
        x = x + (cv2.GaussianBlur(n, (0, 0), .6) * shot['grain'] * 2.1 / 255)[..., None]
    H = round(w * 9 / 16 / 2) * 2
    out = np.zeros((H, w, 3), 'f4')
    z = (H - keep) // 2
    out[z:z + keep] = np.clip(x, 0, 1)
    return (out * 65535 + .5).astype('<u2')


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--frames', default='frames')
    p.add_argument('--shots', nargs='+', type=int)
    p.add_argument('--out', default='out/film.mp4')
    p.add_argument('--stills', help='write graded PNGs to this folder instead of a movie')
    p.add_argument('--crf', type=int, default=16)
    p.add_argument('--threads', type=int, default=4)
    a = p.parse_args()
    src = Path(a.frames)
    jobs = [(src / ('%04d.png' % f), s, f) for s in FILM['shots'] if not a.shots or s['shot'] in a.shots
            for f in range(s['first'], s['last'] + 1)]
    if a.stills:
        out = Path(a.stills)
        out.mkdir(parents=True, exist_ok=True)
        jobs = [j for j in jobs if j[0].is_file()]
        for path, s, f in jobs:
            cv2.imwrite(str(out / path.name), (finish(path, s, f) / 257 + .5).astype('u1')[..., ::-1])
        print('STILLS', len(jobs), out)
        return
    gone = [f for path, _, f in jobs if not path.is_file()]
    if gone:
        raise SystemExit('%d frames are not rendered yet, first: %d' % (len(gone), gone[0]))
    first, last = jobs[0][2], jobs[-1][2]
    if last - first + 1 != len(jobs):
        raise SystemExit('The shots must follow each other')
    tail = FILM['black_tail'] if last == FILM['action_frames'] else 0
    probe = finish(*jobs[0])
    H, W = probe.shape[:2]
    cmd = [ffmpeg(), '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb48le', '-s', '%dx%d' % (W, H), '-r', FPS, '-i', '-']
    stems = [ROOT / 'audio' / n for n in ('Score_print.wav', 'Effects_print.wav')]
    if all(q.is_file() for q in stems):
        at = '%.6f' % ((first - 1) * 1001 / 24000)
        for q in stems:
            cmd += ['-ss', at, '-i', str(q)]
        cmd += ['-filter_complex', '[1:a][2:a]amix=inputs=2:normalize=0[a]', '-map', '0:v', '-map', '[a]', '-c:a', 'aac', '-b:a', '320k',
                '-t', '%.6f' % ((len(jobs) + tail) * 1001 / 24000)]
    else:
        print('No sound files in audio/, the movie will be silent. Run: python3 get_files.py --sound')
    cmd += ['-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709', '-c:v', 'libx264', '-preset', 'medium', '-crf', str(a.crf),
            '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv', '-movflags', '+faststart', a.out]
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = max(1, a.threads)
    with ThreadPoolExecutor(n) as pool:
        for i in range(0, len(jobs), n):
            for q in pool.map(lambda j: finish(*j), jobs[i:i + n]):
                enc.stdin.write(q.tobytes())
            if i % (n * 24) == 0:
                print('frame', jobs[i][2], flush=True)
    black = np.zeros_like(probe).tobytes()
    for _ in range(tail):
        enc.stdin.write(black)
    enc.stdin.close()
    if enc.wait():
        raise SystemExit('ffmpeg failed')
    print('MOVIE', a.out, len(jobs) + tail, 'frames')


if __name__ == '__main__':
    main()
