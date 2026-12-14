"""An original eight-world motion study, built from maths and a tiny synthesizer."""
import wave
import cv2 as cv
import numpy as np
from PIL import Image
from project import RATE, write

# title, duration in frames, curvature radius, five palette values, satellite position/radius
WORLDS = [
    ('ORBIT',     21,2.15,'060e22','3468ad','051731','f0b477','78dcf5', (.30,.29,.056)),
    ('DUST',      32,2.42,'40192a','e88951','6d2218','ffc075','ffd693', (.72,.37,.095)),
    ('TIDAL',     25,2.13,'0a2938','50cabb','022736','00cba9','daffe2', (.27,.33,.028)),
    ('FROST',     19,2.05,'748bae','fff4df','435783','e9faff','fffaff', (.68,.24,.092)),
    ('EMBER',     13,2.32,'170919','d53221','1c0f22','ff6928','ffc472', (.22,.27,.064)),
    ('VIOLET',    12,2.18,'160d38','8f65b8','230e3c','d983b9','f8d9ec', (.72,.28,.043)),
    ('AUREOLE',   31,2.28,'0b1721','f4943d','100f19','633943','ffce72', (.50,.505,.215)),
    ('BLUE HOUR', 32,2.20,'06182d','146d93','05131f','6f98b9','cfffff', (.27,.32,.078))]


def color(h):
    return np.array(list(bytes.fromhex(h)),dtype=np.float32)


def cloud(rng,h,w):
    field = np.zeros((h,w),np.float32)
    for j in range(7):
        n = 2**j
        noise = rng.standard_normal((5*n,9*n),dtype=np.float32)
        field += cv.resize(noise,(w,h),interpolation=cv.INTER_CUBIC)*(.71**j)
    return field


def plate(i,w):
    _,_,radius,space,air,land,sun,rim,(mx,my,mr) = WORLDS[i]
    sky,atmo,base,rock,edge = map(color,(space,air,land,sun,rim))
    rng = np.random.default_rng(110+i)
    h = w*9//16
    y,x = np.mgrid[:h,:w].astype(np.float32)/h
    x -= w/h/2
    depth = y - .52 - radius + np.sqrt(radius**2-x*x)
    noise = cloud(rng,h,w)
    fine = cloud(rng,h,w)
    along = x * (-1 if i%2 else 1)
    haze = np.exp(np.minimum(0,depth)*4.8) * (.90+.045*noise)
    rgb = sky + (atmo-sky)*haze[:,:,None]
    rgb += (.8*noise + .32*fine)[:,:,None]*np.array([4,5,6],np.float32)
    # Sparse stars with a few long-exposure highlights, all behind the moon.
    for _ in range(440):
        u,v = rng.integers([0,0],[w,int(h*.71)])
        strength = rng.random()**3
        span = max(1, round(strength*w/900))
        if span>1 and strength>.91:
            cv.line(rgb,(u-3*span,v),(u+3*span,v),(79,88,115),1)
            cv.line(rgb,(u,v-3*span),(u,v+3*span),(79,88,115),1)
        cv.circle(rgb,(u,v),span,tuple(float(c) for c in rgb[v,u]+(205*strength)), -1)
    dx,dy = (x-(mx-.5)*w/h)/mr, (y-my)/mr
    dist = np.hypot(dx,dy)
    rgb += np.exp(-abs(dist-1)*1.9)[:,:,None]*edge*.32
    if i in (1,6):
        moon = edge*.88+52 if i==1 else sky*1.3
    else:
        light = np.maximum(0, .30*np.sqrt(np.maximum(0,1-dist**2))-.78*dx-.43*dy)
        moon = sky*1.25+(light*(.96+.07*fine))[:,:,None]*edge*1.1
    rgb[dist<1] = moon if np.ndim(moon)==1 else moon[dist<1]
    if i==6:
        rgb += (np.exp(-abs(dist-1)*33)+.22*np.exp(-abs(dist-1)*5))[:,:,None]*edge
    # Foreshortening squeezes distant ridges into the limb of the planet.
    d = np.maximum(depth,0)
    view = np.sqrt(d+.0001)
    phase = 82*view+4*noise+1.4*fine+3*along
    if i in (0,2,5):
        bands = np.sin(phase)+.43*np.sin(2.3*phase+.8*fine)
        terrain = .25+.12*bands+.1*noise
        if i==0:
            terrain = np.clip((fine-.35)*.28,0,1)**2 + .015*bands
    elif i in (1,3,7):
        terrain = .39+.16*np.sin(phase*.43)+.21*fine+.1*noise
    else:
        terrain = np.exp(-abs(fine+.42*noise)*7)*(.6+.32*noise)+.03*noise
    terrain = np.clip(terrain,0,1.4) * (.68-.45*along) * np.exp(-d*1.2)
    body = base + (rock-base)*terrain[:,:,None]
    body += (np.exp(-d*21)*(.25-.14*along))[:,:,None]*edge
    rgb[depth>=0] = body[depth>=0]
    halo = np.exp(-np.abs(depth)*215)*(.73-.26*along)+.22*np.exp(-np.abs(depth)*45)
    rgb += halo[:,:,None]*edge
    rgb *= (1.-.14*x*x-.09*(y-.5)**2)[:,:,None]
    rgb += rng.standard_normal((h,w,1),dtype=np.float32)*1.9
    return np.clip(rgb,0,255).astype(np.uint8)


def orbit(root, width=1280):
    (root/'images').mkdir()
    scenes,shots = {},[]
    for i,(name,duration,*_) in enumerate(WORLDS):
        key = f'w{i+1}'
        target = f'images/{key}.png'
        Image.fromarray(plate(i,width)).save(root/target,compress_level=2)
        scenes[key] = {'image':target, 'prompt':f'Illustrated imaginary planet, {name.lower()}, convex horizon, no text.'}
        shots.append(dict(scene=key,frames=duration,label=name,ink='dark' if i==3 else 'light',
                          size=86 if i==0 else 74,y=.215 if i==6 else .292))
        if i and i%2:
            shots[-1]['zoom'] = [1.055,1.012]
    shots.append(dict(shots[0],frames=15))
    write(root/'film.json',dict(version=1,fps=25,loop=True,audio='pulse',scenes=scenes,shots=shots))


def pulse(path,frames,fps,loop):
    """A cyclic score with a bass drum, tuned glass and a stereo echo per edit."""
    n = round(frames[-1]*RATE/fps)
    mix = np.zeros((n,2),np.float64)
    notes = (146.83,220.,293.66,329.63,440.,587.33,493.88,220.)
    t = np.arange(min(n,int(1.8*RATE)))/RATE
    rng = np.random.default_rng(512)
    for i,start in enumerate(frames[:-1]):
        if i==0 and loop:
            continue
        j = (i-1)%8
        tone = notes[j]
        voice = sum(level*np.sin(2*np.pi*t*tone*p)*np.exp(-t*decay)
                    for p,level,decay in [(1,.29,3),(2,.14,5),(3.01,.064,8),(5.03,.032,11)])
        voice += .44*np.sin(2*np.pi*(49*t+1.6*(1-np.exp(-57*t))))*np.exp(-13*t)
        voice += .045*rng.standard_normal(len(t))*np.exp(-95*t)
        voice *= np.minimum(1,t*1600)*np.minimum(1,(len(t)/RATE-t)*20)
        index = (np.arange(len(t))+round(start*RATE/fps))%n
        for channel in range(2):
            mix[index,channel] += voice*(.90 if channel==j%2 else .74)
            mix[(index+int((.18+.065*channel)*RATE))%n,channel] += .19*voice
    mix *= .76/max(.01,np.max(np.abs(mix)))
    with wave.open(str(path),'wb') as f:
        f.setparams((2,2,RATE,n,'NONE','not compressed'))
        f.writeframes(np.rint(32767*mix).astype('<i2').tobytes())
