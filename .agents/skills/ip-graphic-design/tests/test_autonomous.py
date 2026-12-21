import base64,json,hashlib,subprocess,sys,tempfile,unittest
from copy import deepcopy
from pathlib import Path
from xml.etree import ElementTree as E
from PIL import Image
R=Path(__file__).resolve().parents[1]
N='{http://www.w3.org/2000/svg}'
X='{http://www.w3.org/1999/xlink}href'
class Autonomous(unittest.TestCase):
 def setUp(self):
  d=tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); self.p=Path(d.name)
  Image.new('RGB',(16,24),'#778899').save(self.p/'sample.png')
  self.record={'product':'Test product', 'audience':'Reviewers','channel':'Mobile', 'art_direction':'Use product evidence',
   'facts':{'shape':{'status':'verified','statement':'Rounded','source':'approved photo 1'},'size':{'status':'pending'}},
   'pages':[dict(id='p1',buyer_question='what is it?',evidence='photo 1',first_read='shell',
    composition='large crop plus edge copy',composition_reason='show finish',tool_reason='approved photo with live text',
    mobile='crop without hiding the seam',claims=['shape'])]}
 def cli(self,prog,*args):
  return subprocess.run([sys.executable,str(R/'scripts'/prog),*map(str,args)],capture_output=True,text=True)
 def data(self,obj):
  f=self.p/'job.json'; f.write_text(json.dumps(obj),encoding='utf-8');return f
 def test_no_implicit_fixed_template_render(self):
  r=self.cli('compose.py','T01',self.p/'out','--job',self.data({'product':'T01 MIKU'}))
  self.assertNotEqual(r.returncode,0); self.assertIn('error: fixed templates are opt-in',r.stderr); self.assertNotIn('Traceback',r.stderr); self.assertFalse((self.p/'out').exists())
 def test_job_profile_cannot_enable_history_or_conflict(self):
  f=self.data({'project':'miku-day'})
  for flags in ((),('--project','generic')):
   with self.subTest(flags=flags):
    r=self.cli('compose.py','T01',self.p/'out','--proof','--job',f,*flags)
    self.assertNotEqual(r.returncode,0); self.assertIn('error: job.project conflicts',r.stderr); self.assertNotIn('Traceback',r.stderr)
    self.assertFalse((self.p/'out').exists())
 def test_explicit_generic_production_template(self):
  f=self.data({'product':'test','identity':'test','T01':{'title':'Product','images':{'hero':'sample.png'}}})
  r=self.cli('compose.py','T01',self.p/'out','--job',f,'--template-opt-in')
  self.assertEqual(r.returncode,0,r.stderr); self.assertTrue((self.p/'out/T01.svg').is_file())
 def test_late_batch_failure_writes_no_partial_deliverable(self):
  f=self.data({'product':'test','identity':'test','T01':{'title':'Product','images':{'hero':'sample.png'}}})
  r=self.cli('compose.py','all',self.p/'out','--job',f,'--template-opt-in')
  self.assertNotEqual(r.returncode,0);self.assertIn('Missing artwork T02/packshot',r.stderr)
  self.assertFalse((self.p/'out').exists())
 def test_series_keeps_authorized_geometry_only(self):
  output=[]
  for name in ('Single','Double'):
   f=self.data({'product':name,'identity':'approved series','T01':{'title':name,'images':{'hero':'sample.png'}}})
   out=self.p/name
   r=self.cli('compose.py','T01',out,'--job',f,'--template-opt-in')
   self.assertEqual(r.returncode,0,r.stderr)
   output.append(E.parse(out/'T01.svg').getroot())
  a,b=output
  self.assertEqual([E.tostring(x) for x in a[:3]],[E.tostring(x) for x in b[:3]])
  self.assertIn('Single',[x.text for x in a.iter(N+'text')])
  self.assertIn('Double',[x.text for x in b.iter(N+'text')])
 def test_plan_defaults_autonomous_and_rejects_profiles(self):
  r=self.cli('check_plan.py',self.data(self.record))
  self.assertEqual(r.returncode,0,r.stdout+r.stderr)
  self.assertFalse(json.loads(r.stdout)['visual_approval'])
  for k in ('template','project','profile','legacy_profile'):
   r=self.cli('check_plan.py',self.data(dict(self.record,**{k:'miku-day'})))
   self.assertEqual(r.returncode,2); self.assertIn('cannot import',r.stdout)
 def test_claims_and_authorization(self):
  p=deepcopy(self.record);p['pages'][0]['claims']=['size'];self.assertEqual(self.cli('check_plan.py',self.data(p)).returncode,2)
  p=deepcopy(self.record);p.update(mode='template',template={'source':'brand.pdf'})
  self.assertEqual(self.cli('check_plan.py',self.data(p)).returncode,2)
  p['template']['authorization']='client brief explicitly requests brand.pdf';self.assertEqual(self.cli('check_plan.py',self.data(p)).returncode,0)
 def test_repeated_geometry_reminds_without_automated_art_verdict(self):
  p=deepcopy(self.record); p['pages'].append(dict(p['pages'][0],id='p2',composition=' Large   Crop Plus Edge Copy '))
  r=self.cli('check_plan.py',self.data(p));d=json.loads(r.stdout)
  self.assertEqual(r.returncode,0);self.assertTrue(d['review_notes']);self.assertFalse(d['visual_approval'])
 def test_neutral_renderer_starts_without_old_resources_and_revises_live_copy(self):
  import shutil
  isolated=self.p/'isolated';isolated.mkdir();script=isolated/'render_layout.py';shutil.copy(R/'scripts/render_layout.py',script)
  p={'width':381,'height':229,'layers':[{'id':'background','items':[{'type':'rect','x':0,'y':0,'width':381,'height':229,'fill':'#032E24'}]},
      {'id':'artwork','items':[{'type':'image','x':27,'y':13,'width':132,'height':216,'src':'sample.png'}]},
      {'id':'ornaments','items':[]},{'id':'typography','items':[{'type':'text','x':173,'y':107,'text':'First look','size':17,'font':'DejaVu Sans','fill':'#EEEEEE'}]}]}
  f=self.data(p)
  def emit(stem):
   o=self.p/(stem+'.svg');r=subprocess.run([sys.executable,str(script),str(f),str(o)],capture_output=True,text=True)
   self.assertEqual(r.returncode,0,r.stderr);return E.parse(o).getroot()
  a=emit('a');p['layers'][3]['items'][0]['text']='Second look';self.data(p);b=emit('b')
  self.assertEqual(a.get('viewBox'),'0 0 381 229')
  self.assertEqual([E.tostring(x) for x in a[:3]],[E.tostring(x) for x in b[:3]])
  self.assertEqual(b.find('.//'+N+'text').text,'Second look')
  self.assertEqual(hashlib.sha256(base64.b64decode(a.find('.//'+N+'image').get(X).split(',')[1])).hexdigest(),
     hashlib.sha256((self.p/'sample.png').read_bytes()).hexdigest())
 def test_neutral_no_unsafe_or_fake_assets_no_implicit_defaults(self):
  (self.p/'fake.png').write_text('test')
  for src in ('fake.png','../outside.jpg','https://example.org/photo.png'):
   f=self.data({'width':200,'height':200,'layers':[{'id':'art','items':[{'type':'image','x':0,'y':0,'width':100,'height':100,'src':src}]}]})
   r=self.cli('render_layout.py',f,self.p/'out.svg')
   self.assertNotEqual(r.returncode,0); self.assertFalse((self.p/'out.svg').exists())
  self.assertNotEqual(self.cli('render_layout.py',self.data({'product':'no implicit canvas'}),self.p/'out.svg').returncode,0)
if __name__=='__main__': unittest.main()
