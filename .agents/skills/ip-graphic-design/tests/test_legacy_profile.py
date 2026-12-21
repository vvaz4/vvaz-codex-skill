"""Integration checks on synthetic/placeholder layouts only; no new IP artwork."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
PROJECT=Path('tests/fixtures/legacy-layout')
SVG='{http://www.w3.org/2000/svg}'
class Profile(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.w=Path(self.tmp.name)
        self.script=ROOT/'scripts/compose.py'
    def runcli(self,tem,*args,code=0):
        if 'miku-day' in args: args=(*args,'--project-dir',self.script.parents[1]/PROJECT)
        res=subprocess.run([sys.executable,str(self.script),tem,str(self.w/'out'),*map(str,args)],capture_output=True,text=True)
        self.assertEqual(res.returncode==0,code==0,res.stdout+res.stderr);return res
    def read(self,key):
        return ET.parse(self.w/'out'/(key+'.svg')).getroot()
    def parts(self,root,key):
        return root.find(f".//{SVG}g[@id='{key}']")
    def test_planned_24_proofs_have_exact_ratio_and_inventory(self):
        self.runcli('all','--project','miku-day','--proof')
        files=list((self.w/'out').glob('*.svg'));self.assertEqual(len(files),24)
        for path in files:
            n=int(path.name[:2]);root=self.read(path.stem);h=(1000 if n in (1,2,3,4,5,12,13,14,21) else 800 if n==23 else 6000 if n==24 else 1250)
            self.assertEqual((root.get('width'),root.get('height'),root.get('viewBox')),('1000',str(h),f'0 0 1000 {h}'),path.name)
        for n,slots in [('18-T08',['mirror','box','sticker','card']),('21-T10',['group']),('22-T11',['front']),('23-T11',['back','side'])]:
            self.assertEqual([g.get('id') for g in self.parts(self.read(n),'artwork')],slots)
        p=json.loads((ROOT/PROJECT/'fixture-palette.json').read_text(encoding='utf-8'))
        hero=self.read('01-T01');back=self.parts(hero,'background')
        self.assertEqual(back[0].get('fill'),p['retail']['shell'])
        self.assertEqual(back[1].get('fill'),p['retail']['warmWhite'])
        self.assertEqual(self.parts(hero,'typography')[1].get('fill'),p['character']['outline'])
        self.assertEqual(self.parts(hero,'ornaments').find('.//'+SVG+'path').get('fill'),p['retail']['coral'])
    def test_ambiguous_and_unknown_shots_rejected_and_batch_not_authorized(self):
        self.assertIn('--design-id 22',self.runcli('T11','--project','miku-day','--proof',code=1).stderr)
        self.assertIn('does not match',self.runcli('T01','--project','miku-day','--design-id','23','--proof',code=1).stderr)
        self.assertIn('proof-only',self.runcli('all','--project','miku-day','--template-opt-in',code=1).stderr)
    def test_generic_is_default_and_project_requires_explicit_selection(self):
        fp=self.w/'job.json';fp.write_text(json.dumps({'product':'AURORA synthetic object'}), encoding='utf-8')
        self.runcli('T01','--job',fp,'--proof');self.assertEqual(self.read('T01').get('height'),'1200')
        self.runcli('T01','--project','miku-day','--job',fp,'--proof');self.assertEqual(self.read('01-T01').get('height'),'1000')
        self.runcli('T01','--project','generic','--job',fp,'--proof');self.assertEqual(self.read('T01').get('height'),'1200')
    def test_miku_ignores_no_unapproved_slots_or_palette(self):
        fp=self.w/'job.json';o={'project':'miku-day','T10':{'images':{'variant1':'fake.png'}}}
        fp.write_text(json.dumps(o), encoding='utf-8');self.assertIn('project slot',self.runcli('T10','--project','miku-day','--job',fp,'--proof',code=1).stderr)
        fp.write_text(json.dumps({'project':'miku-day','T08':{'slots':'mirror 60 250 400 350;box 530 250 400 350;sticker 60 670 400 350;card 530 670 400 350;extra 0 0 10 10'}}), encoding='utf-8')
        self.assertIn('project slot',self.runcli('T08','--project','miku-day','--job',fp,'--proof',code=1).stderr)
        fp.write_text(json.dumps({'project':'miku-day','palette':['not-an-object']}), encoding='utf-8')
        self.assertIn('palette is locked',self.runcli('T01','--project','miku-day','--job',fp,'--proof',code=1).stderr)
        fp.write_text(json.dumps({'project':'miku-day','palette':{'墨':'#222222'}}), encoding='utf-8')
        self.assertIn('palette is locked',self.runcli('T01','--project','miku-day','--job',fp,'--proof',code=1).stderr)
    def test_missing_and_invalid_palette_do_not_fallback(self):
        local=self.w/'module';(local/'scripts').mkdir(parents=True);(local/PROJECT).mkdir(parents=True);(local/'references').mkdir()
        shutil.copy(self.script,local/'scripts');self.script=local/'scripts/compose.py'
        for f in ['layouts.txt','miku-layouts.json','fixture-plan.md']:
            shutil.copy(ROOT/'references/layouts.txt',local/'references') if f=='layouts.txt' else shutil.copy(ROOT/PROJECT/f,local/PROJECT)
        self.assertIn('no generic fallback',self.runcli('T01','--project','miku-day','--proof',code=1).stderr)
        p=json.loads((ROOT/PROJECT/'fixture-palette.json').read_text(encoding='utf-8'));p['retail']['paper']='wrong'
        (local/PROJECT/'fixture-palette.json').write_text(json.dumps(p), encoding='utf-8')
        self.assertIn('invalid color',self.runcli('T01','--project','miku-day','--proof',code=1).stderr)
        shutil.copy(ROOT/PROJECT/'fixture-palette.json',local/PROJECT)
        profile=local/PROJECT/'miku-layouts.json';data=json.loads(profile.read_text(encoding='utf-8'));del data['paletteRoles']['红'];profile.write_text(json.dumps(data), encoding='utf-8')
        self.assertIn('palette role alias',self.runcli('T01','--project','miku-day','--proof',code=1).stderr)
    def test_explicit_project_dir_cannot_activate_profile_on_its_own(self):
        self.assertIn('explicit legacy --project',self.runcli('T01','--project-dir',ROOT/PROJECT,'--proof',code=1).stderr)

    def test_profile_plan_reference_cannot_escape_own_directory(self):
        local=self.w/'profile';shutil.copytree(ROOT/PROJECT,local)
        pick=local/'miku-layouts.json'
        d=json.loads(pick.read_text(encoding='utf-8'));d['plan']='../fixture-plan.md';pick.write_text(json.dumps(d), encoding='utf-8')
        shutil.copy(ROOT/PROJECT/'fixture-plan.md',self.w)
        result=subprocess.run([sys.executable,str(self.script),'T01',str(self.w/'out'),'--project','miku-day',
                               '--project-dir',str(local),'--proof'],capture_output=True,text=True)
        self.assertEqual(result.returncode,1,result.stdout+result.stderr)
        self.assertIn('stay inside',result.stderr)
        self.assertFalse((self.w/'out').exists())
    def test_front_uses_live_valid_palette_and_not_old_generic_colors(self):
        local=self.w/'module';(local/'scripts').mkdir(parents=True);(local/PROJECT).mkdir(parents=True);(local/'references').mkdir()
        shutil.copy(self.script,local/'scripts');self.script=local/'scripts/compose.py'
        for f in ['layouts.txt','miku-layouts.json','fixture-plan.md','fixture-palette.json']:
            shutil.copy(ROOT/'references/layouts.txt',local/'references') if f=='layouts.txt' else shutil.copy(ROOT/PROJECT/f,local/PROJECT)
        fp=local/PROJECT/'fixture-palette.json';p=json.loads(fp.read_text(encoding='utf-8'));p['retail']['shell']='#123456';fp.write_text(json.dumps(p), encoding='utf-8')
        self.runcli('T01','--project','miku-day','--proof')
        self.assertEqual(self.parts(self.read('01-T01'),'background')[0].get('fill'),'#123456')
if __name__=='__main__':unittest.main()
