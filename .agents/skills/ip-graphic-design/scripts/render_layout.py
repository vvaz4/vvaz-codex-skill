"""Render a hand-authored layout to portable, editable SVG; no layout inference."""
import argparse
import base64
import io
import json
import math
import re
from pathlib import Path
import xml.etree.ElementTree as ET
from PIL import Image

SVG='http://www.w3.org/2000/svg'
XLI='http://www.w3.org/1999/xlink'
ET.register_namespace('',SVG)
ET.register_namespace('xlink',XLI)
TYPES={'PNG':'image/png','JPEG':'image/jpeg','WEBP':'image/webp'}
def n(v, key, lower=0, upper=32000):
    if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not lower<=v<=upper:
        raise ValueError(f'{key}: out of range')
    return str(v)
def simple(v,key):
    if not isinstance(v,str) or not v.strip(): raise ValueError(f'{key}: text required')
    return v
def color(v):
    if not isinstance(v,str) or not re.fullmatch(r'#[0-9a-fA-F]{6}',v):
        raise ValueError('choose explicit hex colors')
    return v
def render(plan,folder):
    if not isinstance(plan,dict) or set(plan)-{'width','height','layers'}:
        raise ValueError('layout must contain only width, height, layers')
    w,h=plan['width'],plan['height']
    root=ET.Element(f'{{{SVG}}}svg', width=n(w,'width',1),height=n(h,'height',1),viewBox=f'0 0 {w} {h}')
    seen=set()
    layers=plan['layers']
    if not isinstance(layers,list) or not layers: raise ValueError('supply authored layers')
    folder=folder.resolve()
    for layer in layers:
        key=simple(layer['id'],'layer id')
        if key in seen or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_-]*',key): raise ValueError('invalid or duplicate layer id')
        seen.add(key)
        g=ET.SubElement(root,f'{{{SVG}}}g',id=key)
        for node in layer['items']:
            kind=node['type']
            shift = kind in ('rect','image') and node.get('bleed') is True
            attrs={'x':n(node['x'],'x',-w if shift else 0, w),'y':n(node['y'],'y',-h if shift else 0,h)}
            if kind in ('rect','image'):
                attrs.update(width=n(node['width'],'width',.1,2*w if shift else w),height=n(node['height'],'height',.1,2*h if shift else h))
                if not shift and (node['x']+node['width']>w or node['y']+node['height']>h):
                    raise ValueError('box extends past the canvas without explicit bleed')
            if kind=='rect':
                attrs['fill']=color(node['fill'])
            elif kind=='image':
                path=(folder/simple(node['src'],'src')).resolve()
                if Path(node['src']).is_absolute() or not path.is_relative_to(folder):
                    raise ValueError('only relative raster files within the layout folder are allowed')
                raw=path.read_bytes()
                with Image.open(io.BytesIO(raw)) as im:
                    mime=TYPES.get(im.format)
                    if not mime: raise ValueError('only genuine PNG, JPEG and WebP accepted')
                    im.load()
                attrs[f'{{{XLI}}}href']=f'data:{mime};base64,'+base64.b64encode(raw).decode('ascii')
                attrs['preserveAspectRatio']=node.get('fit','xMidYMid meet')
                if not re.fullmatch(r'x(Min|Mid|Max)Y(Min|Mid|Max) (meet|slice)',attrs['preserveAspectRatio']):
                    raise ValueError('proportional SVG fit required')
                if attrs['preserveAspectRatio'].endswith('slice'):
                    clip=f'clip-{key}-{len(g)}'
                    defs=ET.SubElement(g,f'{{{SVG}}}defs')
                    cp=ET.SubElement(defs,f'{{{SVG}}}clipPath',id=clip)
                    ET.SubElement(cp,f'{{{SVG}}}rect', {k:attrs[k] for k in ('x','y','width','height')})
                    attrs['clip-path']=f'url(#{clip})'
            elif kind=='text':
                attrs.update(fill=color(node['fill']), **{'font-size':n(node['size'],'size',1),
                    'font-family':simple(node['font'],'font'), 'text-anchor':node.get('anchor','start')})
                if attrs['text-anchor'] not in ('start','middle','end'): raise ValueError('invalid text anchor')
            else:
                raise ValueError(f'unknown element type {kind}')
            el=ET.SubElement(g,f'{{{SVG}}}{kind}',attrs)
            if kind=='text': el.text=simple(node['text'],'text')
    return ET.tostring(root,encoding='unicode')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('layout',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    if a.output.suffix.lower()!='.svg' or a.layout.resolve()==a.output.resolve():
        p.error('a separate .svg output is required')
    try:
        result=render(json.loads(a.layout.read_text('utf-8-sig')),a.layout.parent)
        a.output.write_text(result,encoding='utf-8')
    except (ValueError, TypeError, KeyError, AttributeError, OSError) as e:
        p.error(str(e))
if __name__=='__main__': main()
