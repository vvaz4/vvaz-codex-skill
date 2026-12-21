"""Check editable lettering and scope of a copy-only change in compose.py SVGs. Stdlib only."""
import argparse
import json
import sys
import xml.etree.ElementTree as E
from pathlib import Path

SVG = '{http://www.w3.org/2000/svg}'
GROUPS = ('background', 'artwork', 'ornaments', 'typography')
CLOSE = '，。？！：；、）》】〕〉」』〗〙’”％'
OPEN = '（《【〔〈「『〖〘‘“'
# These are comparisons of explicit layout lines. This is not a glyph or OCR validator.


def snap(node):
    """XML structural fingerprint, preserving meaningful text; ignore indentation and attr order."""
    return (node.tag, tuple(sorted(node.attrib.items())), node.text if node.tag == SVG+'text'
            else (node.text or '').strip(), tuple((snap(child), (child.tail or '').strip()) for child in node))


def load_svg(path):
    root = E.parse(path).getroot()
    if root.tag != SVG+'svg':
        raise ValueError('expected SVG root')
    if [node.tag for node in root] != [SVG+'g']*4 or [node.get('id') for node in root] != list(GROUPS):
        raise ValueError('expected compose.py top-level groups in background, artwork, ornaments, typography order')
    layers = dict(zip(GROUPS, root))
    nodes = list(layers['typography'])
    if not nodes or any(node.tag != SVG+'text' or len(node) or '\n' in (node.text or '') for node in nodes):
        raise ValueError('expected flat, one-line editable <text> nodes inside typography (one per displayed line)')
    return root, layers, nodes


def parse_contract(path):
    obj = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    if not isinstance(obj, dict) or not set(obj) <= {'lines','edit_lines','reflow_lines','wrap_after'}:
        raise ValueError('unknown or malformed copy contract')
    lines = obj.get('lines')
    if not isinstance(lines, list) or not lines or not all(type(s) is str and s.strip() and '\n' not in s for s in lines):
        raise ValueError('lines must be a non-empty array of nonempty strings, one per visible line')
    def ids(field, low, high):
        arr=obj.get(field, [])
        if not isinstance(arr,list) or any(type(i) is not int or not low<=i<=high for i in arr) or len(arr)!=len(set(arr)):
            raise ValueError('invalid or duplicate one-based index in '+field)
        return set(arr)
    edit=ids('edit_lines',1,len(lines)); reflow=ids('reflow_lines',1,len(lines))
    if reflow-edit:
        raise ValueError('reflow_lines must be a subset of edit_lines')
    return lines,edit,reflow,ids('wrap_after',1,len(lines)-1)


def check(svg, contract, baseline=None):
    want,edit,reflow,wrap=parse_contract(contract)
    root,layers,nodes=load_svg(svg); actual=[n.text or '' for n in nodes]; errors=[]
    if len(want)!=len(nodes):
        errors.append(f'line count: expected {len(want)}, found {len(nodes)}')
    for i,(a,b) in enumerate(zip(actual,want),1):
        if a!=b: errors.append(f'line {i}: copy differs from approved literal')
    for i in sorted(wrap):
        if i<len(actual) and (actual[i-1].rstrip().endswith(tuple(OPEN)) or actual[i].lstrip().startswith(tuple(CLOSE))):
            errors.append(f'lines {i}/{i+1}: prohibited Chinese punctuation at wrap')
    if baseline:
        old,oldlayers,oldnodes=load_svg(baseline)
        if root.attrib!=old.attrib: errors.append('canvas attributes changed')
        for key in GROUPS[:-1]:
            if snap(layers[key])!=snap(oldlayers[key]):
                errors.append('frozen layer changed: '+key)
        if layers['typography'].attrib!=oldlayers['typography'].attrib:
            errors.append('typography container attributes changed')
        if len(nodes)!=len(oldnodes):
            errors.append('structural revision: copy-only change may not add/remove rows')
        for i,(cur,prev) in enumerate(zip(nodes,oldnodes),1):
            if i not in edit and cur.text!=prev.text: errors.append(f'line {i}: text edited outside revision scope')
            if i not in reflow and cur.attrib!=prev.attrib: errors.append(f'line {i}: positioning/style attributes changed')
            elif i in reflow:
                mutable={'x','y','dx','dy','font-size','text-anchor','letter-spacing'}
                if {k:v for k,v in cur.attrib.items() if k not in mutable}!={k:v for k,v in prev.attrib.items() if k not in mutable}:
                    errors.append(f'line {i}: attributes outside approved reflow changed')
    return errors


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('svg', type=Path); ap.add_argument('contract',type=Path); ap.add_argument('--baseline',type=Path)
    args=ap.parse_args()
    try: errors=check(args.svg,args.contract,args.baseline)
    except (ValueError,OSError,E.ParseError) as e:
        print(json.dumps({'status':'unsupported_or_invalid','reason':str(e)},ensure_ascii=False)); return 1
    print(json.dumps({'status':'revision_required' if errors else 'copy_checks_passed','issues':errors},ensure_ascii=False))
    return 2 if errors else 0

if __name__=='__main__':
    sys.exit(main())
