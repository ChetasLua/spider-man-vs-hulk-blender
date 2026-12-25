"""Blu-ray sized UHD program. Mux only the new Sound mix, retaining Cycles / VSE picture as encoded. Recheck AVC sample tables, decode both stereo channels and align the AAC with the approved WAV."""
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
MASTER = Path('delivery/Spider_Man_vs_Hulk.blend')
MOVIE = Path('delivery/Spider_Man_vs_Hulk_4K.mp4')
QA = Path('critique')
AUDIT = QA / 'Spider_Man_vs_Hulk_audit.json'
NEG = QA / 'Press'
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


def inspect_mp4(path,TOTAL=3577,mix=False):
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
        require(len(videos)==1 and len(tracks)==1+int(mix) and tracks.count('soun')==int(mix),('bad streams',tracks))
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



import os,time,sys,soundfile as sf
from scipy import signal
os.chdir(ROOT)
FF=imageio_ffmpeg.get_ffmpeg_exe()
AUDIO=Path('delivery/Against_the_Glass.wav')
def mux(test=False):
    video=Path('work/WindowTiming.mp4' if test else 'work/PictureLock.mp4')
    out=Path('work/SoundTiming.mp4') if test else MOVIE
    expected=131 if test else 3577
    n=expected*2002
    meta=inspect_mp4(video,expected)
    print('PICTURE',meta,flush=True)
    data=load('audio/Program.json')
    assert digest(AUDIO)==data['wav_sha256']
    assert data['samples']==7161154 and data['frames']==3577 and data['samples_per_frame']==2002
    tmp=out.with_suffix('.muxing.mp4')
    # Decoded-time clock, not the editor's rounded 23.98 display value.
    args=[FF,'-nostdin','-hide_banner','-y','-loglevel','error','-i',str(video),'-i',str(AUDIO),'-map','0:v:0','-map','1:a:0','-map_metadata','-1','-c:v','copy','-c:a','aac','-b:a','320k','-ar','48000','-ac','2','-af','atrim=end_sample=%d,asetpts=PTS-STARTPTS'%n,'-video_track_timescale','24000','-movie_timescale','48000','-movflags','+faststart','-metadata','title=Spider-Man vs Hulk | Native 3D','-metadata','comment=Blender 4.5.9 / Cycles / OptiX | Against the Glass / Sound',str(tmp)]
    subprocess.run(args,check=True)
    verified=inspect_mp4(tmp,expected,True)
    print('MUX',verified,flush=True)
    assert verified['exact_rate'] and verified['max_pts_error_ticks']<1e-6
    # Decode lossy program. AAC may keep a partial packet after the last complete sample.
    decoded=subprocess.check_output([FF,'-nostdin','-v','error','-xerror','-i',str(tmp),'-map','0:a:0','-f','f32le','-acodec','pcm_f32le','-'])
    a=np.frombuffer(decoded,'<f4').reshape(-1,2)
    b,sr=sf.read(str(AUDIO),frames=n,dtype='float32')
    assert sr==48000 and b.shape==(n,2)
    assert abs(len(a)-n)<=1024 and np.isfinite(a).all(),len(a)
    d=min(len(a),n);a=a[:d];b=b[:d]
    report=[];centres=(.05,.5,.91) if test else (.01,.2,.37,.55,.73,.95)
    for pct in centres:
        start=min(d-72000,int(pct*d))
        m=a[start:start+72000].mean(axis=1)
        r=b[start:start+72000].mean(axis=1)
        corr=signal.correlate(m,r,method='fft')
        shift=int(np.argmax(corr)-(len(r)-1))
        score=float(np.dot(m,r)/max(1.e-14,np.linalg.norm(m)*np.linalg.norm(r)))
        report.append(dict(sample=start,offset_samples=shift,similarity=round(score,7)))
        assert abs(shift)<=1 and score>.97,(start,shift,score)
    err=float(10*np.log10(np.mean(b*b)/np.mean((a-b)**2)))
    verified.update(sound=dict(codec='AAC-LC',rate=48000,channels=2,samples=n,decoded=len(decoded)//8,peak=round(float(np.max(np.abs(a))),6),snr_db=round(err,3),sample_alignment=report,wav=data['wav_sha256']),frames_input=meta,sha256=digest(tmp),bytes=tmp.stat().st_size)
    assert verified['sound']['peak']<1.,verified['sound']['peak']
    tmp.replace(out)
    write(QA/('TrialMux.json' if test else 'Program.json'),json.dumps(verified,indent=2))
    print('MASTER_OK',out,verified['bytes'],verified['sha256'],verified['sound']['snr_db'],verified['sound']['peak'],flush=True)
if __name__=='__main__':mux('--test' in sys.argv)
