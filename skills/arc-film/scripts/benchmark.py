"""Compare local image submissions under a frozen brief. Never contacts a provider."""
import json
from PIL import Image, ImageDraw
from project import ASSETS, arc, digest, image, local, number, read, write

BRIEF=ASSETS/'arc-eight.json'


def start(root,model):
    prompts = read(BRIEF)
    (root/'images').mkdir()
    write(root/'prompts.json',prompts)
    entries=[dict(case=c['id'],attempt=1,status='pending',image=f"images/{c['id']}.png",
                  usd=None,seconds=None,accepted=None,reason='') for c in prompts['cases']]
    write(root/'attempts.json',dict(suite=prompts['id'],model=model,settings='',attempts=entries))


def first_image(attempts):
    return next((r for r in attempts if r['status']=='done'),None)


def summary(root):
    brief=read(BRIEF)
    if read(root/'prompts.json')!=brief:
        raise ValueError('The eight-case brief changed. Compare identical prompts only.')
    run=read(root/'attempts.json')
    if run['suite']!=brief['id'] or not run['model'].strip():
        raise ValueError('Missing model or wrong benchmark version')
    groups={c['id']:[] for c in brief['cases']}
    used=set()
    for row in run['attempts']:
        k=row['case']
        if k not in groups or type(row['attempt']) is not int or row['attempt']!=len(groups[k])+1:
            raise ValueError(f'Missing or duplicate attempt number for {k}')
        if any(q['status']=='pending' or (q['status']=='done' and q['accepted'] is not False) for q in groups[k]):
            raise ValueError(f'Check the previous job for {k} before retrying')
        state=row['status']
        if state not in ('done','pending','failed'):
            raise ValueError(f'Unknown state for {k}')
        if state=='done':
            f=local(root,row['image'])
            if f in used or not f.is_file():
                raise ValueError(f'Missing or reused image for {k}')
            used.add(f)
            row['arc']=arc(image(f))
            row['image_sha256']=digest(f)
            if type(row['accepted']) is not bool and row['accepted'] is not None:
                raise ValueError('accepted must be true, false or null')
        elif row['accepted'] is not None:
            raise ValueError('Only finished images may receive a verdict')
        for key in ['usd','seconds']:
            if row[key] is not None:
                number(row[key],0,1e7,key)
        groups[k].append(row)
    if any(not a for a in groups.values()):
        raise ValueError('Keep every case in the log. Mark untested items pending.')
    rows=run['attempts']
    pending=[k for k,g in groups.items() if any(r['status']=='pending' or
             (r['status']=='done' and r['accepted'] is None) for r in g)]
    first=sum(bool(r and r['accepted']) for r in map(first_image, groups.values()))
    first_request=sum(g[0]['accepted'] is True for g in groups.values())
    accepted=sum(any(r['accepted'] is True for r in g) for g in groups.values())
    def total(key):
        if pending or any(r[key] is None for r in rows):
            return None
        return round(sum(r[key] for r in rows),6)
    cost=total('usd')
    return dict(model=run['model'],suite=run['suite'],settings=run['settings'],pending=pending,
                attempts=len(rows),first_pass=first/len(groups) if not pending else None,
                first_request_pass=first_request/len(groups) if not pending else None,
                accepted=accepted,total_usd=cost,usd_per_accepted=round(cost/accepted,6) if cost is not None and accepted else None,
                total_seconds=total('seconds'),cases=groups)


def compare(roots,out):
    reports=[summary(r) for r in roots]
    board=Image.new('RGB',(188*len(roots)+102,8*108+28),'#151821')
    pen=ImageDraw.Draw(board)
    for c,(root,report) in enumerate(zip(roots,reports)):
        x=102+188*c
        pen.text((x,6),f'Run {c+1} / first image',fill='#eeeeee')
        for i,(key,attempts) in enumerate(report['cases'].items()):
            y=28+108*i
            if not c:
                pen.text((8,y+45),key,fill='#f3bf81')
            first=first_image(attempts)
            if first:
                photo=Image.fromarray(image(local(root,first['image'])))
                board.paste(photo.resize((184,104),Image.Resampling.LANCZOS),(x,y))
            else:
                pen.text((x+8,y+45),attempts[-1]['status'],fill='#aaaaaa')
    board.save(out/'first-pass.jpg',quality=94)
    write(out/'metrics.json',reports)
    for n,r in enumerate(reports,1):
        print(n,json.dumps({k:v for k,v in r.items() if k!='cases'},ensure_ascii=False))
