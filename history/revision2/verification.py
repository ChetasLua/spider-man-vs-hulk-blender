"""Independent release checks, executed on the Higgsfield render host.

Run from the revision folder after master.py, project.py and measure.py:
    python3 code/verification.py
Inputs are the linked-project audit, render ledger and this production's own
prints. This test never opens the reference movie. It does not score likeness.
"""
from collections import Counter, deque
from fractions import Fraction
from pathlib import Path
import hashlib
import json
import mmap
import os
import struct
import subprocess

import cv2 as cv
import imageio_ffmpeg
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
MASTER = Path('delivery/Full_3D.blend')
MOVIE = Path('delivery/Native_Remaster_4K.mp4')
QA = Path('critique')
AUDIT = QA / 'Full_3D_audit.json'
NEG = QA / 'Negative'
WORK = Path('work/measure')
WIDTH, HEIGHT = 3840, 2160
ACTION, TAIL = 3453, 124
TOTAL = ACTION + TAIL
RATE = Fraction(24000, 1001)


def require(ok, detail):
    if not ok:
        raise ValueError(str(detail))


def read(path):
    return Path(path).read_text(encoding='utf-8')


def load(path):
    return json.loads(read(path))


def write(path, value):
    path = Path(path)
    tmp = path.with_name('.' + path.name + '.writing')
    tmp.write_text(value, encoding='utf-8')
    tmp.replace(path)


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(4 << 20), b''):
            h.update(block)
    return h.hexdigest()


def inspect_mp4(path):
    """Read the MP4 sample tables, not a rounded FPS string or an FPS guess."""
    with path.open('rb') as fh, mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ) as data:
        def u32(off):
            return struct.unpack_from('>I', data, off)[0]

        def boxes(span):
            pos, end = span
            while pos + 8 <= end:
                length = u32(pos)
                tag = data[pos + 4:pos + 8]
                header = 8
                if length == 1:
                    length = struct.unpack_from('>Q', data, pos + 8)[0]
                    header = 16
                elif length == 0:
                    length = end - pos
                require(header <= length <= end - pos, ('bad MP4 box', tag, pos, length))
                yield tag, (pos + header, pos + length)
                pos += length

        def one(span, tag):
            rows = [s for name, s in boxes(span) if name == tag]
            require(len(rows) == 1, ('missing or duplicate MP4 box', tag))
            return rows[0]

        def runs(span, signed=False):
            p, end = span
            entries = u32(p + 4)
            require(p + 8 + 8 * entries <= end, 'truncated MP4 sample table')
            result = []
            for ix in range(entries):
                count, value = struct.unpack_from('>Ii' if signed else '>II', data, p + 8 + 8 * ix)
                require(len(result) + count <= TOTAL, 'too many MP4 samples')
                result.extend([value] * count)
            require(len(result) == TOTAL, ('MP4 sample count', len(result)))
            return result

        moov = one((0, len(data)), b'moov')
        tracks = []
        videos = []
        for name, tr in boxes(moov):
            if name != b'trak':
                continue
            mdia = one(tr, b'mdia')
            p, _ = one(mdia, b'hdlr')
            handler = data[p + 8:p + 12].decode('ascii', 'replace')
            tracks.append(handler)
            if handler == 'vide':
                videos.append(mdia)
        require(len(videos) == 1 and 'soun' not in tracks, ('expected a single video, no audio', tracks))
        mdia = videos[0]
        p, _ = one(mdia, b'mdhd')
        timescale = u32(p + (20 if data[p] == 1 else 12))
        stbl = one(one(mdia, b'minf'), b'stbl')
        tables = dict(boxes(stbl))
        p, end = tables[b'stsd']
        descriptions = list(boxes((p + 8, end)))
        require(len(descriptions) == 1 and descriptions[0][0] in (b'avc1', b'avc3'), 'not a single H.264 sample description')
        codec, (sample, _) = descriptions[0]
        dims = struct.unpack_from('>HH', data, sample + 24)
        require(dims == (WIDTH, HEIGHT), ('MP4 raster', dims))
        sz = (tables.get(b'stsz') or tables.get(b'stz2'))
        require(sz is not None and u32(sz[0] + 8) == TOTAL, 'wrong number of sample sizes')
        durations = runs(tables[b'stts'])
        if b'ctts' in tables:
            offsets = runs(tables[b'ctts'], signed=data[tables[b'ctts'][0]] == 1)
        else:
            offsets = [0] * TOTAL
        pts, cur = [], 0
        for duration, shift in zip(durations, offsets):
            pts.append(cur + shift)
            cur += duration
        pts.sort()  # Account for B-frame decode order.
        require(cur > 0 and timescale > 0, 'zero MP4 clock')
        actual = Fraction(TOTAL * timescale, cur)
        # Some encoders store an equivalent clock rounded to a nearby rational.
        # Keep its actual fraction in the report, even when the difference is tiny.
        require(abs(float(actual - RATE)) < 1e-4, ('unexpected video rate', str(actual)))
        step = Fraction(cur, TOTAL)
        drift = max(abs(Fraction(t - pts[0]) - i * step) for i, t in enumerate(pts))
        require(drift <= 1 and len(set(pts)) == TOTAL, ('irregular presentation times', str(drift)))
        return dict(codec='H.264', sample_entry=codec.decode(), tracks=tracks, raster=list(dims),
                    frames=TOTAL, timescale=timescale, fps=str(actual), target_fps=str(RATE),
                    exact_rate=actual == RATE, seconds=round(cur / timescale, 6),
                    presentation_frames=len(pts), max_pts_error_ticks=round(float(drift), 6))


def coverage(entries, lo, hi):
    expected = 1
    found = []
    for row in entries:
        start, end = row[lo], row[hi]
        require(start == expected and start <= end <= ACTION, ('timeline gap or overlap', lo, expected, start, end))
        found.extend([row] * (end - start + 1))
        expected = end + 1
    require(expected == ACTION + 1, ('timeline length', lo, expected - 1))
    return found


def project_checks(hashes):
    audit = load(AUDIT)
    require(audit['master'] == MASTER.name and audit['sha256'] == hashes[MASTER], 'native master differs from reopened file')
    require(audit['gate'] == [WIDTH, HEIGHT] and audit['rate'] == [RATE.numerator, RATE.denominator], 'master format')
    require([audit[k] for k in ('action_frames', 'black_tail', 'frames')] == [ACTION, TAIL, TOTAL], 'master length')
    banned = audit['excluded']
    must_check = {'raster_nodes', 'images', 'movie_clips', 'sounds', 'non_scene_strips', 'uv_projection'}
    require(must_check <= set(banned) and not any(banned.values()), ('native exclusions', banned))
    stages = audit['stages']
    cases = load('code/cases.json')
    require(len(stages) == 34 and set(stages) == set(cases), 'unexpected stage set')
    for name, entry in sorted(stages.items()):
        path = Path('studio/Remaster') / (name + '.blend')
        require(entry['path'] == path.as_posix() and path.stat().st_size == entry['bytes'], ('stage path or size', name))
        hashes[path] = digest(path)
        require(hashes[path] == entry['sha256'], ('stage changed since audit', name))

    shots = load('analysis/shots.json')[:69]
    require(len(shots) == 69, 'missing shot metadata')
    shot = coverage(shots, 'start', 'end')
    plans = coverage(load('code/cut.json'), 'first', 'last')
    expected = {alias: name for name, c in cases.items() for alias in c['clips']}
    native = coverage(audit['conform'], 'frame_in', 'frame_out')
    prints = load(NEG / 'Prints.json')
    require(prints['active_frames'] == ACTION and prints['black'] == TAIL, 'incorrect print duration')
    clips = coverage(prints['clips'], 'first', 'last')
    require(len(set(c['name'] for c in prints['clips'])) == len(prints['clips']), 'duplicate print alias')
    ledger = [json.loads(s) for s in read(NEG / 'Ledger.jsonl').splitlines() if s.strip()]
    require(len(ledger) == ACTION, 'incorrect render ledger length')
    workers, samples, cards, shutters = Counter(), Counter(), set(), 0
    for ix, row in enumerate(ledger):
        f = ix + 1
        strip, clip = native[ix], clips[ix]
        name = expected[plans[ix]['name']]
        require(row['frame'] == f and strip['stage'] == name and strip['shot'] == shot[ix]['id'], ('native frame map', f))
        require(row['print'] == clip['name'] and clip['take'] == name and row['source'] == name + '.blend', ('print map', f))
        require(row['scene_sha256'] == clip['scene_sha256'] == stages[name]['sha256'], ('stale print', f))
        require(row['engine'] == 'CYCLES' and row['device'] == 'OPTIX' and row['hardware'], ('unexpected renderer', f))
        require(row['resolution'] == [WIDTH, strip['gate']] and strip['gate'] in (1600, 1604, 1608, HEIGHT), ('gate', f))
        require(row['samples'] in clip['samples'] and row['samples'] > 0, ('sample limit', f))
        workers[str(row['worker'])] += 1
        samples[str(row['samples'])] += 1
        cards.update(row['hardware'])
        shutters += int(row.get('shutter', 0.) > 0)
    return dict(stage_files=len(stages), native_scene_strips=len(audit['conform']), shots=len(shots),
                action_frames=len(ledger), black_tail=TAIL, intermediate_clips=len(prints['clips']),
                device='Cycles / OptiX', hardware=sorted(cards), by_worker=dict(workers),
                by_sample_limit=dict(samples), motion_blur_enabled_frames=shutters, blender=audit['blender'],
                scene_counts=audit['stats'], reopened_audit_exclusions=banned,
                audit_sha256=digest(AUDIT), ledger_sha256=digest(NEG / 'Ledger.jsonl'))


def raw_frames(*, tail_only):
    # Decoding errors are fatal. There is no FPS conversion or output frame cap.
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), '-nostdin', '-loglevel', 'error', '-xerror',
           '-err_detect', 'explode', '-threads', '8']
    if tail_only:
        # A short pre-roll tolerates seek rounding. Only the last 124 frames count.
        cmd += ['-sseof', '-6']
        shape, filters = (HEIGHT, WIDTH, 3), []
    else:
        shape = (200, 480, 3)
        filters = ['-vf', 'crop=3840:1600:0:280,scale=480:200:flags=area:in_color_matrix=bt709:out_range=full']
    cmd += ['-i', str(MOVIE), '-map', '0:v:0', '-an', '-sn', '-filter_threads', '3', *filters,
            '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-']
    buffer = bytearray(int(np.prod(shape)))
    view = np.frombuffer(buffer, dtype=np.uint8).reshape(shape)
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=1 << 20) as proc:
        try:
            while True:
                n = proc.stdout.readinto(buffer)
                if not n:
                    break
                require(n == len(buffer), ('incomplete decoded frame', n, len(buffer)))
                yield view  # Storage reused at the next iteration.
            require(proc.wait() == 0, ('decoder exit', proc.returncode))
        finally:
            if proc.poll() is None:
                proc.kill()


def quantiles(x):
    p = np.percentile(x, [50, 95, 100])
    return {k: round(float(v), 6) for k, v in zip(('median', 'p95', 'max'), p)}


def descriptor(luma):
    # A grade can intentionally alter luminance. Compare both scene structure
    # and local detail after removing the brightness offset and global scale.
    small = cv.resize(luma, (120, 50), interpolation=cv.INTER_AREA).astype(np.float32)
    shape = small - small.mean()
    high = small - cv.GaussianBlur(small, (9, 9), 1.65)
    def unit(x):
        return x.ravel() / max(1.e-7, cv.norm(x))
    return np.concatenate((unit(shape), unit(high)))


def timing(negative, final, contrast):
    """Robust local alignment evidence, not a test of performance realism."""
    lags = list(range(-3, 4))
    distances = np.full((ACTION, len(lags)), np.inf, dtype=np.float32)
    for column, lag in enumerate(lags):
        a, b = max(0, -lag), min(ACTION, ACTION - lag)
        product = np.einsum('ij,ij->i', final[a:b], negative[a+lag:b+lag])
        distances[a:b, column] = np.maximum(0., 1. - 0.5 * product)
    offsets = np.array(lags)[distances.argmin(axis=1)]
    best = distances.min(axis=1)
    same = distances[:, 3]
    valid = contrast >= 3.
    flags = valid & (offsets != 0) & (same - best > .006) & (best < .68 * same)
    suspects = [dict(frame=int(k)+1, preferred_offset=int(offsets[k]),
                     aligned_cost=round(float(same[k]), 6), alternate_cost=round(float(best[k]), 6))
                for k in np.flatnonzero(flags)]
    return dict(method='120x50 centered luma + high-pass cosine cost; compare ±3 frames. '
                'Flag if RMS contrast ≥3, another cost is <68% of the aligned cost and the gap exceeds 0.006.',
                frames=ACTION, eligible=int(valid.sum()), same_best=int(((offsets == 0) & valid).sum()),
                aligned_cost=quantiles(same), alternate_candidates=suspects)


def decode_checks():
    reference = np.load(WORK / 'Negative.npy', mmap_mode='r', allow_pickle=False)
    cached = np.load(WORK / 'Revised.npy', mmap_mode='r', allow_pickle=False)
    for proxy in (reference, cached):
        require(proxy.shape == (TOTAL, 200, 480, 3) and proxy.dtype == np.uint8, 'unexpected measurement proxy')
    features = np.empty((2, ACTION, 12000), dtype=np.float32)
    contrast = np.empty(ACTION)
    mae, motion = [], []
    dark, black, still, freeze, identical, different = [], [], [], [], [], []
    prev = None
    decoded = max_cache_delta = tail_proxy_peak = 0
    for ix, image in enumerate(raw_frames(tail_only=False)):
        decoded = ix + 1
        require(decoded <= TOTAL, 'unexpected trailing frames')
        if decoded % 600 == 0:
            print('QC_DECODE', decoded, flush=True)
        peak_delta = int(cv.absdiff(image, cached[ix]).max())
        if peak_delta:
            different.append(decoded)
            max_cache_delta = max(max_cache_delta, peak_delta)
        if ix >= ACTION:
            tail_proxy_peak = max(tail_proxy_peak, int(image.max()))
            continue
        a = cv.cvtColor(reference[ix], cv.COLOR_BGR2GRAY)
        b = cv.cvtColor(image, cv.COLOR_BGR2GRAY)
        features[0, ix] = descriptor(a)
        features[1, ix] = descriptor(b)
        contrast[ix] = min(float(a.std()), float(b.std()))
        mae.append(float(cv.absdiff(a, b).mean()))
        if int(b.max()) < 11:
            dark.append(decoded)
            if float(a.mean()) > 8 or int(a.max()) > 32:
                black.append(decoded)
        if prev is not None:
            da = float(cv.absdiff(prev[0], a).mean())
            db = float(cv.absdiff(prev[1], b).mean())
            motion.append((da, db))
            if db == 0:
                identical.append(decoded)
            if db < .12:
                still.append(decoded)
                if da > 2.0:
                    freeze.append(decoded)
        prev = (a, b)
    require(decoded == TOTAL, ('decoded frame count', decoded))
    require(max_cache_delta <= 1, ('Revised.npy is stale or the decoder differs', max_cache_delta, different[:8]))
    # Independent second pass, full 3840 x 2160 pixels, all RGB channels, including bars.
    peaks = deque(maxlen=TAIL)
    for frame in raw_frames(tail_only=True):
        peaks.append(int(frame.max()))
    require(len(peaks) == TAIL, 'short tail read')
    require(max(peaks) <= 5 and tail_proxy_peak <= 5, ('non-black closing hold', max(peaks), tail_proxy_peak))
    shifts = timing(features[0], features[1], contrast)
    change = np.asarray(motion)
    return dict(decoded=decoded, proxy_size=[480, 200], compared_action_frames=ACTION,
                cached_proxy_different_frames=len(different), cached_proxy_max_delta=max_cache_delta,
                tail_full_raster_frames=TAIL, tail_peak_rgb_255=max(peaks), tail_proxy_peak=tail_proxy_peak,
                grade_luma_mae_255=quantiles(mae), transitions_including_cuts=len(change),
                mean_luma_change_255_before_after=[round(float(x), 5) for x in change.mean(axis=0)],
                near_black_action=dark, unexpected_black_candidates=black, unchanged_luma=identical,
                low_change_action=still, unexpected_freeze_candidates=freeze,
                thresholds='Near black: peak luma <11; flag if input mean >8 or peak >32. '
                           'Low change: consecutive luma MAE <0.12; flag if corresponding pre-grade change >2.0. '
                           'Tail: final 124 frames must each have peak RGB ≤5/255 over all pixels.',
                timing=shifts)


def summary(info):
    m, p, d = info['movie'], info['project'], info['decode']
    t = d['timing']
    def markers(values):
        if not values:
            return 'none'
        return ', '.join(str(v) for v in values[:12]) + (' …' if len(values) > 12 else '')
    return f"""# Native 3D · delivery verification

**{info['status']}** · {d['decoded']:,} frames decoded · 3840 × 2160 · H.264 · {m['fps']} fps · {m['seconds']:.3f} s · no audio

## Timeline

- {m['presentation_frames']:,} unique presentation times. Maximum deviation from uniform spacing: {m['max_pts_error_ticks']} clock ticks. Target rate: {m['target_fps']}.
- Frames 1–3453: {p['shots']} shots across {p['native_scene_strips']} scene strips. The ledger maps each frame to a matching stage hash and Cycles / OptiX render.
- Frames 3454–3577: all {d['tail_full_raster_frames']} frames checked at full resolution, including the bars. Highest decoded channel: {d['tail_peak_rgb_255']}/255.

## Project integrity

The Blender {p['blender']} reopen audit matches the master and all {p['stage_files']} linked stage files. It lists no raster nodes, external images, movie clips, sounds, non-scene strips or UV projection modifiers. This check verifies the audit against the delivered hashes; it does not rerun Blender.

## Editorial checks

All {d['compared_action_frames']:,} action frames were compared with the pre-grade renders, not the reference film. Full decode vs saved measurement proxy: maximum difference {d['cached_proxy_max_delta']}/255. At 480 × 200, mean frame-to-frame luma change including cuts was {d['mean_luma_change_255_before_after'][0]:.2f} before grading and {d['mean_luma_change_255_before_after'][1]:.2f} after.

- Unexpected dark-frame candidates: {markers(d['unexpected_black_candidates'])}.
- Unexpected hold candidates: {markers(d['unexpected_freeze_candidates'])}.
- Possible offsets in a ±3-frame search: {markers([r['frame'] for r in t['alternate_candidates']])}. {t['eligible']:,} frames had sufficient contrast.

These flags are review prompts, not confirmed errors. Slow moves, static poses and intentional fades can be ambiguous. See Verification.json for cut-independent thresholds and counts. This report does not certify visual identity with the reference.

To verify all {info['checksum_entries']} transferred files, run **shasum -a 256 -c delivery/SHA256.txt** from the revision2 folder.
"""


def main():
    os.chdir(ROOT)
    cv.setNumThreads(1)
    movie = inspect_mp4(MOVIE)
    print('QC_HEADER', movie, flush=True)
    hashes = {path: digest(path) for path in (MASTER, MOVIE)}
    project = project_checks(hashes)
    print('QC_PROJECT', project['stage_files'], project['native_scene_strips'], project['action_frames'], flush=True)
    decoded = decode_checks()
    review = bool(decoded['unexpected_black_candidates'] or decoded['unexpected_freeze_candidates']
                  or decoded['timing']['alternate_candidates'] or not movie['exact_rate'])
    info = dict(status='Technical checks passed; review flagged items' if review else 'Technical checks passed',
                movie=movie, movie_sha256=hashes[MOVIE], movie_bytes=MOVIE.stat().st_size,
                master_sha256=hashes[MASTER], checksum_entries=len(hashes), project=project, decode=decoded)
    write('delivery/SHA256.txt', ''.join(f'{val}  {p.as_posix()}\n' for p, val in hashes.items()))
    write(QA / 'Verification.json', json.dumps(info, indent=2, ensure_ascii=False, allow_nan=False) + '\n')
    write(QA / 'Verification.md', summary(info))
    print('QC_COMPLETE', info['status'], 'decoded', decoded['decoded'], 'tail peak', decoded['tail_peak_rgb_255'],
          'black', len(decoded['unexpected_black_candidates']), 'hold', len(decoded['unexpected_freeze_candidates']),
          'offset', len(decoded['timing']['alternate_candidates']), 'files', len(hashes), flush=True)


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print('QC_FAILED', repr(exc), flush=True)
        raise
