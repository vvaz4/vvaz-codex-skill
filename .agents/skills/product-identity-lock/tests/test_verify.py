import copy, hashlib, importlib.util, json, pathlib, subprocess, sys, tempfile, unittest
from PIL import Image
P = pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('product_gate',P/'scripts/verify.py')
gate=importlib.util.module_from_spec(spec); spec.loader.exec_module(gate)

def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,o): p.write_text(json.dumps(o,ensure_ascii=False),encoding='utf-8')
def approved(): return {'reviewer':'SYNTHETIC TEST','evidence':'fixture/test-only:review-v01'}
class Check(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup); self.root=d=pathlib.Path(tmp.name)
        self.master=d/'lock.json'; self.output=d/'out.json'
        src=Image.new('RGBA',(7,6),(0,0,0,0))
        for i in range(1,6): src.putpixel((i,3),(31,44+i,155,255))
        src.save(d/'cut.png')
        canvas=Image.new('RGBA',(16,12),'white'); canvas.alpha_composite(src,(3,2)); canvas.save(d/'derived.png')
        self.m={'version':'3.0','project':'fixture-shape','revision':'r01','scope':'fixture',
          'invariants':{'notch':'test mark remains on top'},'facts':{'size':{'state':'concept','value':'7 px','source':'synthetic estimate'}},
          'views':{'front':{'state':'approved','file':'cut.png','sha256':digest(d/'cut.png'),'approval':approved(),'checks':['notch']}},
          'recipes':{'listing':['front']}}
        self.o={'version':'3.0','project':'fixture-shape','revision':'r01','masters_sha256':None,'items':[{'id':'preview','recipe':'listing','file':'derived.png','sha256':digest(d/'derived.png'),'uses':{'front':{'source_sha256':digest(d/'cut.png'),'method':'pixel_reuse','xy':[3,2]}},'claims':{},'checks':{'notch':'pass'},'approval':approved()}]}
        self.out=self.o['items'][0]; self.write()
    def write(self):
        dump(self.master,self.m); self.o['masters_sha256']=digest(self.master); dump(self.output,self.o)
    def run_gate(self,mode='test'):
        return gate.verify(self.master,self.output,mode)
    def assert_block(self,reason):
        with self.assertRaisesRegex(gate.Invalid,reason): self.run_gate()
    def test_exact_opaque_pixels(self):
        r=self.run_gate();self.assertEqual(r['status'],'FIXTURE_PASS');self.assertEqual(r['outputs'][0]['exact_opaque_pixels']['front'],5);self.assertFalse(r['release_authorized'])
    def test_fixture_not_release(self):
        with self.assertRaisesRegex(gate.Invalid,'fixture'): self.run_gate('release')
    def test_stale_registry(self):
        self.m['revision']='r02';dump(self.master,self.m);self.assert_block('wrong project or revision')
    def test_changed_manifest(self):
        self.m['invariants']['notch']='different design';dump(self.master,self.m);self.assert_block('manifest pin')
    def test_changed_source(self):
        with (self.root/'cut.png').open('ab') as f:f.write(b'changed')
        self.assert_block('sha256')
    def test_changed_output(self):
        with (self.root/'derived.png').open('ab') as f:f.write(b'changed')
        self.assert_block('sha256')
    def test_wrong_file(self):
        self.out['file']='different.png';self.write();self.assert_block('missing or out')
    def test_source_substitution(self):
        self.out['uses']['front']['source_sha256']='0'*64;self.write(); self.assert_block('unpinned')
    def test_one_changed_protected_pixel(self):
        p=self.root/'derived.png'
        with Image.open(p) as i: a=i.copy()
        a.putpixel((4,5),(31,47,155,255));a.save(p);self.out['sha256']=digest(p);self.write();self.assert_block('pixels changed')
    def test_move_out_of_canvas(self):
        self.out['uses']['front']['xy']=[12,2];self.write();self.assert_block('beyond output')
    def test_wrong_inventory(self):
        self.out['uses']={};self.write();self.assert_block('view inventory')
    def test_unapproved_source(self):
        v=self.m['views']['front'];v.update(state='pending',approval=None);self.write();self.assert_block('approval conflicts')
    def test_false_approval(self):
        self.m['views']['front']['approval']={'reviewer':'example','evidence':''};self.write();self.assert_block('evidence required')
    def test_concept_claim(self):
        self.out['claims']['size']='7 px';self.write();self.assert_block('unverified')
    def test_concept_reviews_can_compare_known_fiction_only(self):
        self.out['claims']['size']='7 px'; self.write()
        for m in ('commercial_concept','creative_exploration'):
            with self.subTest(mode=m):
                r=gate.verify(self.master,self.output,'review',m)
                self.assertEqual(r['status'],'REVIEWED_NOT_RELEASED')
                self.assertTrue(r['is_concept_review'])
                self.assertFalse(r['release_authorized'])
        self.out['claims']['size']='70 px'; self.write()
        with self.assertRaisesRegex(gate.Invalid,'changed product claim'):
            gate.verify(self.master,self.output,'review','commercial_concept')

    def test_concept_cannot_use_commercial_release_gate(self):
        self.m['scope']='project'; self.out['claims']['size']='7 px'; self.write()
        for m in ('commercial_concept','creative_exploration'):
            with self.subTest(m=m):
                with self.assertRaisesRegex(gate.Invalid,'cannot use the commercial release gate'):
                    gate.verify(self.master,self.output,'release',m)
        with self.assertRaisesRegex(gate.Invalid,'unverified'):
            gate.verify(self.master,self.output,'release')

    def test_concept_does_not_allow_unknown_claims(self):
        self.m['facts']['x']={'state':'unknown','value':None,'source':None}
        self.out['claims']['x']='unknown'; self.write()
        with self.assertRaisesRegex(gate.Invalid,'unverified'):
            gate.verify(self.master,self.output,'review','commercial_concept')

    def test_manual_missing_check(self):
        self.out['uses']['front'].update(method='reviewed_render',xy=None);self.out['checks']={};self.out['approval']=None
        self.write();self.assertEqual(self.run_gate('review')['status'],'PENDING');self.assert_block('not ready')
    def test_manual_evidence_logged_not_pixels_verified(self):
        self.out['uses']['front'].update(method='reviewed_render',xy=None);self.write()
        self.assertEqual(self.run_gate()['outputs'][0]['exact_opaque_pixels'],{})
    def test_unseen_cannot_be_approved(self):
        self.out['checks']['notch']='unseen';self.write();self.assert_block('approval conflicts')
    def test_directory_escape(self):
        self.out['file']='../cut.png';self.write();self.assert_block('local relative')
    def test_symlink_escape(self):
        with tempfile.TemporaryDirectory() as outside:
            src = pathlib.Path(outside) / 'a'
            src.write_bytes((self.root / 'derived.png').read_bytes())
            try:
                (self.root / 'link.png').symlink_to(src)
            except OSError as error:
                if getattr(error, 'winerror', None) == 1314:
                    self.skipTest('Windows requires permission to create symbolic links')
                raise
            self.out['file']='link.png';self.write();self.assert_block('out-of-project')
    def test_pending_project_example(self):
        result=gate.verify(P/'references/generic.pending.json',None,'review');self.assertEqual(result['status'],'PENDING');self.assertIn('front',result['pending_views'])
    def test_cli_exit_on_fixture_release(self):
        proc=subprocess.run([sys.executable,str(P/'scripts/verify.py'),str(self.master),'--outputs',str(self.output),'--mode','release','--json'],capture_output=True,text=True)
        self.assertEqual(proc.returncode,2);self.assertEqual(json.loads(proc.stdout)['status'],'BLOCK')

    # P0: rendered/manual paths must validate actual, complete deliverable bytes.
    def register_manual(self, file):
        self.out['uses']['front'].update(method='reviewed_render',xy=None)
        self.out.update(file=file,sha256=digest(self.root/file))
        self.write()
    def raw_output(self, file, data):
        (self.root/file).write_bytes(data); self.register_manual(file)
    def test_txt_even_if_manually_approved(self):
        self.raw_output('not-a-picture.txt',b'checked');self.assert_block('unsupported raster extension')
    def test_text_disguised_as_png(self):
        self.raw_output('bad.png',b'plain text only');self.assert_block('invalid/damaged')
    def test_png_with_jpg_extension(self):
        self.raw_output('wrong.jpg',(self.root/'derived.png').read_bytes());self.assert_block('mismatch')
    def test_non_image_registered_pending_master(self):
        p=self.root/'pending.png';p.write_bytes(b'not an image')
        self.m['views']['front'].update(state='pending',approval=None,file=p.name,sha256=digest(p))
        self.write()
        with self.assertRaisesRegex(gate.Invalid,'invalid/damaged'): gate.verify(self.master,None,'review')
    def test_png_missing_one_iend_byte(self):
        self.raw_output('partial.png',(self.root/'derived.png').read_bytes()[:-1]);self.assert_block('invalid')
    def test_png_full_decode_not_only_crc(self):
        import struct, zlib
        data=(self.root/'derived.png').read_bytes();pos=8;buf=bytearray(data[:8])
        while pos<len(data):
            length=struct.unpack_from('>I',data,pos)[0];kind=data[pos+4:pos+8];part=data[pos+8:pos+8+length]
            if kind==b'IDAT': part=b'not zlib compressed pixel data'
            buf+=struct.pack('>I',len(part))+kind+part+struct.pack('>I',zlib.crc32(kind+part))
            pos+=12+length
        self.raw_output('crc-valid-bad-raster.png',bytes(buf));self.assert_block('invalid/damaged')
    def test_truncated_jpeg(self):
        p=self.root/'temp.jpg';Image.new('RGB',(12,8),'ivory').save(p)
        self.raw_output('partial.jpeg',p.read_bytes()[:-2]);self.assert_block('invalid')
    def test_excessive_single_dimension(self):
        p=self.root/'panorama.png';Image.new('L',(gate.MAX_EDGE+1,1),0).save(p)
        self.register_manual(p.name);self.assert_block('dimensions')
    def test_excessive_area_before_decode(self):
        import struct, zlib
        data=bytearray((self.root/'derived.png').read_bytes())
        data[16:24]=struct.pack('>II',7200,7200)
        data[29:33]=struct.pack('>I',zlib.crc32(data[12:29]))
        self.raw_output('oversized.png',data);self.assert_block('dimensions')
    def test_zero_dimensions(self):
        import struct,zlib
        data=bytearray((self.root/'derived.png').read_bytes());data[16:24]=struct.pack('>II',0,2)
        data[29:33]=struct.pack('>I',zlib.crc32(data[12:29]));self.raw_output('zero.png',data)
        self.assert_block('invalid')
    def test_animated_png_not_deliverable(self):
        p=self.root/'animated.png';a=Image.new('RGB',(6,5),'navy'); b=Image.new('RGB',(6,5),'red')
        a.save(p,save_all=True,append_images=[b],duration=13,loop=0)
        self.register_manual(p.name);self.assert_block('single-frame static')
    def test_same_path_no_manual_credit(self):
        self.register_manual('cut.png');self.assert_block('copy or point')
    def test_identical_bytes_under_new_filename_no_manual_credit(self):
        self.raw_output('renamed.png',(self.root/'cut.png').read_bytes());self.assert_block('copy or point')
    def test_same_pixel_master_reuse_remains_valid(self):
        self.out.update(file='cut.png',sha256=digest(self.root/'cut.png'))
        self.out['uses']['front']['xy']=[0,0];self.write();self.assertEqual(self.run_gate()['outputs'][0]['exact_opaque_pixels'],{'front':5})
    def test_genuine_static_jpeg_webp_manual(self):
        for ext in ('.JPG','.jpeg','.webp'):
            with self.subTest(ext=ext):
                p=self.root/('static'+ext)
                Image.new('RGB',(19,11),(45,80,71)).save(p)
                self.register_manual(p.name)
                r=self.run_gate()
                self.assertEqual(r['status'],'FIXTURE_PASS');self.assertEqual(r['outputs'][0]['exact_opaque_pixels'],{})
                self.assertFalse(r['release_authorized'])
    def test_cli_manual_fixture_txt_release_block(self):
        # Isolated temporary files only, project-shaped records exercise the real release branch.
        self.m['scope']='project';self.raw_output('bad.txt',b'dummy only')
        proc=subprocess.run([sys.executable,str(P/'scripts/verify.py'),str(self.master),'--outputs',str(self.output),'--mode','release','--json'],capture_output=True,text=True)
        self.assertEqual(proc.returncode,2);r=json.loads(proc.stdout);self.assertEqual(r['status'],'BLOCK');self.assertFalse(r['release_authorized'])

if __name__=='__main__': unittest.main()
