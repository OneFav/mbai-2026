"""Refresh the two generated blocks of the portable, offline letter template."""
import base64
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def replace_block(source, key, content):
    marker = f'<!-- BEGIN {key} -->'
    end = f'<!-- END {key} -->'
    if source.count(marker) != 1 or source.count(end) != 1:
        raise ValueError(f'Missing or duplicate {key} block')
    before, rest = source.split(marker)
    _, after = rest.split(end)
    return before + marker + '\n' + content + '\n' + end + after


def sync():
    catalog = ROOT / 'data/species.json'
    data = json.loads(catalog.read_text(encoding='utf-8'))
    # Embed the native-size mark for both offline paths, including standalone Python.
    logo = (ROOT / 'assets/zbar-white.png').read_bytes()
    data['layout']['zbar'] = {
        'x': 740, 'y': 1115, 'png': base64.b64encode(logo).decode('ascii')
    }
    pretty = json.dumps(data, ensure_ascii=False, indent=2)
    catalog.write_text(pretty + '\n', encoding='utf-8')
    js = 'window.MBAI_DATA = ' + pretty + ';\n'
    (ROOT / 'data/species.js').write_text(js, encoding='utf-8')
    compact = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')
    path = ROOT / 'letter.html'
    source = path.read_text(encoding='utf-8')
    source = replace_block(source, 'CATALOG',
                           '<script type="application/json" id="mbai-species">' + compact + '</script>')
    renderer = (ROOT / 'card-renderer.js').read_text(encoding='utf-8').rstrip()
    source = replace_block(source, 'CANVAS', '<script>\n' + renderer + '\n</script>')
    path.write_text(source, encoding='utf-8')


if __name__ == '__main__':
    sync()
