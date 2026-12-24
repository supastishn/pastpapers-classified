"""Build Omar's Physics 4PH1 classified-question study page."""
import csv
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TOPICS = {
    1: 'Forces and motion', 2: 'Electricity', 3: 'Waves',
    4: 'Energy resources and energy transfers', 5: 'Solids, liquids and gases',
    6: 'Magnetism and electromagnetism', 7: 'Radioactivity and particles',
    8: 'Astrophysics',
}
REF = re.compile(r'([0-9A-Za-z]{4})/([0-9A-Za-z]+)/(F/M|M/J|O/N)/([0-9]{2})\b')


def paper_reference(question):
    return question.split()[0]


def pdf_for(question, sources):
    source = sources.get(paper_reference(question))
    return source['pdf'] if source else None


def mark_scheme_for(pdf):
    if not pdf:
        return None
    for old, new in (('_qp_', '_ms_'), ('-qp-', '-ms-'), ('-que-', '-ms-')):
        candidate = pdf.replace(old, new)
        if candidate != pdf:
            return candidate
    return None


def build(root=ROOT):
    root = Path(root)
    source_root = root / 'papers_PHYS_text'
    output_root = root / 'omars_studies/physics'
    output_root.mkdir(parents=True, exist_ok=True)
    sources = json.loads((source_root / 'paper_sources.json').read_text(encoding='utf-8'))
    rows = []
    for paper_dir in sorted(source_root.glob('paper[12]')):
        paper = int(paper_dir.name[5:])
        for csv_path in sorted((paper_dir / 'CLASSIFIED').glob('chapter*.csv'), key=lambda p: int(p.stem[7:])):
            chapter = int(csv_path.stem[7:])
            for row in csv.DictReader(csv_path.open(newline='', encoding='utf-8')):
                match = REF.match(row['question'])
                if not match:
                    raise ValueError(f'Unrecognised Physics reference: {row["question"]}')
                row['chapter'] = chapter
                row['paper'] = paper
                row['year'] = 2000 + int(match.group(4))
                row['pdf'] = pdf_for(row['question'], sources)
                row['ms'] = mark_scheme_for(row['pdf'])
                rows.append(row)
            destination = output_root / paper_dir.name / 'CLASSIFIED' / csv_path.name
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(csv_path.read_bytes())
    rows.sort(key=lambda r: (r['chapter'], int(r['paper']), r['question']))
    sections = []
    for chapter in TOPICS:
        chapter_rows = [r for r in rows if r['chapter'] == chapter]
        cards = []
        for row in chapter_rows:
            ref = html.escape(row['question'])
            pdf = row['pdf']
            link = (f'<a class="pdf" target="_blank" rel="noopener" '
                    f'href="../../{html.escape(pdf)}#page={html.escape(row["page"])}">'
                    f'Open question paper · PDF page {html.escape(row["page"])} ↗</a>' if pdf else
                    '<span class="unavailable">Question-paper PDF not bundled for this entry</span>')
            ms_path = row['ms']
            ms_available = bool(ms_path and (root / ms_path).is_file())
            ms_link = (f'<a class="pdf mark-scheme" target="_blank" rel="noopener" '
                       f'href="../../{html.escape(ms_path)}">Open mark scheme PDF ↗</a>' if ms_available else
                       '<span class="unavailable">Mark-scheme PDF unavailable for this entry</span>')
            cards.append(f'<article data-year="{row["year"]}" '
                         f'data-search="{html.escape(row["question"].lower())}">'
                         f'<h3>{ref}</h3><p class="muted">Chapter {chapter} · Paper {row["paper"]}</p>'
                         f'{link} {ms_link}</article>')
        sections.append(f'<section data-chapter="{chapter}"><header><p class="eyebrow">CHAPTER {chapter}</p>'
                        f'<h2>{html.escape(TOPICS[chapter])}</h2><p class="count">{len(chapter_rows)} question entries</p>'
                        f'</header>{"".join(cards)}</section>')
    total = len(rows)
    years = sorted({row['year'] for row in rows}, reverse=True)
    page = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Omar’s studies · Physics</title><link rel="stylesheet" href="ai-answer.css"><style>
*{{box-sizing:border-box}}body{{margin:0;background:#f4f6ee;color:#2c3128;font:16px/1.5 system-ui,sans-serif}}main{{max-width:980px;margin:auto;padding:1rem}}h1,h2,h3{{line-height:1.25}}h1{{margin:.3rem 0}}h2{{margin:.2rem 0}}h3{{font-size:1rem;margin:0;overflow-wrap:anywhere}}a{{color:#12627a;text-underline-offset:3px}}.eyebrow{{font-size:.78rem;letter-spacing:.1em;font-weight:700;color:#5d6b45;margin:0}}.intro{{padding:.5rem 0 1rem}}.muted,.count,.unavailable{{color:#666e60}}.filters{{position:sticky;top:0;z-index:1;background:#f4f6ee;border-bottom:1px solid #d3d9c8;padding:1rem 0;display:flex;gap:.7rem;flex-wrap:wrap}}label{{font-weight:650}}input,select,button{{font:inherit;border:1px solid #aeb69f;border-radius:8px;padding:.55rem;background:#fff;color:inherit}}input{{flex:1;min-width:14rem}}button{{cursor:pointer}}section header{{padding:1.5rem 0 .2rem}}article{{background:#fff;border:1px solid #dde2d3;border-radius:10px;margin:.65rem 0;padding:.85rem}}article p{{margin:.3rem 0}}.pdf{{font-weight:650}}[hidden]{{display:none!important}}#total{{margin:.8rem 0;font-weight:650}}footer{{padding:2rem 0;color:#666e60}}@media(max-width:600px){{.filters{{position:static}}input{{min-width:100%}}}}
</style></head><body><main><header class="intro"><p class="eyebrow">OMAR’S STUDIES · EDEXCEL IGCSE 4PH1</p><h1>Physics classified questions</h1><p>Paper 1 and Paper 2, including regional variants · 2019–2025</p><p class="muted">Search by question reference, filter by chapter or year, open question-paper PDFs where available, mark your progress, and use AI Answer Mode where available.</p><p><a href="../index.html">← ICT studies</a> · <a href="../chemistry/index.html">Chemistry studies</a> · <a href="../../index.html">← Paper opener</a></p></header><form class="filters" onsubmit="return false"><label>Chapter <select id="chapter"><option value="">All chapters</option>{''.join(f'<option value="{n}">{n}. {html.escape(t)}</option>' for n, t in TOPICS.items())}</select></label><label>Year <select id="year"><option value="">All years</option>{''.join(f'<option>{y}</option>' for y in years)}</select></label><input id="search" type="search" placeholder="Search e.g. 4PH1/1P/M/J/25 Q3" autocomplete="off"><button id="reset" type="button">Clear filters</button></form><div class="toolbar"><button id="ai-settings-open" type="button" aria-haspopup="dialog">AI Answer Mode settings</button></div><p id="total">{total} question entries</p>{''.join(sections)}<dialog id="ai-settings" class="ai-dialog" aria-labelledby="ai-settings-title"><form id="ai-settings-form"><h2 id="ai-settings-title">AI Answer Mode settings</h2><label>LiteLLM API base URL<input id="ai-api-base" type="url" placeholder="http://localhost:4000/v1"></label><label>LiteLLM model name<input id="ai-model" type="text" placeholder="Enter a model name"></label><label>System prompt<textarea id="ai-system-prompt" rows="8"></textarea></label><p class="ai-help">Set the LiteLLM URL and model used by AI Answer Mode. Settings are saved in this browser.</p><button type="button" id="ai-test-connection">Test connection</button><p id="ai-connection-status" class="ai-status" role="status" aria-live="polite"></p><div class="ai-actions"><button type="button" id="ai-settings-cancel">Close</button><button type="submit">Save settings</button></div></form></dialog><footer>Entries are generated from the reviewed Physics CSV classifications (Edexcel International GCSE 4PH1, Papers 1P/1PR and 2P/2PR).</footer></main><script src="ai-answer.js" defer></script><script>
const chapter=document.getElementById('chapter'),year=document.getElementById('year'),search=document.getElementById('search'),sections=[...document.querySelectorAll('section[data-chapter]')],total={total};
function filter(){{let shown=0;for(const s of sections){{let n=0;for(const a of s.querySelectorAll('article')){{const ok=(!chapter.value||s.dataset.chapter===chapter.value)&&(!year.value||a.dataset.year===year.value)&&(!search.value||a.dataset.search.includes(search.value.trim().toLowerCase()));a.hidden=!ok;if(ok)n++}}s.hidden=!n;shown+=n}}document.getElementById('total').textContent=`${{shown}} of ${{total}} question entries`}}
[chapter,year].forEach(x=>x.addEventListener('change',filter));search.addEventListener('input',filter);document.getElementById('reset').addEventListener('click',()=>{{chapter.value='';year.value='';search.value='';filter()}});
</script></body></html>'''
    output_root.joinpath('index.html').write_text(page, encoding='utf-8')
    output_root.joinpath('manifest.json').write_text(json.dumps(
        {'questions': total,
         'chapters': {str(n): sum(r['chapter'] == n for r in rows) for n in TOPICS}},
        indent=2) + '\n', encoding='utf-8')
    for asset in ('ai-answer.css', 'ai-answer.js'):
        source = root / 'omars_studies/chemistry' / asset
        if source.is_file():
            output_root.joinpath(asset).write_bytes(source.read_bytes())
    return total


if __name__ == '__main__':
    print(json.dumps({'questions': build()}))
