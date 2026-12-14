"""Camera transforms and type. All dimensions in film.json are resolution-independent."""
from contextlib import suppress
from functools import lru_cache
from pathlib import Path
import subprocess as sp
import tempfile
import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from project import CAPTION, RATE, digest, image, inventory, local, timeline, tool, write
from orbit import pulse
from quality import audio_hash, check

INK = {'light': (255,246,225), 'dark': (29,22,16)}


def camera(p,i,j):
    s = p['shots'][i]
    t = j/(s['frames']-1)
    if 'view' in s:
        a,b = s['view']
        return tuple(v+(w-v)*t for v,w in zip(a,b))
    if p['loop'] and i in (0,len(p['shots'])-1):
        span = max(p['shots'][0]['frames'],p['shots'][-1]['frames'])
        rel = j if i==0 else j-s['frames']
        z = 1.044+.037*rel/span
    else:
        a,b = s.get('zoom',[1.008,1.045])
        z = a+(b-a)*t
    return z,(1-z)*.5,(1-z)*.5


def project_frame(src,p,i,j,w):
    h = w*9//16
    z,dx,dy = camera(p,i,j)
    m = np.array([[z*w/src.shape[1],0.,dx*w],[0.,z*h/src.shape[0],dy*h]])
    s = p['shots'][i]
    if s.get('effect')=='dawn':
        y,x = np.mgrid[:180,:320].astype(np.float32)
        radius = np.hypot((x/319-.5)*1.78,y/179-.486)
        t = j/(s['frames']-1)
        u = np.clip((t+.08-.12*radius)/.98,0,1)
        gain = .68+.32*u*u*(3-2*u)+.11*np.exp(-((radius-.46*t)/.19)**2)*np.sin(np.pi*t)
        g = cv.resize(gain.astype(np.float32),src.shape[1::-1])
        src = cv.multiply(src,cv.merge([g,g,g]),dtype=cv.CV_8U)
    return cv.warpAffine(src,m,(w,h),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)


@lru_cache(maxsize=128)
def letters(text,font,size,width):
    if not text:
        return None
    unit = round(size*3)
    face = ImageFont.truetype(font,unit) if font else ImageFont.load_default(size=unit)
    if not font and not text.isascii():
        raise ValueError('Non-ASCII caption: set font to a local .ttf, .ttc or .otf in film.json')
    if len(text)>80:
        raise ValueError('Shorten this single-line caption')
    step = round(unit*(1.17 if size>=90 else 1.22)) if not text.isascii() else round(unit*.91)
    chars = text if text.isascii() else text.replace(' ','')
    tile = Image.new('L',(step*(len(chars)+2),unit*3))
    pen = ImageDraw.Draw(tile)
    missing = bytes(face.getmask('\U0010ffff'))
    for k,ch in enumerate(chars):
        if ch.isspace():
            continue
        if bytes(face.getmask(ch))==missing:
            raise ValueError(f'Selected font cannot display {ch!r}')
        l,top,r,b = face.getbbox(ch)
        pen.text(((k+1)*step-(l+r)/2,unit*1.5-(top+b)/2), ch, fill=255, font=face)
    if not tile.getbbox():
        raise ValueError('Caption contains no visible glyphs')
    tile = tile.crop(tile.getbbox())
    if tile.width > 5760*.91:
        raise ValueError(f'Caption too wide. Shorten or reduce size: {text!r}')
    m = cv.resize(np.asarray(tile),None,fx=width/5760,fy=width/5760,interpolation=cv.INTER_AREA)
    return m.astype(np.float32)[:,:,None]/255


def stamp(rgb,mask,s,ink):
    if mask is None:
        return ink
    h,w = rgb.shape[:2]
    y = round(h*s.get('y',CAPTION['y']))-mask.shape[0]//2
    x = (w-mask.shape[1])//2
    bg = rgb[y:y+mask.shape[0],x:x+mask.shape[1]]
    if y<0 or bg.shape[:2] != mask.shape[:2]:
        raise ValueError(f"Caption outside frame: {s['label']}")
    if ink=='auto':
        ink = 'dark' if np.median(cv.cvtColor(bg,cv.COLOR_RGB2GRAY))>=137 else 'light'
    bg[:] = np.rint(bg*(1-mask)+mask*np.array(INK[ink],np.float32)).astype(np.uint8)
    return ink


def frames(root,p,w):
    font = str(local(root,p['font'])) if p.get('font') else None
    first_ink = None
    for i,s in enumerate(p['shots']):
        src = image(local(root,p['scenes'][s['scene']]['image']))
        mask = letters(s['label'],font,s.get('size',CAPTION['size']),w)
        ink = s.get('ink',CAPTION['ink'])
        if p['loop'] and i==len(p['shots'])-1:
            ink = first_ink
        for j in range(s['frames']):
            pic = project_frame(src,p,i,j,w)
            ink = stamp(pic,mask,s,ink)
            if i==0:
                first_ink = ink
            yield pic


def encode(root,p,w,out,tmp):
    fps = p['fps']
    t = timeline(p)
    args = [tool('ffmpeg'),'-nostdin','-v','error','-xerror','-n','-f','rawvideo',
            '-pix_fmt','rgb24','-video_size',f'{w}x{w*9//16}','-framerate',str(fps),'-i','pipe:0']
    music = p.get('audio')
    if music:
        if music=='pulse':
            source = tmp/'pulse.wav'
            pulse(source,t,fps,p['loop'])
        else:
            source = local(root,music)
        args.extend(['-i',str(source),'-map','0:v:0','-map','1:a:0'])
        if p.get('copy_aac'):
            args.extend(['-c:a','copy'])
        else:
            args.extend(['-af',f'aresample={RATE},atrim=end_sample={round(t[-1]*RATE/fps)},asetpts=PTS-STARTPTS',
                         '-c:a','aac','-b:a','256k','-ac','2'])
    else:
        args.extend(['-an'])
    if len(t)>2:
        args.extend(['-force_key_frames',','.join(f'{n/fps:.8f}' for n in t[1:-1])])
    args.extend(['-map_metadata','-1','-map_chapters','-1','-vf',
                 'scale=out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd+full_chroma_int,'
                 'format=yuv420p,setsar=1,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709',
                 '-c:v','libx264','-threads:v','6','-crf','15','-preset','fast','-sc_threshold','0','-g',str(2*fps),
                 '-x264-params','colorprim=bt709:transfer=bt709:colormatrix=bt709',
                 '-movie_timescale','48000','-movflags','+faststart+write_colr',str(out)])
    proc = sp.Popen(args,stdin=sp.PIPE)
    starts = dict(zip(t, p['shots']))
    expected = []
    try:
        for n,pic in enumerate(frames(root,p,w)):
            if n in starts:
                print(f"  frame {n}/{t[-1]}  {starts[n]['scene']}",flush=True)
            expected.append(cv.resize(pic,(160,90),interpolation=cv.INTER_AREA))
            proc.stdin.write(memoryview(pic).cast('B'))
        proc.stdin.close()
        if proc.wait()!=0:
            raise ValueError('FFmpeg failed while encoding')
    except BaseException:
        proc.kill()
        proc.wait()
        with suppress(OSError):
            proc.stdin.close()
        raise
    return np.stack(expected)


def render(root,p,w,out):
    media = inventory(root,p)
    if media['missing']:
        raise ValueError('Missing images: '+', '.join(media['missing']))
    if p.get('font') and not local(root,p['font']).is_file():
        raise ValueError('Missing font file')
    if p.get('audio') not in (None,'pulse') and not local(root,p['audio']).is_file():
        raise ValueError('Missing audio file')
    # Failed checks should leave the requested output directory ready for a retry.
    with tempfile.TemporaryDirectory(dir=out) as folder:
        tmp = Path(folder)
        write(tmp/'film.json', p)
        film = tmp/'film.mp4'
        expected = encode(root,p,w,film,tmp)
        stats = check(film,p,expected,tmp)
        stats['project_sha256'] = digest(tmp/'film.json')
        if p.get('copy_aac'):
            if audio_hash(film)!=audio_hash(local(root,p['audio'])):
                raise ValueError('Audio stream changed')
            stats['audio_copy_verified'] = True
        write(tmp/'inputs.json',media)
        write(tmp/'checks.json',stats)
        for name in ('film.json','inputs.json','checks.json','cover.jpg','shots.jpg','film.mp4'):
            (tmp/name).rename(out/name)
    return stats
