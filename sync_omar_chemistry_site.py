"""Build Omar's Chemistry 0620 classified-question study page."""
import csv
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TOPICS = {
    1: 'States of matter', 2: 'Atoms, elements and compounds', 3: 'Stoichiometry',
    4: 'Electrochemistry', 5: 'Chemical energetics', 6: 'Chemical reactions',
    7: 'Acids, bases and salts', 8: 'The Periodic Table', 9: 'Metals',
    10: 'Chemistry of the environment', 11: 'Organic chemistry',
    12: 'Experimental techniques and chemical analysis',
}
SESSION = {'F/M': 'm', 'M/J': 's', 'O/N': 'w'}
REF = re.compile(r'0620/(\d+)/(F/M|M/J|O/N)/(\d{2}) Q(.+)')


def pdf_for(reference):
    match = REF.fullmatch(reference)
    if not match:
        return None
    component, session, year, _ = match.groups()
    path = ROOT / f'papers_CHEM/0620_{SESSION[session]}{year}_qp_{int(component)}.pdf'
    return path.relative_to(ROOT).as_posix() if path.is_file() else None


def build(root=ROOT):
    root = Path(root)
    source_root = root / 'papers_CHEM_text'
    output_root = root / 'omars_studies/chemistry'
    output_root.mkdir(parents=True, exist_ok=True)
    rows = []
    for paper_dir in sorted(source_root.glob('paper[2456]')):
        for csv_path in sorted((paper_dir / 'CLASSIFIED').glob('chapter*.csv'), key=lambda p: int(p.stem[7:])):
            chapter = int(csv_path.stem[7:])
            for row in csv.DictReader(csv_path.open(newline='')):
                row['chapter'] = chapter
                row['paper'] = int(paper_dir.name[5:])
                row['pdf'] = pdf_for(row['question'])
                rows.append(row)
            destination = output_root / paper_dir.name / 'CLASSIFIED' / csv_path.name
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(csv_path.read_bytes())
    rows.sort(key=lambda r: (r['chapter'], r['question']))
    sections = []
    for chapter in TOPICS:
        chapter_rows = [r for r in rows if r['chapter'] == chapter]
        cards = []
        for row in chapter_rows:
            ref = html.escape(row['question'])
            link = (f'<a class="pdf" target="_blank" rel="noopener" '
                    f'href="../../{html.escape(row["pdf"])}#page={row["page"]}">'
                    f'Open question paper · PDF page {row["page"]} ↗</a>' if row['pdf'] else
                    '<span class="unavailable">Question-paper PDF not bundled for this entry</span>')
            ms_path = row['pdf'].replace('_qp_', '_ms_') if row['pdf'] else None
            ms_available = bool(ms_path and (root / ms_path).is_file())
            ms_link = (f'<a class="pdf mark-scheme" target="_blank" rel="noopener" '
                       f'href="../../{html.escape(ms_path)}">Open mark scheme PDF ↗</a>' if ms_available else
                       '<span class="unavailable">Mark-scheme PDF unavailable for this entry</span>')
            cards.append(f'<article data-year="20{row["question"].split("/")[3]}" '
                         f'data-search="{html.escape(row["question"].lower())}">'
                         f'<h3>{ref}</h3><p class="muted">Chapter {chapter} · Paper {row["paper"]}</p>{link} {ms_link}</article>')
        sections.append(f'<section data-chapter="{chapter}"><header><p class="eyebrow">CHAPTER {chapter}</p>'
                        f'<h2>{html.escape(TOPICS[chapter])}</h2><p class="count">{len(chapter_rows)} question entries</p>'
                        f'</header>{"".join(cards)}</section>')
    total = len(rows)
    page = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Omar’s studies · Chemistry</title><link rel="stylesheet" href="ai-answer.css"><style>
*{{box-sizing:border-box}}body{{margin:0;background:#f7f4ee;color:#302d28;font:16px/1.5 system-ui,sans-serif}}main{{max-width:980px;margin:auto;padding:1rem}}h1,h2,h3{{line-height:1.25}}h1{{margin:.3rem 0}}h2{{margin:.2rem 0}}h3{{font-size:1rem;margin:0;overflow-wrap:anywhere}}a{{color:#1268a8;text-underline-offset:3px}}.eyebrow{{font-size:.78rem;letter-spacing:.1em;font-weight:700;color:#81653d;margin:0}}.intro{{padding:.5rem 0 1rem}}.muted,.count,.unavailable{{color:#6e665d}}.filters{{position:sticky;top:0;z-index:1;background:#f7f4ee;border-bottom:1px solid #d8cfc2;padding:1rem 0;display:flex;gap:.7rem;flex-wrap:wrap}}label{{font-weight:650}}input,select,button{{font:inherit;border:1px solid #b9aa98;border-radius:8px;padding:.55rem;background:#fff;color:inherit}}input{{flex:1;min-width:14rem}}button{{cursor:pointer}}section header{{padding:1.5rem 0 .2rem}}article{{background:#fff;border:1px solid #e0d8ce;border-radius:10px;margin:.65rem 0;padding:.85rem}}article p{{margin:.3rem 0}}.pdf{{font-weight:650}}[hidden]{{display:none!important}}#total{{margin:.8rem 0;font-weight:650}}footer{{padding:2rem 0;color:#6e665d}}@media(max-width:600px){{.filters{{position:static}}input{{min-width:100%}}}}
</style></head><body><main><header class="intro"><p class="eyebrow">OMAR’S STUDIES · CAMBRIDGE IGCSE 0620</p><h1>Chemistry classified questions</h1><p>Paper 2, Paper 4, Paper 5 and Paper 6 · 2002–2026</p><p class="muted">Search by question reference, filter by chapter or year, open question-paper and mark-scheme PDFs where available, mark your progress, and use AI Answer Mode with both documents where available.</p><p><a href="../index.html">← ICT studies</a> · <a href="../physics/index.html">Physics studies</a> · <a href="../../index.html">← Paper opener</a></p></header><form class="filters" onsubmit="return false"><label>Chapter <select id="chapter"><option value="">All chapters</option>{''.join(f'<option value="{n}">{n}. {html.escape(t)}</option>' for n,t in TOPICS.items())}</select></label><label>Year <select id="year"><option value="">All years</option>{''.join(f'<option>{y}</option>' for y in range(2026,2001,-1))}</select></label><input id="search" type="search" placeholder="Search e.g. 0620/42/M/J/24 Q3" autocomplete="off"><button id="reset" type="button">Clear filters</button></form><div class="toolbar"><button id="ai-settings-open" type="button" aria-haspopup="dialog">AI Answer Mode settings</button></div><p id="total">{total} question entries</p>{''.join(sections)}<dialog id="ai-settings" class="ai-dialog" aria-labelledby="ai-settings-title"><form id="ai-settings-form"><h2 id="ai-settings-title">AI Answer Mode settings</h2><label>LiteLLM API base URL<input id="ai-api-base" type="url" placeholder="http://localhost:4000/v1"></label><label>LiteLLM model name<input id="ai-model" type="text" placeholder="Enter a model name"></label><label>System prompt<textarea id="ai-system-prompt" rows="8"></textarea></label><p class="ai-help">Set the LiteLLM URL and model used by AI Answer Mode. Settings are saved in this browser.</p><button type="button" id="ai-test-connection">Test connection</button><p id="ai-connection-status" class="ai-status" role="status" aria-live="polite"></p><div class="ai-actions"><button type="button" id="ai-settings-cancel">Close</button><button type="submit">Save settings</button></div></form></dialog><footer>Entries are generated from the reviewed Chemistry CSV classifications. Historical papers may retain their original component numbers.</footer></main><script src="ai-answer.js" defer></script><script>
const chapter=document.getElementById('chapter'),year=document.getElementById('year'),search=document.getElementById('search'),sections=[...document.querySelectorAll('section[data-chapter]')],total={total};
function filter(){{let shown=0;for(const s of sections){{let n=0;for(const a of s.querySelectorAll('article')){{const ok=(!chapter.value||s.dataset.chapter===chapter.value)&&(!year.value||a.dataset.year===year.value)&&(!search.value||a.dataset.search.includes(search.value.trim().toLowerCase()));a.hidden=!ok;if(ok)n++}}s.hidden=!n;shown+=n}}document.getElementById('total').textContent=`${{shown}} of ${{total}} question entries`}}
[chapter,year].forEach(x=>x.addEventListener('change',filter));search.addEventListener('input',filter);document.getElementById('reset').addEventListener('click',()=>{{chapter.value='';year.value='';search.value='';filter()}});
</script></body></html>'''
    output_root.joinpath('index.html').write_text(page)
    output_root.joinpath('manifest.json').write_text(json.dumps({'questions': total, 'chapters': {str(n): sum(r['chapter'] == n for r in rows) for n in TOPICS}}, indent=2) + '\n')
    return total


if __name__ == '__main__':
    print(json.dumps({'questions': build()}))