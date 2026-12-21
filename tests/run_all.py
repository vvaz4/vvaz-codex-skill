"""Core checks in an isolated process; never use ImageGen or host configuration."""
from pathlib import Path
import os, sys, subprocess
R=Path(__file__).resolve().parents[1]
S=R/'.agents/skills'
env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1')
def run(*args):
    subprocess.run([sys.executable, *map(str,args)],cwd=R,env=env,check=True)
for name in ('product-identity-lock','commercial-typography','ip-graphic-design'):
    run('-m','unittest','discover','-s',S/name/'tests','-q')
run(S/'ip-graphic-design/scripts/smoke_v3.py')

# Installation checks: test the assembled package, not the development workspace.
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit, unquote
import hashlib, json, re, shutil
from PIL import Image
manifest=json.loads((R/'MANIFEST.json').read_text('utf8'))
assert {p.parent.name for p in S.glob('*/SKILL.md')}==set(manifest['skills'])
for p in list(S.rglob('*.md'))+list(R.glob('*.md')):
    for target in re.findall(r'\]\(([^)\s]+)\)',p.read_text('utf-8-sig')):
        url=urlsplit(target)
        if url.scheme or url.netloc or not url.path:
            continue
        dest=(p.parent/unquote(url.path)).resolve()
        assert dest.is_relative_to(R) and dest.exists(), f'{p.relative_to(R)}: {target}'
with TemporaryDirectory(prefix='ipcd-v4-') as tmp:
    t=Path(tmp)
    module=t/'generic only'
    (module/'scripts').mkdir(parents=True)
    (module/'references').mkdir()
    shutil.copy(S/'ip-graphic-design/scripts/compose.py',module/'scripts')
    shutil.copy(S/'ip-graphic-design/references/layouts.txt',module/'references')
    run(module/'scripts/compose.py','T01',t/'proof','--proof')
    assert (t/'proof/T01.svg').is_file()
    run(S/'product-identity-lock/scripts/verify.py',S/'product-identity-lock/references/generic.pending.json','--json')
    source=t/'synthetic.png'
    Image.new('RGB',(60,40),'#ccd2db').save(source)
    archive=S/'visual-quality-review/archive.py'
    run(archive,t/'archive','60x40',source)
    run(archive,t/'archive','61x40',source)
    good=json.loads((t/'archive/V01/manifest.json').read_text('utf-8'))[0]
    bad=json.loads((t/'archive/V02/manifest.json').read_text('utf-8'))[0]
    assert good['size_ok'] and not bad['size_ok']
    assert good['sha256']==hashlib.sha256(source.read_bytes()).hexdigest()
    assert (t/'archive/V01/contact.jpg').is_file()
print('PASS: package references, generic-only proof, pending manifest and archive positive/negative sizes.')

# Public-package boundaries. Not a general rights detector.
assert manifest['version'] == '4.0.0' and manifest['cases_bundled'] is False
assert set(manifest['creation_modes'])=={'commercial_production','commercial_concept','creative_exploration'}
assert not any((R/p).exists() for p in ('optional-skills','compatibility','validation'))
assert not any(S.rglob('projects'))
# The GitHub checkout also contains Git metadata and two published downloads.
downloads = {
    R/'downloads/VVAZ_Commercial_Design_Skill_V4.0_Public.zip',
    R/'downloads/Premium_Consumer_Electronics_可选风格包_1.0.zip',
}
for p in R.rglob('*'):
    if p.is_relative_to(R/'.git'):
        continue
    assert not p.is_symlink(), p.name
    if not p.is_file() or p in downloads: continue
    assert p.suffix.lower() not in {'.jpg','.jpeg','.png','.webp','.ttf','.otf','.woff','.pdf','.zip'},p.name
    # Guard against accidental redistribution of project content or user paths.
    if p==Path(__file__).resolve(): continue
    data=p.read_text('utf-8-sig')
    assert not re.search(r'/(?:workspace|mnt|home|Users)/|[A-Za-z]:\\|ROSESELSA|BLUE[ -]HOUR|@gmail\.com|Pingu',data,re.I),f'private content in {p.name}'
print('PASS: V4 manifest, no case or third-party binary assets, no known personal paths or case identifiers.')
