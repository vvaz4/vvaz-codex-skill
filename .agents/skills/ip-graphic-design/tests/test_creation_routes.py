"""Machine checks for the optional design record; not natural-language routing evals."""
import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1]
SCRIPT = SKILL/'scripts/check_plan.py'
spec = importlib.util.spec_from_file_location('check_plan', SCRIPT)
rule = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rule)

class RouteTests(unittest.TestCase):
    def setUp(self):
        self.plan = {
            'product':'Sample desk object','audience':'Example audience','channel':'Example preview',
            'art_direction':'Editorial','facts':{
                'shape':{'status':'verified','statement':'Rounded','source':'R01 real image'},
                'sound':{'status':'concept','statement':'Illustrative setting','source':'Concept sheet C1'},
                'weight':{'status':'pending'},
            },
            'pages':[dict.fromkeys(('id','buyer_question','evidence','first_read','composition',
                         'composition_reason','tool_reason','mobile'),'example')]
        }
    def reasons(self, purpose, claims, **fields):
        p = copy.deepcopy(self.plan)
        if purpose is not None: p['creation_mode']=purpose
        p.update(fields)
        p['pages'][0]['claims']=claims
        return rule.check(p)[0]
    def test_legacy_verified_only(self):
        self.assertEqual(self.reasons(None,['shape']),[])
        self.assertIn('unverified claim',str(self.reasons(None,['sound'])))
    def test_production_cannot_relabel_concept_by_disclosure(self):
        self.assertIn('unverified claim',str(self.reasons('commercial_production',['sound'],concept_disclosure='Test only')))
    def test_concept_permits_both_source_classes(self):
        self.assertEqual(self.reasons('commercial_concept',['shape','sound'],concept_disclosure='Fictional specs'),[])
    def test_concept_needs_nonblank_disclosure(self):
        self.assertIn('concept_disclosure',str(self.reasons('commercial_concept',['sound'],concept_disclosure=' ')))
    def test_concept_lacks_provenance(self):
        self.plan['facts']['sound']['source']=''
        self.assertIn('fact sound.source',str(self.reasons('commercial_concept',['sound'],concept_disclosure='Fictional')))
    def test_exploration_can_be_abstract_without_specs(self):
        self.assertEqual(self.reasons('creative_exploration',[]),[])
    def test_exploration_can_stage_concept_numbers(self):
        self.assertEqual(self.reasons('creative_exploration',['sound'],concept_disclosure='Fictional'),[])
        self.assertIn('concept_disclosure',str(self.reasons('creative_exploration',['sound'])))
    def test_no_mode_allows_undeclared_or_pending_claims(self):
        for mode in rule.CREATION_MODES:
            with self.subTest(mode=mode):
                r=self.reasons(mode,['missing','weight',{}],concept_disclosure='Fictional')
                self.assertEqual(len(r),3)
    def test_unknown_mode_does_not_fall_back_to_concept(self):
        self.assertIn('invalid creation_mode',self.reasons('sandbox',['sound']))
    def test_subject_mode_does_not_grant_layout_authorization(self):
        self.assertIn('autonomous mode cannot import',str(self.reasons('commercial_concept',[],
            concept_disclosure='Not real',template={'source':'S','authorization':'A'})))
        self.assertIn('template needs',str(self.reasons('commercial_concept',[],concept_disclosure='Not real',mode='template')))
        self.assertEqual(self.reasons('creative_exploration',[],mode='template',
                       template={'source':'Named','authorization':'For current task'}),[])
    def test_revisions_are_orthogonal_with_versions(self):
        for k in ('precise_edit','creative_refinement','redesign'):
            r={'permission':k,'baseline':'V1','version':'V2','scope':'top rail','protected':'background'}
            self.assertEqual(self.reasons('creative_exploration',[],revision=r),[])
            r['version']='V1'
            self.assertIn('cannot equal baseline',str(self.reasons('commercial_production',[],revision=r)))
    def test_invalid_revision_structure_rejected(self):
        self.assertIn('revision must be an object',self.reasons(None,[],revision=[]))
        self.assertIn('invalid revision.permission',self.reasons(None,[],revision={'permission':'anything'}))
    def test_cli_report_never_grants_visual_approval(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'record.json'
            self.plan.update(creation_mode='commercial_concept',concept_disclosure='Not an actual product')
            self.plan['pages'][0]['claims']=['sound']
            p.write_text(json.dumps(self.plan),encoding='utf-8')
            x=subprocess.run([sys.executable,str(SCRIPT),str(p)],capture_output=True,text=True)
            self.assertEqual(x.returncode,0,x.stdout+x.stderr)
            self.assertFalse(json.loads(x.stdout)['visual_approval'])
