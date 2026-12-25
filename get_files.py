"""Download the Blender stages and the sound from the GitHub release. Checks every file.

  python3 get_files.py                    everything (about 3 GB)
  python3 get_files.py --shots 40         only the stage that shot 40 needs
  python3 get_files.py --frames 1969      the stage behind a frame
  python3 get_files.py --stages Mask End  by stage name
  python3 get_files.py --sound            only the two sound stems
"""
import argparse, hashlib, json, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FILM = json.loads((ROOT / 'film.json').read_text())
BASE = 'https://github.com/ChetasLua/spider-man-vs-hulk-blender/releases/download/v1.0.0/'


def digest(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def fetch(item):
    dst = ROOT / item['path']
    if dst.is_file() and dst.stat().st_size == item['bytes'] and digest(dst) == item['sha256']:
        return 'have ' + item['path']
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + '.part')
    for attempt in range(5):
        try:
            with urllib.request.urlopen(BASE + dst.name, timeout=60) as r, open(tmp, 'wb') as f:
                for b in iter(lambda: r.read(1 << 20), b''):
                    f.write(b)
            if digest(tmp) != item['sha256']:
                raise OSError('checksum mismatch')
            tmp.replace(dst)
            return 'got  %s (%d MB)' % (item['path'], item['bytes'] / 1e6)
        except OSError as e:
            error = e
            time.sleep(2 ** attempt)
    raise SystemExit('Could not download %s: %s' % (dst.name, error))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--stages', nargs='+', default=[])
    p.add_argument('--shots', nargs='+', type=int, default=[])
    p.add_argument('--frames', nargs='+', type=int, default=[])
    p.add_argument('--sound', action='store_true')
    a = p.parse_args()
    names = set(a.stages) | {s['stage'] for s in FILM['shots']
                             if s['shot'] in a.shots or any(s['first'] <= f <= s['last'] for f in a.frames)}
    unknown = names - {s['stage'] for s in FILM['shots']}
    if unknown:
        raise SystemExit('Unknown stage: ' + ', '.join(sorted(unknown)))
    everything = not names and not a.sound
    todo = [f for f in FILM['files'] if everything or Path(f['path']).stem in names or (a.sound and f['path'].startswith('audio/'))]
    print('%d files, %.1f GB' % (len(todo), sum(f['bytes'] for f in todo) / 1e9), flush=True)
    with ThreadPoolExecutor(3) as pool:
        for line in pool.map(fetch, todo):
            print(line, flush=True)


if __name__ == '__main__':
    main()
