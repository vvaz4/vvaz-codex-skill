#!/usr/bin/env python3
"""Offline V3 product-lock gate. No image generation or external services."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

HASH = re.compile(r'[0-9a-f]{64}\Z')
KEY = re.compile(r'[A-Za-z][A-Za-z0-9_.-]{0,80}\Z')
RASTER_TYPES = {'.png':'PNG', '.jpg':'JPEG', '.jpeg':'JPEG', '.webp':'WEBP'}
MAX_EDGE = 16384
MAX_PIXELS = 40_000_000
MAX_ENCODED_BYTES = 192 * 1024 * 1024


class Invalid(ValueError):
    pass


def must(cond, msg):
    if not cond:
        raise Invalid(msg)


def exact(d, keys, label):
    must(isinstance(d, dict) and set(d) == set(keys.split()), label + ': required/exact keys: ' + keys)


def nonblank(v):
    return isinstance(v, str) and bool(v.strip())


def ids(obj, name):
    must(isinstance(obj, dict) and obj and all(KEY.fullmatch(k) for k in obj), 'invalid or empty ' + name)


def names(seq, allowed, label, nonempty=False):
    must(isinstance(seq, list) and (not nonempty or seq) and all(isinstance(k, str) and k in allowed for k in seq), 'unknown or empty ' + label)
    must(len(set(seq)) == len(seq), 'duplicate ' + label)


def approval(obj, where):
    if obj is None:
        return False
    exact(obj, 'reviewer evidence', where)
    must(all(nonblank(x) for x in obj.values()), where + ': reviewer and traceable evidence required')
    return True


def no_dups(pairs):
    obj = dict(pairs)
    must(len(obj) == len(pairs), 'duplicate JSON object key')
    return obj


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'), object_pairs_hook=no_dups)


def verify_raster(f, rel, size):
    """Check type and container, then independently decode the complete static raster."""
    try:
        from PIL import Image, ImageFile
    except ImportError as e:
        raise Invalid('Pillow required to validate registered image files') from e
    declared = RASTER_TYPES.get(Path(rel).suffix.lower())
    must(declared, 'unsupported raster extension: ' + rel)
    must(not ImageFile.LOAD_TRUNCATED_IMAGES, 'strict raster decoding required; disable LOAD_TRUNCATED_IMAGES')
    must(0 < size <= MAX_ENCODED_BYTES, 'empty or oversized raster: ' + rel)
    try:
        f.seek(0)
        with Image.open(f, formats=['PNG','JPEG','WEBP']) as image:
            must(image.format == declared, 'raster extension/content mismatch: ' + rel)
            w, h = image.size
            must(0 < w <= MAX_EDGE and 0 < h <= MAX_EDGE and w*h <= MAX_PIXELS, 'invalid or oversized raster dimensions: ' + rel)
            must(getattr(image,'n_frames',1) == 1 and not getattr(image,'is_animated',False), 'single-frame static raster required: ' + rel)
            image.verify()
        # Pillow verifies image data but some plugins ignore an incomplete container trailer.
        if declared == 'PNG':
            f.seek(-12,2)
            must(f.read() == bytes.fromhex('0000000049454e44ae426082'), 'invalid PNG end chunk: ' + rel)
        elif declared == 'JPEG':
            f.seek(-2,2)
            must(f.read() == bytes.fromhex('ffd9'), 'invalid JPEG end marker: ' + rel)
        elif declared == 'WEBP':
            f.seek(0)
            head = f.read(12)
            must(head[:4] == b'RIFF' and head[8:] == b'WEBP' and int.from_bytes(head[4:8],'little')+8 == size,
                 'invalid WebP container length: ' + rel)
        # verify() invalidates the first image object. Reopen the same descriptor
        # used for hashing. JPEG verify() alone, in particular, does not decode.
        f.seek(0)
        with Image.open(f, formats=[declared]) as image:
            image.load()
    except Invalid:
        raise
    except (OSError, SyntaxError, ValueError, EOFError, Image.DecompressionBombError) as e:
        raise Invalid('invalid/damaged or oversized raster: ' + rel) from e


def verify_file(root, rel, expected):
    must(nonblank(rel) and not Path(rel).is_absolute() and not re.match(r'^[A-Za-z]:', rel)
         and '\\' not in rel and '..' not in Path(rel).parts, 'asset must be a local relative path')
    path = (root / rel).resolve()
    must(root in path.parents and path.is_file(), 'missing or out-of-project file: ' + rel)
    must(isinstance(expected, str) and HASH.fullmatch(expected), 'invalid sha256: ' + rel)
    h = hashlib.sha256()
    with path.open('rb') as f:
        size = f.seek(0,2)
        must(0 < size <= MAX_ENCODED_BYTES, 'empty or oversized raster: ' + rel)
        f.seek(0)
        for block in iter(lambda: f.read(1024*1024), b''):
            h.update(block)
        must(h.hexdigest() == expected, 'file differs from registered sha256: ' + rel)
        verify_raster(f, rel, size)
    return path


def pixels(source, target, xy):
    """At integer translation prove every fully opaque source pixel is unchanged."""
    try:
        from PIL import Image, ImageChops
    except ImportError as e:
        raise Invalid('Pillow needed for pixel reuse check') from e
    must(isinstance(xy, list) and len(xy) == 2 and all(type(i) is int and i >= 0 for i in xy), 'invalid position')
    with Image.open(source) as src, Image.open(target) as dst:
        must(src.width * src.height <= 40_000_000 and dst.width * dst.height <= 40_000_000, 'split large proof into approved panels before pixel check')
        x, y = xy
        must(x + src.width <= dst.width and y + src.height <= dst.height, 'master extends beyond output')
        a = src.convert('RGBA')
        b = dst.crop((x, y, x+src.width, y+src.height)).convert('RGBA')
        mask = a.getchannel('A').point(lambda v: 255 if v == 255 else 0)
        count = mask.histogram()[255]
        must(count > 0, 'no fully opaque pixels to verify; use reviewed_render')
        for l, r in zip(a.split(), b.split()):
            diff = ImageChops.multiply(ImageChops.difference(l, r), mask)
            must(diff.getbbox() is None, 'protected product pixels changed')
        return count


CREATION_MODES = ('commercial_production', 'commercial_concept', 'creative_exploration')


def verify(master, outputs, mode, creation_mode='commercial_production'):
    must(creation_mode in CREATION_MODES, 'invalid creation mode')
    must(mode != 'release' or creation_mode == CREATION_MODES[0],
         'concept or exploration cannot use the commercial release gate')
    accept_concept = mode == 'review' and creation_mode != CREATION_MODES[0]
    root = master.resolve().parent
    m = load(master)
    exact(m, 'version project revision scope invariants facts views recipes', 'master')
    must(m['version'] == '3.0' and all(nonblank(m[k]) for k in ('project','revision')) and m['scope'] in ('project','fixture'), 'invalid master identity/scope')
    scope = m['scope']
    must(mode != 'test' or scope == 'fixture', 'test requires isolated fixture')
    must(mode != 'release' or scope == 'project', 'fixture cannot be released')
    inv, facts, views, recipes = (m[k] for k in ('invariants','facts','views','recipes'))
    ids(inv, 'invariants'); ids(views, 'views'); ids(recipes, 'recipes')
    must(isinstance(facts, dict) and all(KEY.fullmatch(k) for k in facts), 'invalid facts')
    must(all(nonblank(v) for v in inv.values()), 'invariants must be human-readable')
    for k,f in facts.items():
        exact(f, 'state value source', k)
        must(f['state'] in ('concept','verified','unknown'), 'invalid fact state: ' + k)
        if f['state'] == 'unknown':
            must(f['value'] is None, 'unknown fact cannot have a value: ' + k)
        else:
            must(nonblank(f['value']) and nonblank(f['source']), 'missing fact value/source: ' + k)
    pending = []
    paths = {}
    for k,v in views.items():
        exact(v, 'state file sha256 approval checks', k)
        names(v['checks'], inv, k + ' invariant', True)
        must(v['state'] in ('pending','approved'), 'invalid master approval state: ' + k)
        approved = approval(v['approval'], k + ' approval')
        must(approved == (v['state']=='approved'), 'master state and approval disagree: ' + k)
        if v['file'] is None:
            must(v['sha256'] is None and not approved, 'approved asset missing or hash without file: ' + k)
        else:
            paths[k] = verify_file(root, v['file'], v['sha256'])
        if not approved:
            pending.append(k)
    for k,required in recipes.items():
        names(required, views, k + ' view', True)
    report = {'mode':mode, 'creation_mode':creation_mode, 'is_concept_review':accept_concept, 'scope':scope, 'project':m['project'], 'revision':m['revision'], 'pending_views':pending, 'outputs':[], 'release_authorized':False}
    if outputs is None:
        must(mode=='review', 'test/release requires output manifest')
        report['status']='PENDING' if pending else 'STRUCTURE_OK'
        return report
    rec = load(outputs)
    exact(rec, 'version project revision masters_sha256 items', 'outputs')
    must(all(rec[k] == m[k] for k in ('version','project','revision')), 'wrong project or revision')
    must(rec['masters_sha256']==hashlib.sha256(master.read_bytes()).hexdigest(), 'master manifest pin mismatch')
    must(isinstance(rec['items'],list) and rec['items'], 'empty output manifest')
    seen = set()
    for out in rec['items']:
        exact(out, 'id recipe file sha256 uses claims checks approval', 'output')
        key = out['id']
        must(isinstance(key,str) and KEY.fullmatch(key) and key not in seen, 'invalid/duplicate output ID')
        seen.add(key)
        recipe = out['recipe']
        must(isinstance(recipe,str) and recipe in recipes, 'unknown output recipe')
        path = verify_file(root, out['file'], out['sha256'])
        must(isinstance(out['claims'],dict), 'claims must be a map of factual copy tokens')
        for k,val in out['claims'].items():
            must(k in facts and (facts[k]['state']=='verified' or (accept_concept and facts[k]['state']=='concept'))
                 and val==facts[k]['value'], 'unverified or changed product claim: ' + k)
        uses = out['uses']
        must(isinstance(uses,dict) and set(uses)==set(recipes[recipe]), 'expected exact view inventory for ' + recipe)
        required = set()
        matched = {}
        unapproved = []
        for vk,u in uses.items():
            v = views[vk]
            exact(u,'source_sha256 method xy', vk)
            must(vk in paths and u['source_sha256']==v['sha256'], 'missing/unpinned source: ' + vk)
            must(u['method']=='pixel_reuse' or (path != paths[vk] and out['sha256'] != v['sha256']), 'a reviewed render cannot simply copy or point to its source')
            if v['state']!='approved':
                unapproved.append(vk)
            if u['method']=='pixel_reuse':
                matched[vk] = pixels(paths[vk], path, u['xy'])
            elif u['method']=='reviewed_render':
                must(u['xy'] is None, 'manual view may not claim pixel coordinates')
            else:
                raise Invalid('unknown lineage method')
            required.update(v['checks'])
        checks = out['checks']
        must(isinstance(checks,dict) and set(checks)<=required, 'invalid visual checklist')
        must(all(isinstance(v,str) and v in ('pass','fail','unseen') for v in checks.values()), 'unknown visual check result')
        incomplete=sorted(k for k in required if checks.get(k)!='pass')
        ok = approval(out['approval'], key+' output approval')
        eligible = ok and not incomplete and not unapproved
        must(not ok or eligible, 'approval conflicts with missing/failed checks or unapproved source')
        if mode!='review':
            must(eligible, f'{key}: not ready; pending masters={unapproved}, unpassed={incomplete}, output approval={ok}')
        report['outputs'].append({'id':key,'eligible_with_recorded_approval':eligible,'unapproved_sources':unapproved,'unpassed':incomplete,'exact_opaque_pixels':matched})
    can = all(i['eligible_with_recorded_approval'] for i in report['outputs'])
    report['status'] = ('RELEASE_GATE_PASSED' if mode=='release' else 'FIXTURE_PASS' if mode=='test' else 'REVIEWED_NOT_RELEASED' if can else 'PENDING')
    # File records are not external authorization: do not publish or trigger a generator.
    return report


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('master',type=Path); p.add_argument('--outputs',type=Path); p.add_argument('--mode',choices=['review','release','test'],default='review'); p.add_argument('--json',action='store_true')
    p.add_argument('--creation-mode', choices=CREATION_MODES, default=CREATION_MODES[0])
    a=p.parse_args(argv)
    try:
        result=verify(a.master, a.outputs, a.mode, a.creation_mode); code=0
    except (Invalid, OSError, ValueError, TypeError, KeyError, IndexError) as e:
        result={'status':'BLOCK','mode':a.mode,'error':str(e),'release_authorized':False}; code=2
    print(json.dumps(result,ensure_ascii=False,indent=2) if a.json else result['status']+': '+str(result.get('error') or result.get('outputs') or result.get('pending_views')))
    return code


if __name__=='__main__':
    sys.exit(main())
