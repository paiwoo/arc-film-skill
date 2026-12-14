"""Editable project contract and deterministic, offline preflight."""
from __future__ import annotations
import hashlib
import json
import math
import re
import shutil
import subprocess
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image, ImageOps

ASSETS = Path(__file__).resolve().parents[1] / 'assets'
RATE = 48000
CAPTION = {'size': 78, 'y': .30, 'ink': 'auto'}


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def write(path, data):
    Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + '\n', encoding='utf-8')


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1048576), b''):
            h.update(block)
    return h.hexdigest()


def local(root, name):
    if not isinstance(name, str) or not name or ':' in name or '\\' in name or name.startswith('/'):
        raise ValueError(f'Expected a relative local file path using /, got {name!r}')
    dest = (root / name).resolve()
    if not dest.is_relative_to(root.resolve()):
        raise ValueError(f'File outside project: {name}')
    return dest


def new_dir(dest):
    dest = Path(dest)
    if dest.exists() and any(dest.iterdir()):
        raise ValueError(f'Choose an empty output folder. Existing work preserved: {dest}')
    dest.mkdir(exist_ok=True, parents=True)
    return dest


def tool(name):
    path = shutil.which(name)
    if not path:
        raise ValueError(f'Install {name} and make it available on PATH.')
    return path


def ff(*args):
    return subprocess.check_output([tool('ffmpeg'), '-v', 'error', '-xerror', '-nostdin', *map(str, args)])


def image(path):
    with Image.open(path) as src:
        if min(src.size) < 32:
            raise ValueError(f'Image too small: {path.name}')
        src = ImageOps.exif_transpose(src).convert('RGB')
        return np.asarray(ImageOps.fit(src, (16*min(src.width//16, src.height//9),
                                          9*min(src.width//16, src.height//9)), Image.Resampling.LANCZOS))


def number(x, low, high, field):
    if type(x) not in (int, float) or not math.isfinite(x) or not low <= x <= high:
        raise ValueError(f'{field} must be in [{low}, {high}]')
    return x


def validate(p):
    if not isinstance(p, dict) or type(p.get('version')) is not int or p['version'] != 1:
        raise ValueError('film.json must be a version 1 object')
    if type(p.get('fps')) is not int or p['fps'] not in (24, 25, 30, 50, 60):
        raise ValueError('Expected version 1 and integer fps of 24, 25, 30, 50 or 60')
    if type(p.get('copy_aac',False)) is not bool:
        raise ValueError('copy_aac must be true or false')
    scenes, cuts = p['scenes'], p['shots']
    if not isinstance(scenes, dict) or not isinstance(cuts, list) or not cuts or type(p['loop']) is not bool:
        raise ValueError('Provide scenes, at least one shot and a boolean loop')
    for key, scene in scenes.items():
        if not isinstance(scene,dict) or not re.fullmatch('[a-z0-9][a-z0-9_-]{0,62}', key) or not isinstance(scene.get('image'), str):
            raise ValueError(f'Bad scene id or missing image: {key}')
    for i, s in enumerate(cuts, 1):
        if not isinstance(s,dict) or s.get('scene') not in scenes or type(s.get('frames')) is not int or s['frames'] < 2:
            raise ValueError(f'Shot {i} needs an existing scene and at least 2 whole frames')
        if not isinstance(s.get('label'), str) or any(c in s['label'] for c in '\r\n\t'):
            raise ValueError(f'Shot {i} needs a single-line label (or empty string)')
        number(s.get('y', CAPTION['y']), .07, .93, 'y')
        number(s.get('size', CAPTION['size']), 24, 160, 'size')
        if s.get('ink', CAPTION['ink']) not in ('dark', 'light', 'auto'):
            raise ValueError('ink must be dark, light or auto')
        if s.get('effect') not in (None, 'dawn'):
            raise ValueError('Only the optional dawn exposure effect is supported')
        if 'view' in s:
            if len(s['view']) != 2:
                raise ValueError('view needs start and end [zoom,left,top]')
            for z, x, y in s['view']:
                number(z, 1, 5, 'zoom')
                number(x, 1-z-1e-6, 1e-6, 'left')
                number(y, 1-z-1e-6, 1e-6, 'top')
        elif 'zoom' in s:
            z0, z1 = s['zoom']
            for z in [z0, z1]:
                number(z, 1, 5, 'zoom')
    if p['loop']:
        defaults = {'scene':None,'label':None,**CAPTION}
        if len(cuts) < 3 or any(cuts[0].get(k,v) != cuts[-1].get(k,v) for k,v in defaults.items()):
            raise ValueError('A loop needs matching first and last scenes and captions with another shot between')
        if any(s.get('effect') or 'zoom' in s for s in [cuts[0],cuts[-1]]):
            raise ValueError('Loop ends use the continuous default camera or two explicit views')
        if ('view' in cuts[0]) != ('view' in cuts[-1]):
            raise ValueError('Set view for both loop ends or neither')
    return p


def load(root):
    p = validate(read(root/'film.json'))
    for s in p['scenes'].values():
        local(root, s['image'])
    if p.get('font'):
        local(root, p['font'])
    if p.get('audio') not in (None,'pulse'):
        local(root, p['audio'])
    if p.get('copy_aac') and p.get('audio') in (None,'pulse'):
        raise ValueError('copy_aac needs a local, exact-length audio track')
    return p


def timeline(p):
    return np.cumsum([0]+[s['frames'] for s in p['shots']]).tolist()


def arc(rgb):
    """Estimate the top contour. Fit a parabola robustly. Low support means human review."""
    small = cv.resize(rgb, (384,216), interpolation=cv.INTER_AREA)
    lab = cv.cvtColor(cv.GaussianBlur(small, (7,7), 1.8), cv.COLOR_RGB2LAB).astype('float32')
    grad = np.linalg.norm(lab[4:]-lab[:-4], axis=2)[54:184]
    x = np.arange(4,382,4)
    strengths = grad[:, x]
    peak = np.max(strengths, axis=0)
    y = (np.argmax(strengths >= np.maximum(4, .55*peak), axis=0)+56)/216
    u = x/384 - .5
    good = peak >= 6
    if good.sum() < 20:
        return {'review':True,'reason':'weak boundary'}
    for _ in range(4):
        a, b, c = np.polyfit(u[good], y[good], 2)
        residual = abs(y-(a*u*u+b*u+c))
        good &= residual <= max(.022, 2.8*np.median(residual[good]))
        if good.sum() < 15:
            return {'review':True,'reason':'unstable fit'}
    apex = -b/(2*a) if a > .01 else 1.
    top = c + b*apex + a*apex**2
    return {'apex_x':round(float(.5+apex),3), 'apex_y':round(float(top),3),
            'side_drop':round(float(a/4),3), 'inliers':round(float(good.mean()),2),
            'review':bool(abs(apex)>.10 or abs(top-.52)>.065 or a<.16 or a>1.6
                          or good.mean()<.65 or np.median(residual[good])>.019)}


def inventory(root, p, price=None):
    if price is not None:
        number(price, 0, 100000, 'price')
    used = list(dict.fromkeys(s['scene'] for s in p['shots']))
    records = {}
    sources = {}
    warnings = []
    for key in used:
        scene = p['scenes'][key]
        path = local(root,scene['image'])
        prompt = scene.get('prompt','')
        if path in sources:
            original = sources[path]
            info = dict(records[original], prompt=prompt, shared_with=original)
            if records[original]['prompt'] != prompt:
                warnings.append(f'{key} and {original} share an image but have different prompts.')
        else:
            sources[path] = key
            info = dict(file=scene['image'], prompt=prompt, ready=path.is_file())
            if info['ready']:
                rgb = image(path)
                info.update(sha256=digest(path), size=list(rgb.shape[1::-1]), arc=arc(rgb))
        records[key]=info
    missing = [k for k in sources.values() if not records[k]['ready']]
    t = timeline(p)
    return {'version':1, 'frames':t[-1], 'seconds':t[-1]/p['fps'], 'cut_frames':t[1:-1],
            'missing':missing,'estimated_usd_one_try':round(len(missing)*price,6) if price is not None else None,
            'warnings':warnings,'assets':records}
