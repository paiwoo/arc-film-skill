"""Offline contract and end-to-end checks. No provider, account or font download."""
import copy
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

SCRIPTS=Path(__file__).resolve().parents[1]/'skills/arc-film/scripts'
sys.path.insert(0,str(SCRIPTS))
import benchmark
from project import ASSETS, arc, digest, inventory, load, local, new_dir, read, timeline, validate, write
from quality import check
from render import camera, letters, render


class Cases(unittest.TestCase):
    def setUp(self):
        self.box=tempfile.TemporaryDirectory(prefix='arc test ')
        self.addCleanup(self.box.cleanup)
        self.root=Path(self.box.name)/'示例'
        self.root.mkdir()
        self.spec=read(ASSETS/'templates/theme.json')
        write(self.root/'film.json',self.spec)

    def test_templates(self):
        for item in ('city','theme'):
            p=read(ASSETS/'templates'/f'{item}.json')
            validate(p)
            plan=inventory(self.root,p,.025)
            self.assertEqual((len(plan['missing']),plan['estimated_usd_one_try'],plan['seconds']),(5,.125,5))
            self.assertEqual(timeline(p)[-1],125)

    def test_bad_specs(self):
        for field,value in [('frames',1),('frames',3.5),('y',-3),('view',[[1.2,.01,0],[1,0,0]]),
                            ('label','two\nlines'),('scene','missing'),('zoom',[1,.5])]:
            p=copy.deepcopy(self.spec)
            p['shots'][1][field]=value
            with self.subTest(field=field,value=value),self.assertRaises(ValueError):
                validate(p)
        self.spec['shots'][-1]['label']='WRONG'
        with self.assertRaises(ValueError):
            validate(self.spec)

    def test_quote_once_for_shared_source_and_allow_explicit_defaults(self):
        self.spec['scenes']['groove']['image']='images/./sleeve.png'
        self.spec['shots'][-1].update(size=78,ink='auto')
        p=validate(self.spec)
        plan=inventory(self.root,p,.05)
        self.assertEqual((len(plan['missing']),plan['estimated_usd_one_try']),(4,.20))
        self.assertEqual(plan['assets']['groove']['shared_with'],'sleeve')
        self.assertEqual(len(plan['warnings']),1)
        self.assertEqual(inventory(self.root,p,0)['estimated_usd_one_try'],0)
        self.assertIsNone(inventory(self.root,p)['estimated_usd_one_try'])

    def test_closed_camera_has_a_constant_velocity(self):
        p=self.spec
        last=len(p['shots'])-1
        n=p['shots'][-1]['frames']
        samples=[camera(p,i,j) for i,j in [(last,n-2),(last,n-1),(0,0),(0,1)]]
        self.assertGreater(np.diff(samples,axis=0)[0,0],0)
        self.assertTrue(np.allclose(np.diff(samples,n=2,axis=0),0))

    def test_project_is_local_and_output_is_safe(self):
        for name in ('../remote.png','https://example.com/x','C:/photos/x','/tmp/x'):
            with self.assertRaises(ValueError):
                local(self.root,name)
        with self.assertRaises(ValueError):
            new_dir(self.root)
        self.assertEqual(load(self.root),self.spec)

    def test_arc_and_legibility(self):
        self.assertTrue(arc(np.zeros((180,320,3),dtype=np.uint8))['review'])
        img=Image.new('RGB',(640,360),'#152536')
        ImageDraw.Draw(img).ellipse((-320,187,960,1090),fill='#feceab')
        result=arc(np.asarray(img))
        self.assertFalse(result['review'],result)
        self.assertAlmostEqual(result['apex_x'],.50,delta=.03)
        with self.assertRaises(ValueError):
            letters('雨',None,80,960)
        with self.assertRaises(ValueError):
            letters('W'*70,None,80,960)

    def test_benchmark_pending_cost_and_attempt_order(self):
        benchmark.start(self.root,'fixture')
        self.assertIsNone(benchmark.summary(self.root)['first_pass'])
        log=read(self.root/'attempts.json')
        for row in log['attempts']:
            Image.new('RGB',(64,36),'#112233').save(self.root/row['image'])
            row.update(status='done',accepted=True,usd=.2,seconds=5)
        log['attempts'][0]['accepted']=False
        retry=dict(log['attempts'][0],attempt=2,accepted=True,image='images/retry.png')
        shutil.copyfile(self.root/log['attempts'][0]['image'],self.root/retry['image'])
        log['attempts'].append(retry)
        write(self.root/'attempts.json',log)
        r=benchmark.summary(self.root)
        self.assertEqual((r['accepted'],r['first_pass'],r['usd_per_accepted'],r['total_seconds']),(8,7/8,.225,45))
        log['attempts'][0].update(status='failed',accepted=None)
        write(self.root/'attempts.json',log)
        r=benchmark.summary(self.root)
        self.assertEqual((r['first_pass'],r['first_request_pass']),(1,7/8))
        self.assertEqual(benchmark.first_image(r['cases'][retry['case']])['attempt'],2)
        retry['usd']=None
        write(self.root/'attempts.json',log)
        self.assertIsNone(benchmark.summary(self.root)['total_usd'])
        retry['attempt']=3
        write(self.root/'attempts.json',log)
        with self.assertRaises(ValueError):
            benchmark.summary(self.root)

    def test_cannot_silently_change_comparison_prompts(self):
        benchmark.start(self.root,'fixture')
        write(self.root/'prompts.json',{'cases':[]})
        with self.assertRaises(ValueError):
            benchmark.summary(self.root)

    def test_no_retries_while_waiting(self):
        benchmark.start(self.root,'fixture')
        log=read(self.root/'attempts.json')
        log['attempts'].append(dict(log['attempts'][0],attempt=2))
        write(self.root/'attempts.json',log)
        with self.assertRaisesRegex(ValueError,'previous job'):
            benchmark.summary(self.root)

    def test_full_cli_and_mismatched_plan(self):
        demo=self.root/'demo'
        subprocess.run([sys.executable,str(SCRIPTS/'arc.py'),'demo',str(demo),'--width','640'],check=True,capture_output=True)
        p=load(demo)
        r=read(demo/'preview/checks.json')
        self.assertEqual((r['frames'],r['audio']['samples'],len(r['scheduled_cuts'])),(200,384000,8))
        self.assertLess(r['seam_mae'],2)
        self.assertLess(max(r['audio']['nearest_attack_ms']),40)
        self.assertFalse(r['warnings'])
        p['shots'][2]['frames']+=1
        with self.assertRaises(ValueError):
            check(demo/'preview/film.mp4',p)

    def test_silent_nonloop_clip(self):
        p=self.spec
        p.update(loop=False,audio=None,fps=30,shots=[dict(scene='wave',label='',frames=8)])
        (self.root/'images').mkdir()
        Image.new('RGB',(320,180),'#482e33').save(self.root/'images/wave.png')
        write(self.root/'film.json',p)
        out=self.root/'out'
        p['shots'][0]['label']='雨'
        with self.assertRaisesRegex(ValueError,'font'):
            render(self.root,p,640,new_dir(out))
        self.assertFalse(list(out.iterdir()))
        stats=render(self.root,load(self.root),640,new_dir(out))
        self.assertEqual(stats['frames'],8)
        self.assertIsNone(stats['audio'])
        self.assertEqual(stats['project_sha256'],digest(out/'film.json'))
        write(self.root/'film.json',p)
        self.assertEqual(read(out/'film.json')['shots'][0]['label'],'')


if __name__=='__main__':
    unittest.main()
