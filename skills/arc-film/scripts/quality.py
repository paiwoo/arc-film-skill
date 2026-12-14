"""Check encoded media, including frame timing, camera cuts and audio continuity."""
import json
import re
import subprocess as sp
import cv2 as cv
import numpy as np
from PIL import Image
from project import RATE, digest, ff, timeline, tool


def audio_hash(path):
    return ff('-i',path,'-map','0:a:0','-c:a','copy','-f','hash','-hash','sha256','-').decode().strip()


def pcm(path, seconds):
    data = ff('-i',path,'-t',str(seconds),'-map','0:a:0','-ar',RATE,'-ac','2','-f','f32le','-')
    return np.frombuffer(data, '<f4').reshape(-1,2)


def onsets(x, strong=False):
    """Report candidate transients, not beat truth. Recommendations favour strong notes."""
    a = x.mean(1)
    if len(a)<2300:
        return []
    a = a[:len(a)//4*4].reshape(-1,4).mean(1)
    windows = np.lib.stride_tricks.sliding_window_view(a,512)[::30]
    h = np.hanning(512)
    spectral = np.log1p(np.abs(np.fft.rfft(windows*h,axis=-1))*(65/h.sum()))
    flux = np.maximum(np.diff(spectral,axis=0),0).mean(1)
    threshold = np.percentile(flux,92) if strong else 0
    peaks = [i for i in range(1,len(flux)-1) if flux[i]>=threshold and flux[i-1]<flux[i]>=flux[i+1]
             and flux[i]-max(min(flux[max(0,i-10):i+1]),min(flux[i:i+11]))>.001]
    indices = []
    distance = 78 if strong else 24
    for i in sorted(peaks,key=lambda k:-flux[k]):
        if all(abs(i-j)>=distance for j in indices):
            indices.append(i)
    return [round((i*30+256)/12000,5) for i in sorted(indices)]


def sound(path,seconds,cuts,warnings,loop):
    x = pcm(path,seconds)
    if len(x)<round(RATE*seconds)-1 or not np.isfinite(x).all():
        raise ValueError('Incomplete or invalid audio samples')
    x = x[:round(RATE*seconds)]
    attacks = onsets(x)
    lag = [round(1000*min(abs(t-z) for z in attacks),2) for t in cuts] if attacks else []
    if cuts and (not attacks or (lag and max(lag)>60)):
        warnings.append('Check music by ear: weak onset or cut over 60 ms from a detected attack.')
    wrap = np.abs(np.diff(np.concatenate([x[-2400:],x[:2400]]),axis=0))
    jump = float(abs(x[0]-x[-1]).max())
    if loop and jump > max(.015,2*np.percentile(wrap,99)):
        warnings.append('Check the music loop for a click.')
    info = sp.run([tool('ffmpeg'),'-nostdin','-hide_banner','-nostats','-i',str(path),'-vn',
                   '-af','ebur128=peak=true:framelog=verbose','-f','null','-'],capture_output=True,check=True)
    text = info.stderr.decode(errors='replace').split('Summary:')[-1]
    values = {}
    for key,pattern in [('lufs',r'I:\s+(-?[\d.]+) LUFS'),('peak_dbtp',r'Peak:\s+(-?[\d.]+) dBFS')]:
        hit = re.search(pattern,text)
        values[key] = float(hit[1]) if hit else None
    if values['peak_dbtp'] is None or values['peak_dbtp']>-.9 or values['lufs'] is None or values['lufs']< -23:
        warnings.append('Check audio level or silence.')
    return dict(samples=len(x),seam_step=round(jump,6),nearest_attack_ms=lag,**values)


def decoded(path,w=160,h=90,selection=None):
    vf = f'scale={w}:{h}:flags=area:in_color_matrix=bt709,format=rgb24'
    if selection is not None:
        vf='select='+'+'.join(f'eq(n\\,{n})' for n in selection)+','+vf
    data = ff('-i',path,'-an','-vf',vf,'-fps_mode','passthrough','-f','rawvideo','-')
    return np.frombuffer(data,np.uint8).reshape(-1,h,w,3)


def check(path,p,expected=None,out=None):
    probe = json.loads(sp.check_output([tool('ffprobe'),'-v','error','-show_streams','-show_packets',
                      '-show_entries','packet=stream_index,pts_time,duration_time,flags','-of','json',str(path)]))
    streams = probe['streams']
    if [s['codec_type'] for s in streams]!=['video']+(['audio'] if p.get('audio') else []):
        raise ValueError('Unexpected audio or video tracks')
    v = streams[0]
    fps = p['fps']
    t = timeline(p)
    n = t[-1]
    seconds = n/fps
    if any(abs(float(s['duration'])-seconds)>.0011 or abs(float(s['start_time']))>.0011 for s in streams):
        raise ValueError('Track timing differs from the plan. Check music length and frame count.')
    if v['codec_name']!='h264' or v['pix_fmt']!='yuv420p' or v['width']*9 != v['height']*16:
        raise ValueError('Expected 16:9 H.264 yuv420p')
    if any(v.get(field)!='bt709' for field in ('color_space','color_primaries','color_transfer')):
        raise ValueError('BT.709 metadata missing')
    packets = [k for k in probe['packets'] if k['stream_index']==v['index']]
    pts = sorted(float(k['pts_time']) for k in packets)
    if len(pts)!=n or any(abs(t0-i/fps)>1e-5 for i,t0 in enumerate(pts)):
        raise ValueError('Dropped, repeated or mistimed video frames')
    keys = {round(float(k['pts_time'])*fps) for k in packets if 'K' in k['flags']}
    if not set(t[:-1]).issubset(keys):
        raise ValueError('Missing keyframe on a planned cut')
    rgb = decoded(path)
    if len(rgb)!=n:
        raise ValueError('Decoded frame count differs from plan')
    warnings = []
    errors = None
    if expected is not None:
        errors = np.array([cv.absdiff(a,b).mean() for a,b in zip(expected,rgb)])
        if errors.max()>10:
            raise ValueError(f'Unexpected picture at frame {errors.argmax()}')
    diff = np.array([cv.absdiff(rgb[i],rgb[i-1]).mean() for i in range(n)])
    soft = [idx for idx in t[1:-1] if diff[idx]<5]
    jumps = sorted(set(np.where(diff>15)[0].tolist())-set(t))
    if soft:
        warnings.append(f'Low contrast across cuts {soft}. Check for repeated subjects.')
    if jumps:
        warnings.append(f'Unexpected changes within shots at {jumps}.')
    nearby = np.r_[diff[-2:],diff[1:3]]
    if p['loop'] and diff[0]>max(2.0,3*float(np.median(nearby))):
        warnings.append('Check loop seam: last-to-first change is unusually large.')
    audio = None
    if p.get('audio'):
        a = streams[1]
        if a['codec_name']!='aac' or int(a['sample_rate'])!=RATE or a['channels']!=2:
            raise ValueError('Expected AAC stereo 48 kHz')
        audio = sound(path,seconds,[k/fps for k in t[1:-1]],warnings,p['loop'])
    if out:
        positions = [(a+b)//2 for a,b in zip(t,t[1:])]
        tiles = decoded(path,320,180,positions)
        columns = min(5,len(tiles))
        sheet = Image.new('RGB',(columns*322,((len(tiles)+columns-1)//columns)*182),'#101217')
        for i,pic in enumerate(tiles):
            sheet.paste(Image.fromarray(pic),(1+i%columns*322,1+i//columns*182))
        sheet.save(out/'shots.jpg',quality=94)
        frame = min(6,t[1]-1)
        ff('-i',path,'-vf',f'select=eq(n\\,{frame}),scale=in_color_matrix=bt709:out_color_matrix=bt601:out_range=full,format=yuvj444p',
           '-frames:v','1','-q:v','1','-update','1',out/'cover.jpg')
    return dict(sha256=digest(path),width=v['width'],height=v['height'],seconds=seconds,fps=fps,frames=n,
                scheduled_cuts=t[1:-1],max_frame_mae=round(float(errors.max()),3) if errors is not None else None,
                seam_mae=round(float(diff[0]),3),near_seam=np.round(nearby,3).tolist(),audio=audio,warnings=warnings)
