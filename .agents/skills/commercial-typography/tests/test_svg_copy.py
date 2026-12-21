import importlib.util
import json
import tempfile
import unittest
import xml.etree.ElementTree as E
from pathlib import Path
here=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('check_svg_copy',here.parent/'scripts/check_svg_copy.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Check(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup);self.p=Path(tmp.name)
        self.baseline=here/'fixtures/mini.svg'
        self.scene=E.parse(self.baseline)
        self.c=json.loads((here/'fixtures/approved.json').read_text('utf8'))
    def check(self,base=True):
        svg=self.p/'after.svg';self.scene.write(svg,encoding='utf-8')
        job=self.p/'job.json';job.write_text(json.dumps(self.c),encoding='utf8')
        return m.check(svg,job,self.baseline if base else None)
    def test_first_pass(self):
        self.assertEqual(self.check(False),[])
    def test_approved_copy_only_revision(self):
        self.scene.getroot()[3][0].text='林间小集';self.c['lines'][0]='林间小集'
        self.assertEqual(self.check(),[])
    def test_unapproved_literal(self):
        self.scene.getroot()[3][0].text='林间小集'
        self.assertTrue(any('approved literal' in e for e in self.check()))
    def test_protected_art_and_unauthorised_style(self):
        self.scene.getroot()[1][0].set('r','50');self.scene.getroot()[3][0].set('fill','#fff')
        errs=self.check()
        self.assertTrue(any('artwork' in e for e in errs));self.assertTrue(any('attributes changed' in e for e in errs))
    def test_reflow_does_not_authorize_fill(self):
        self.c['reflow_lines']=[1];self.scene.getroot()[3][0].set('x','150');self.assertEqual(self.check(),[])
        self.scene.getroot()[3][0].set('fill','#fff');self.assertTrue(any('outside approved reflow' in e for e in self.check()))
    def test_wrong_scope_even_when_literal_matches(self):
        self.scene.getroot()[3][2].text='看看这里。';self.c['lines'][2]='看看这里。'
        self.assertTrue(any('outside revision scope' in e for e in self.check()))
    def test_cjk_wrap(self):
        self.c=json.loads((here/'fixtures/bad-wrap.json').read_text('utf8'))
        for node,v in zip(self.scene.getroot()[3],self.c['lines']):node.text=v
        self.assertTrue(any('punctuation at wrap' in e for e in self.check(False)))
    def test_wrong_count_and_bad_config(self):
        self.scene.getroot()[3].remove(self.scene.getroot()[3][0])
        self.assertTrue(any('line count' in e for e in self.check()))
        self.c['edit_lines']=[0]
        with self.assertRaises(ValueError):self.check()
    def test_unsupported_svg_fails_closed(self):
        node=self.scene.getroot()[3][0]
        E.SubElement(node,m.SVG+'tspan').text='换行'
        with self.assertRaises(ValueError):self.check()
if __name__=='__main__':unittest.main()
