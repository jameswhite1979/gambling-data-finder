"""Bake HTML for the two-profile search pilot on static GitHub Pages."""
import argparse
from html import escape
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def pilot_entries(template):
    return json.loads(template.split('const STUDY_PILOT = ', 1)[1].split(';\n', 1)[0])


def replace_once(text, pattern, value):
    result, count = re.subn(pattern, lambda _: value, text)
    if count != 1:
        raise ValueError(f'Expected one template match for {pattern!r}, got {count}')
    return result


def build_page(template, study_id, spec, name):
    escaped_id = escape(study_id, quote=True)
    title, desc = escape(spec['title'], quote=True), escape(spec['description'], quote=True)
    url = 'https://www.gamblingdatafinder.com/' + spec['path']
    page = replace_once(template, r'<html lang="en">', f'<html lang="en" data-study-id="{escaped_id}">')
    page = replace_once(page, r'<title>[^<]+</title>', f'<title>{title}</title>\n<link rel="canonical" href="{url}">')
    for key, value in (('og:title', title), ('og:description', desc), ('og:url', url)):
        page = replace_once(page, rf'<meta property="{key}" content="[^"]*">', f'<meta property="{key}" content="{value}">')
    page = replace_once(page, r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{desc}">')
    page = replace_once(page, r'<h1 id="study-name">[^<]+</h1>', f'<h1 id="study-name">{escape(name)}</h1>')
    page = replace_once(page, r'<div class="study-hero-id" id="study-hero-id"></div>',
                        f'<div class="study-hero-id" id="study-hero-id">{escaped_id}</div>')
    page = replace_once(page, r'(<div class="detail-section" id="study-intro">)[\s\S]*?(?=\n    </div>)',
                        '<div class="detail-section" id="study-intro">\n      <p>' + desc + '</p>')
    return page


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    template = (ROOT / 'study.html').read_text(encoding='utf-8')
    entries = pilot_entries(template)
    names = {ds['Dataset_ID']: ds['Dataset name']
             for ds in json.loads((ROOT / 'data/datasets.json').read_text(encoding='utf-8'))}
    stale = False
    for study_id, spec in entries.items():
        path = ROOT / spec['path']
        content = build_page(template, study_id, spec, names[study_id])
        if path.exists() and path.read_text(encoding='utf-8') == content:
            print('current', path.name)
        elif args.check:
            print('stale', path.name)
            stale = True
        else:
            path.write_text(content, encoding='utf-8')
            print('written', path.name)
    return int(stale)


if __name__ == '__main__':
    raise SystemExit(main())
