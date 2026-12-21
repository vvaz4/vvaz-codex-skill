"""Validate a project's design decision record, not its claims or artistic quality."""
import argparse
import json
import sys
from pathlib import Path

CREATION_MODES = ('commercial_production', 'commercial_concept', 'creative_exploration')

def check(plan):
    errors = []
    def field(obj, key, where):
        if not isinstance(obj.get(key), str) or not obj[key].strip():
            errors.append(f'{where}.{key}: non-empty text required')
    if not isinstance(plan, dict):
        return ['plan must be a JSON object'], []
    for key in ('product', 'audience', 'channel', 'art_direction'):
        field(plan, key, 'plan')
    # Purpose and layout are independent axes. Missing purpose keeps V3.4's
    # verified-only behavior for interoperating legacy plans.
    purpose = plan.get('creation_mode', 'commercial_production')
    if purpose not in CREATION_MODES:
        errors.append('invalid creation_mode')
    is_concept = purpose in CREATION_MODES[1:]
    if purpose == 'commercial_concept':
        field(plan, 'concept_disclosure', 'plan')
    if 'revision' in plan:
        rev = plan['revision']
        if not isinstance(rev, dict):
            errors.append('revision must be an object')
        else:
            if rev.get('permission') not in ('precise_edit', 'creative_refinement', 'redesign'):
                errors.append('invalid revision.permission')
            for k in ('baseline', 'version', 'scope', 'protected'):
                field(rev, k, 'revision')
            if rev.get('baseline') and rev.get('baseline') == rev.get('version'):
                errors.append('revision version cannot equal baseline')
    mode = plan.get('mode', 'autonomous')
    if mode not in ('autonomous','template'):
        errors.append('invalid mode')
    if mode == 'autonomous' and any(k in plan for k in ('template','template_id','project','profile','legacy_profile')):
        errors.append('autonomous mode cannot import a template or legacy profile')
    if mode == 'template':
        trade = plan.get('template')
        if not isinstance(trade,dict):
            errors.append('template needs a named source and explicit authorization')
        else:
            for key in ('source','authorization'):
                field(trade,key,'template')
    facts = plan.get('facts', {})
    if not isinstance(facts,dict):
        errors.append('facts must be an object')
        facts = {}
    for k,v in facts.items():
        if not isinstance(v,dict) or v.get('status') not in ('verified','pending','concept'):
            errors.append(f'fact {k}: status must be verified, pending, or concept')
        elif v['status'] in ('verified','concept'):
            field(v,'statement',f'fact {k}')
            field(v,'source',f'fact {k}')
    pages = plan.get('pages')
    if not isinstance(pages,list) or not pages:
        return errors+['pages must be a non-empty list'], []
    seen, signatures, notes = set(), {}, []
    for i,page in enumerate(pages,1):
        if not isinstance(page,dict):
            errors.append(f'page {i}: must be an object')
            continue
        for k in ('id','buyer_question','evidence','first_read','composition','composition_reason','tool_reason','mobile'):
            field(page,k,f'page {i}')
        id_ = page.get('id')
        if isinstance(id_,str):
            if id_ in seen:
                errors.append(f'duplicate page id: {id_}')
            seen.add(id_)
        refs = page.get('claims',[])
        if not isinstance(refs,list):
            errors.append(f'page {i}.claims: list required')
        else:
            for ref in refs:
                fact = facts.get(ref) if isinstance(ref, str) else None
                state = fact.get('status') if isinstance(fact, dict) else None
                if state == 'concept' and is_concept:
                    if purpose == 'creative_exploration':
                        field(plan, 'concept_disclosure', 'plan')
                elif state != 'verified':
                    errors.append(f'page {i}: unverified claim {ref!r}')
        motif = page.get('composition')
        if isinstance(motif,str) and motif.strip():
            signatures.setdefault(' '.join(motif.casefold().split()),[]).append(id_)
    for key, ids in signatures.items():
        if len(ids)>1:
            notes.append(f'Review repeated composition {key!r}: {ids}. Justify on actual artwork, not keyword differences.')
    return errors,notes

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('plan', type=Path)
    args=p.parse_args()
    try:
        problems,notes=check(json.loads(args.plan.read_text(encoding='utf-8-sig')))
    except (OSError,ValueError) as exc:
        problems,notes=[str(exc)],[]
    print(json.dumps({'status':'PLAN_RECORD_INVALID' if problems else 'PLAN_RECORD_VALID',
        'errors':problems,'review_notes':notes,'visual_approval':False},ensure_ascii=False,indent=2))
    return 2 if problems else 0

if __name__=='__main__':
    sys.exit(main())
