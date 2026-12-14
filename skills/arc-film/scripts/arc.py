#!/usr/bin/env python3
"""Arc Film | Offline horizon match cuts. Run with --help for entry points."""
import argparse
import json
from pathlib import Path
import subprocess as sp
import sys

try:
    import cv2 as cv
    import numpy as np
    import PIL
except ImportError as e:
    raise SystemExit(f'{e}. See requirements.txt for the local Python packages.')
import benchmark
from orbit import orbit
from project import ASSETS, ff, inventory, load, new_dir, read, timeline, tool, write
from quality import check, onsets, pcm
from render import render

VERSION = (ASSETS.parent / 'VERSION').read_text(encoding='ascii').strip()


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version',action='version',version=VERSION)
    cmds = parser.add_subparsers(dest='cmd',required=True)
    cmds.add_parser('doctor',help='Check offline renderer dependencies')
    def project(command, desc):
        sub=cmds.add_parser(command,help=desc)
        sub.add_argument('root',type=Path,help='Working project directory')
        return sub
    def width(sub):
        sub.add_argument('--width',type=int,choices=[640,960,1280,1920,3840],default=960)
    width(project('demo','Create a local eight-world study, render and verify it'))
    init=project('init','Set up a new storyboard in an empty directory')
    init.add_argument('--template',choices=['city','theme'],default='city')
    plan=project('plan','Print missing inputs, budget, prompts, cuts and arc estimates')
    plan.add_argument('--unit-usd',type=float)
    draw=project('render','Encode from stills and check the actual MP4')
    width(draw)
    draw.add_argument('--out',type=Path,required=True,help='New or empty directory')
    verify=project('verify','Inspect an existing MP4 against the project timeline')
    verify.add_argument('video',type=Path)
    cue=project('cues','Suggest strong audio attacks for manual editing')
    cue.add_argument('music',type=Path)
    test=project('bench','Create a local eight-case model trial without generating images')
    test.add_argument('--model',required=True)
    comp=cmds.add_parser('compare',help='Compare one or more offline trials in input order')
    comp.add_argument('trials',nargs='+',type=Path)
    comp.add_argument('--out',type=Path,required=True)
    return parser.parse_args()


def main():
    cv.setNumThreads(4)
    args=cli()
    cmd=args.cmd
    if cmd=='doctor':
        print('Arc Film',VERSION,'Python',sys.version.split()[0],'numpy',np.__version__,'Pillow',PIL.__version__,'OpenCV',cv.__version__)
        for name in ('ffmpeg','ffprobe'):
            print(sp.check_output([tool(name),'-version']).splitlines()[0].decode(errors='replace'))
        if b'libx264 ' not in ff('-encoders') or b'ebur128 ' not in ff('-filters'):
            raise ValueError('FFmpeg must include libx264 and ebur128')
        if b'-fps_mode' not in ff('-h','full'):
            raise ValueError('FFmpeg needs -fps_mode for frame verification. Use FFmpeg 5.1 or newer.')
        print('Offline tools available.')
        return
    if cmd=='compare':
        benchmark.compare(args.trials,new_dir(args.out))
        return
    root=args.root
    if cmd=='init':
        new_dir(root)
        (root/'images').mkdir()
        write(root/'film.json',read(ASSETS/'templates'/f'{args.template}.json'))
        print(root/'film.json')
        return
    if cmd=='bench':
        benchmark.start(new_dir(root),args.model)
        print(root/'prompts.json',root/'attempts.json')
        return
    if cmd=='demo':
        orbit(new_dir(root))
    p=load(root)
    if cmd=='plan':
        result=inventory(root,p,args.unit_usd)
    elif cmd=='verify':
        if not args.video.is_file():
            raise ValueError('Choose an existing local video file')
        result=check(args.video.resolve(),p)
    elif cmd=='cues':
        if not args.music.is_file():
            raise ValueError('Choose an existing local audio file')
        raw=pcm(args.music.resolve(),timeline(p)[-1]/p['fps'])
        seconds=onsets(raw,strong=True)
        result=dict(seconds=seconds,frames=[round(x*p['fps']) for x in seconds],fps=p['fps'])
    else:
        out=new_dir(root/'preview' if cmd=='demo' else args.out)
        result=render(root,p,args.width,out)
        print(out/'film.mp4')
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':
    try:
        main()
    except (OSError,ValueError,KeyError,TypeError,sp.CalledProcessError,cv.error) as exc:
        raise SystemExit(f'Arc Film: {exc}') from None
