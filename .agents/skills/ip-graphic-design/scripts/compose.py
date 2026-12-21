"""Opt-in legacy preset renderer; not the autonomous design path. Optional PNG via resvg-py."""
from pathlib import Path
from html import escape
import argparse,json,base64,math,re,sys
R=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('template');parser.add_argument('out',type=Path);parser.add_argument('--job',type=Path);parser.add_argument('--png',action='store_true');parser.add_argument('--proof',action='store_true')
parser.add_argument('--project', choices=('generic','miku-day','miku'), help="Select a project override; generic preserves the base templates")
parser.add_argument('--template-opt-in', action='store_true', help='Explicitly enable fixed presets for authorized production; --proof emits labeled proofs only')
parser.add_argument('--project-dir', type=Path, help='Explicit, user-authorized directory containing the legacy profile files; not discovered from a job')
parser.add_argument('--design-id', help="MIKU plan row 01..24; required for T11 (two aspect ratios)")
a=parser.parse_args()
j=json.loads(a.job.read_text('utf-8-sig')) if a.job else {}
if not isinstance(j,dict):
 raise SystemExit("job must be a JSON object")
if not a.proof and not a.template_opt_in:
 parser.error("fixed templates are opt-in; pass --template-opt-in only with explicit template authorization")
explicit=j.get('project')
aliases={'generic':'generic','miku':'miku-day','miku-day':'miku-day'}
if explicit is not None and (not isinstance(explicit,str) or explicit not in aliases):
 parser.error("unknown job.project")
project=aliases[a.project] if a.project else 'generic'
if explicit is not None and aliases[explicit]!=project:
 parser.error("job.project conflicts with explicit --project; job data cannot select a historical profile")
miku=project in ('miku','miku-day')
if a.project_dir is not None and not miku:
 parser.error('--project-dir needs an explicit legacy --project; no profile can be selected implicitly')
if not miku and a.design_id is not None: raise SystemExit("--design-id needs --project miku-day")
lines=(R/'references/layouts.txt').read_text('utf-8-sig').splitlines()
base={v[0]:v for v in [line.split('|') for line in lines]}
if a.template not in ('all',*base): raise SystemExit("unknown template: "+a.template)
selections=[(None,t,None,{}) for t in base if a.template in ('all',t)]
P={'晴空':'#CBD6DE','浅蓝':'#DFE6EB','纸':'#F3F0EB','米白':'#FAF9F6','红':'#705984','墨':'#12171B','橙':'#AA835A','白':'#FFFFFF'}
if not miku:
 generic_palette=j.get('palette',{})
 if not isinstance(generic_palette,dict): raise SystemExit('generic job.palette must be an object')
 P.update(generic_palette)
if miku:
 project_ref=(a.project_dir if a.project_dir is not None else R/'references/projects/miku-day').resolve()
 try:
  if 'palette' in j: raise ValueError("MIKU palette is locked to MIKU_COLOR_SYSTEM.json; remove job.palette")
  def profile_file(name):
   path=(project_ref/name).resolve()
   if not path.is_relative_to(project_ref): raise ValueError('profile reference must stay inside --project-dir')
   return path
  profile=json.loads(profile_file('miku-layouts.json').read_text('utf-8-sig'))
  color=json.loads(profile_file(profile['palette']).read_text('utf-8-sig'))
  for group,keys in profile['paletteChecks'].items():
   for k in keys:
    if not re.fullmatch(r'#[0-9A-Fa-f]{6}',color[group][k]): raise ValueError(f'invalid color {group}.{k}')
  if color.get('task')!='TASK_001' or color['layout']['baseWidth']!=1000: raise ValueError('unexpected palette project/baseWidth')
  roles=profile['paletteRoles']
  if set(roles)!={'晴空','浅蓝','纸','米白','红','墨','橙'}: raise ValueError('missing or unexpected project palette role alias')
  P={}
  for alias,role in roles.items():
   group,key=role.split('.')
   if group not in ('retail','character') or key not in color[group] or not re.fullmatch(r'#[0-9A-Fa-f]{6}',color[group][key]):
    raise ValueError(f'invalid project palette mapping {alias}: {role}')
   P[alias]=color[group][key]
  P['白']='#FFFFFF' # T02 requires a true white photographic field
  raw=profile_file(profile['plan']).read_text('utf-8-sig')
  plan=[(n,t,int(w),int(h),scene,check) for n,t,w,h,scene,check in
        re.findall(r'^\|(\d{2})\|(T\d{2})\s+(\d+):(\d+)\|([^|]*)\|([^|]*)\|[ \t]*$',raw,re.M)]
  if sorted(n for n,*_ in plan)!=[f'{n:02}' for n in range(1,25)] or any(t not in profile['templates'] or min(w,h)<1 for n,t,w,h,_,_ in plan):
   raise ValueError('cannot resolve all 24 unique numbered designs/ratios in the project plan')
  if a.template=='all' and not a.proof: raise ValueError('all projects sheets are proof-only; no MIKU batch release')
  if a.design_id and not re.fullmatch(r'0?[1-9]|1[0-9]|2[0-4]',a.design_id): raise ValueError('invalid --design-id; use 01..24')
  wanted=(a.design_id.zfill(2) if a.design_id else None)
  picked=[row for row in plan if a.template in ('all',row[1]) and (wanted is None or wanted==row[0])]
  if not picked: raise ValueError('numbered design does not match selected template')
  if wanted is None and a.template!='all' and len(picked)>1:
   if len({(row[2],row[3]) for row in picked})>1: raise ValueError('T11 has distinct canvases: use --design-id 22 (4:5) or 23 (5:4)')
   print(f'NOTE: using first planned design {picked[0][0]}; specify --design-id for other compositions',file=sys.stderr)
   picked=picked[:1]
  selections=[(n,t,round(1000*h/w),{**profile['templates'][t],**profile['shots'].get(n,{}),'scene':scene,'check':check}) for n,t,w,h,scene,check in picked]
 except (OSError,KeyError,ValueError,TypeError,AttributeError) as e:
  raise SystemExit(f'MIKU project config/palette error (no generic fallback): {e}')
red,ink,blue,warm=[P[k] for k in ('红','墨','浅蓝','米白')]
def rect(x,y,w,h,c,r=0):return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}"/>'
def txt(x,y,s,z,c,anchor='middle',latin=False):
 font='Arial' if latin else escape(j.get('font','Microsoft YaHei'),quote=True)
 return f'<text x="{x}" y="{y}" text-anchor="{anchor}" fill="{c}" font-family="{font}" font-weight="900" font-size="{z}" font-style="{"italic" if latin else "normal"}">{escape(s)}</text>'
def svg(body,w,h):return f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{body}</svg>'
def path(d):return f'<path d="{d}" fill="none" stroke="{red}" stroke-linecap="round" stroke-linejoin="round" stroke-width="5"/>'
deco={'star':f'<path fill="{red}" d="M50 3Q54 46 96 50Q54 54 50 97Q46 54 4 50Q46 46 50 3"/>','clip':path('M76 46L39 83C20 99 0 73 15 58L61 12C80 -4 98 17 83 33L39 77C30 86 18 73 26 65L65 26'),'pin':path('M48 46L19 92')+f'<circle cx="57" cy="37" r="29" fill="{red}"/><circle cx="47" cy="26" r="7" fill="white"/>','stroke':path('M4 60Q52 37 91 40L61 54L96 52'),'frame':rect(3,3,94,94,'white')+rect(8,8,84,69,blue),'stamp':f'<circle cx="50" cy="50" r="43" fill="none" stroke="{red}" stroke-width="4" stroke-dasharray="4 3"/><circle cx="50" cy="50" r="35" fill="none" stroke="{red}" stroke-width="2"/>'+txt(50,58,'01',25,red,'middle',True),'label':rect(3,30,94,40,red,20),'heart':path('M50 84L14 48C-3 20 33 4 50 29C67 4 103 20 86 48Z'),'journal':f'<rect x="6" y="6" width="88" height="88" rx="7" fill="none" stroke="{ink}" stroke-width="2" stroke-dasharray="5 4"/>','paper':rect(0,0,100,100,P['纸'])+''.join(rect(i,0,1,100,warm) for i in range(0,100,20)),'band':''.join(rect(x,38,w,24,c) for x,w,c in [(0,60,red),(60,25,blue),(85,15,ink)]),'motif':path('M10 76Q54 67 73 15Q89 84 10 76M39 69L61 47'),'camera':path('M8 31H28L36 19H64L72 31H92V84H8ZM70 55A20 20 0 1 1 30 55A20 20 0 1 1 70 55'),'clock':path('M90 50A40 40 0 1 1 10 50A40 40 0 1 1 90 50M50 23V51L68 63'),'zoom':path('M72 40A31 31 0 1 1 10 40A31 31 0 1 1 72 40M63 63L91 91M26 40H56M41 25V55')}
staged={}
messages=[]
if a.template=='all' and not miku:
 for n,b in deco.items(): staged[Path('elements')/(n+'.svg')]=svg(b,100,100).encode('utf8')
for number,t,project_h,rules in selections:
 _,name,H,bg,refs,title,sub,mark,slots,prompt=base[t]
 h=project_h or int(H)
 o={**j.get(t,{}), **(j.get("designs",{}).get(number,{}) if number else {})}
 if miku:
  bg=rules['background'];title=rules.get('title','排版校样');sub=rules.get('sub',profile.get('defaultSub','MIKU DAY!'))
  normalized=[s.split() for s in rules['slots'].split(';')]
  slots=';'.join(f'{n} {x} {round(int(y)*h/1000)} {w} {round(int(sh)*h/1000)}' for n,x,y,w,sh in normalized)
 title=o.get('title',title);sub=o.get('sub',sub if a.proof else '');boxes=[s.split() for s in o.get('slots',slots).split(';')]
 if miku:
  expected=[b[0] for b in normalized];actual=[b[0] for b in boxes]
  if sorted(expected)!=sorted(actual) or not set(o.get('images',{}))<=set(expected) or not set(o.get('labels',{}))<=set(expected):
   raise SystemExit(f'{number}-{t}: unknown/missing project slot (expected {expected})')
 if not a.proof and (not j.get('identity') or not j.get('product') or (t!='T02' and 'title' not in o)):raise ValueError('Supply identity, product and approved title or use --proof')
 back=rect(0,0,1000,h,P[bg]);art='';type_='';orn=''
 if bg=='纸':back+='<g opacity=".30">'+''.join(rect(x,0,1.5,h,warm) for x in range(0,1000,42))+'</g>'
 if bg=='晴空':back+=rect(0,int(.68*h),1000,math.ceil(.32*h),warm)
 if t=='T03':back+=rect(0,0,1000,32,red)+rect(0,h-36,1000,36,red)
 if t in ['T04','T07','T08']:back+=rect(43,210,914,h-266,(warm if miku else 'white'),18)
 if t!='T02':
  if len(title)>10:raise ValueError('Shorten title or hand-set SVG')
  z=min(143 if t=='T03' else 88,800//max(1,len(title)))
  type_+=txt(500,79,sub,24,ink if miku else red,'middle',True)+txt(500,94+z,title,z,ink)
  if mark=='stroke':orn+=f'<g transform="translate(570 {z+61}) scale(3.4 .85)">{deco[mark]}</g>'
  else:orn+=f'<g transform="translate(35 120) scale(.75)">{deco[mark]}</g>'
 for n,X,Y,W,L in boxes:
  x,y,w,l=map(int,[X,Y,W,L])
  if not (0<=x<x+w<=1000 and 0<=y<y+l<=h):raise ValueError(f'{t}/{n}: slot outside canvas')
  if n in o.get('images',{}):
   p=a.job.parent/o['images'][n];mime={'.jpg':'jpeg','.jpeg':'jpeg','.png':'png','.svg':'svg+xml','.webp':'webp'}[p.suffix.lower()]
   art+=f'<image id="{n}" x="{x}" y="{y}" width="{w}" height="{l}" preserveAspectRatio="xMidYMid meet" xlink:href="data:image/{mime};base64,{base64.b64encode(p.read_bytes()).decode()}"/>'
  elif a.proof:
   art+=f'<g id="{n}">'+rect(x,y,w,l,([P['纸'],P['米白'],P['晴空']][len(n)%3] if miku else ['#E4EDF0','#F8E5D7','#DBE6DF'][len(n)%3]),14)+txt(x+w/2,y+l/2+6,n.upper(),min(28,w//(len(n)+1)),ink,'middle',True)+'</g>'
  else:raise ValueError('Missing artwork '+t+'/'+n)
  if n in o.get('labels',{}):type_+=txt(x+w/2,y+l+35,o['labels'][n],25,ink)
 if a.proof and t=='T12' and not miku:
  for y,section in [(1180,'功能一览'),(1920,'使用情景'),(2840,'正面与背面'),(3530,'盒内清单'),(4350,'商品信息')]:type_+=txt(500,y,section,50,ink)
 for x,y,z,s in o.get('copy',[]):type_+=txt(x,y,s,z,ink)
 if a.proof:type_+=txt(500,h-14,t+'   /   LAYOUT PROOF',16,ink,'middle',True)
 body=''.join(f'<g id="{k}">{v}</g>' for k,v in [('background',back),('artwork',art),('ornaments',orn),('typography',type_)])
 stem=f'{number}-{t}' if miku else t
 result=svg(body,1000,h);staged[Path(stem+'.svg')]=result.encode('utf8')
 if a.png:
  import resvg_py
  staged[Path(stem+'.png')]=resvg_py.svg_to_bytes(svg_string=result,zoom=2)
 messages.append((stem,rules['scene']+' | '+rules['check'] if miku else refs))
# Do not leave a partially rendered deliverable when validation of a later page fails.
for name,data in staged.items():
 dest=a.out/name
 dest.parent.mkdir(exist_ok=True,parents=True)
 dest.write_bytes(data)
for stem,details in messages:
 print(stem,details)
