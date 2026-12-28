"""Build Omar's Physics classified-question study page."""
import csv
import html
import json
import re
from collections import Counter
from pathlib import Path
from omar_site_tags import question_starts, question_key, publish_tags, chapter_picker, FILTER_STYLE

from physics_tags import TAGS, TAG_HELP, load_study_tags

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
    mark_schemes = json.loads((source_root / 'mark_scheme_sources.json').read_text(encoding='utf-8'))
    rows = []
    for paper_dir in sorted(source_root.glob('paper[12]')):
        paper = int(paper_dir.name[5:])
        for csv_path in sorted((paper_dir / 'CLASSIFIED').glob('chapter*.csv'), key=lambda p: int(p.stem[7:])):
            chapter = int(csv_path.stem[7:])
            with csv_path.open(newline='', encoding='utf-8') as handle:
                csv_rows = list(csv.DictReader(handle))
            for row in csv_rows:
                match = REF.match(row['question'])
                if not match:
                    raise ValueError(f'Unrecognised Physics reference: {row["question"]}')
                row['chapter'] = chapter
                row['paper'] = paper
                row['year'] = 2000 + int(match.group(4))
                row['pdf'] = pdf_for(row['question'], sources)
                mapped = mark_schemes.get('papers', {}).get(paper_reference(row['question']))
                row['ms'] = mapped['mark_scheme_pdf'] if mapped else mark_scheme_for(row['pdf'])
                rows.append(row)
    with (root / 'papers_PHYS_research/legacy_questions.csv').open(newline='', encoding='utf-8') as handle:
        for row in csv.DictReader(handle):
            match = REF.fullmatch(paper_reference(row['question']))
            component = match.group(2)
            row.update(chapter=int(row['chapter']), paper=int(re.match(r'\d+', component)[0]),
                       year=2000 + int(match.group(4)), pdf=sources[match[0]]['pdf'], ms=mark_schemes['papers'].get(match[0], {}).get('mark_scheme_pdf'))
            rows.append(row)
    for paper in sorted({r['paper'] for r in rows}):
        for chapter in TOPICS:
            destination = output_root / f'paper{paper}/CLASSIFIED/chapter{chapter}.csv'
            destination.parent.mkdir(parents=True, exist_ok=True)
            with destination.open('w', newline='', encoding='utf-8') as handle:
                writer = csv.writer(handle, lineterminator='\n')
                writer.writerow(['question', 'page'])
                writer.writerows((r['question'], r['page']) for r in rows
                                 if r['paper'] == paper and r['chapter'] == chapter)
    rows.sort(key=lambda r: (r['chapter'], int(r['paper']), r['question']))
    starts = question_starts(rows)
    # A diagram or introductory text may precede the first classified part.
    for paper, source in sources.items():
        pages = (root / source['text']).read_text().split('\f')
        for number in range(1, 31):
            key = f'{paper} Q{number}'
            page = starts.get(key)
            if not page or page <= 2:
                continue
            heading = rf'(?m)^ *{number}\.?[ \t]+(?:[A-Z][a-z]+ |\(a\))'
            if not re.search(heading, pages[page-1]) and re.search(heading, pages[page-2]):
                starts[key] = page - 1
    references = sorted({row['question'] for row in rows})
    tags = load_study_tags(root / 'papers_PHYS_research/study_tags.json', references)
    publish_tags(output_root, TAGS, TAG_HELP, {ref: [tag] for ref, tag in tags.items()})
    ms_pages = json.loads((source_root / 'mark_scheme_pages.json').read_text())
    sections = []
    paper_counts = Counter(ref.split('/')[0] for ref in sorted({paper_reference(q) for q in references}))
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
            ms_page = ms_pages.get(ms_path, {}).get(row['question'].split(' Q')[1])
            fragment = f'#page={ms_page}' if ms_page else ''
            page_label = f' · PDF page {ms_page}' if ms_page else ' PDF'
            ms_link = (f'<a class="pdf mark-scheme" target="_blank" rel="noopener" '
                       f'href="../../{html.escape(ms_path)}{fragment}">Open mark scheme{page_label} ↗</a>' if ms_available else
                       '<span class="unavailable">Mark-scheme PDF unavailable for this entry</span>')
            code, component = row['question'].split('/')[:2]
            cards.append(f'<article data-paper-code="{code}" data-year="{row["year"]}" '
                         f'data-question-page="{starts[question_key(row["question"])]}" '
                         f'data-search="{html.escape(row["question"].lower())}">'
                         f'<h3>{ref}</h3><p class="muted">Chapter {chapter} · Paper {component}</p>'
                         f'{link} {ms_link}</article>')
        sections.append(f'<section data-chapter="{chapter}"><header><p class="eyebrow">CHAPTER {chapter}</p>'
                        f'<h2>{html.escape(TOPICS[chapter])}</h2><p class="count">{len(chapter_rows)} question entries</p>'
                        f'</header>{"".join(cards)}</section>')
    total = len(rows)
    years = sorted({row['year'] for row in rows}, reverse=True)
    page = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Omar’s studies · Physics</title><link rel="stylesheet" href="ai-answer.css"><link rel="stylesheet" href="../shorts.css?v=14"><style>
*{{box-sizing:border-box}}body{{margin:0;background:#f4f6ee;color:#2c3128;font:16px/1.5 system-ui,sans-serif}}main{{max-width:980px;margin:auto;padding:1rem}}h1,h2,h3{{line-height:1.25}}h1{{margin:.3rem 0}}h2{{margin:.2rem 0}}h3{{font-size:1rem;margin:0;overflow-wrap:anywhere}}a{{color:#12627a;text-underline-offset:3px}}.eyebrow{{font-size:.78rem;letter-spacing:.1em;font-weight:700;color:#5d6b45;margin:0}}.intro{{padding:.5rem 0 1rem}}.muted,.count,.unavailable{{color:#666e60}}.filters{{position:sticky;top:0;z-index:1;background:#f4f6ee;border-bottom:1px solid #d3d9c8;padding:1rem 0;display:flex;gap:.7rem;flex-wrap:wrap}}label{{font-weight:650}}input,select,button{{font:inherit;border:1px solid #aeb69f;border-radius:8px;padding:.55rem;background:#fff;color:inherit}}input{{flex:1;min-width:14rem}}button{{cursor:pointer}}section header{{padding:1.5rem 0 .2rem}}article{{background:#fff;border:1px solid #dde2d3;border-radius:10px;margin:.65rem 0;padding:.85rem}}article p{{margin:.3rem 0}}.question-tags{{display:flex;flex-wrap:wrap;align-items:center;gap:.4rem}}.question-tag{{display:inline-block;width:auto;padding:.18rem .6rem;border:1px solid #b7d0eb;border-radius:999px;background:#edf5ff;color:#164e87;font-size:.78rem;font-weight:650;line-height:1.5;text-align:left}}.question-tag:hover{{background:#dcecff;border-color:#6d9dce}}.pdf{{font-weight:650}}.inline-pdf-toggle{{margin-top:.55rem}}.inline-pdf-toggle summary{{cursor:pointer;color:#145cb3;font-weight:700;padding:.35rem 0}}.pdf-viewer{{margin-top:.45rem;min-width:0;background:#f4f7fb;border:1px solid #d5e0ec;border-radius:9px;padding:.6rem}}.pdf-viewer iframe{{display:block;width:100%;height:min(68vh,620px);min-height:400px;border:1px solid #a5b8ce;border-radius:5px;background:#fff}}.pdf-viewer>a{{display:inline-block;padding:.45rem 0;font-size:.9rem;font-weight:600}}[hidden]{{display:none!important}}#total{{margin:.8rem 0;font-weight:650}}footer{{padding:2rem 0;color:#666e60}}@media(max-width:600px){{.filters{{position:static}}input{{min-width:100%}}}}@media(max-width:700px){{.pdf-viewer iframe{{height:65vh;min-height:350px}}}}
{FILTER_STYLE}</style></head><body><main><header class="intro"><p class="eyebrow">OMAR’S STUDIES · EDEXCEL IGCSE</p><h1>Physics classified questions</h1><p>4PH1 · 4PH0 · 4420 · {min(years)}–{max(years)}</p><p class="muted">Open question papers and mark schemes where available.</p><p><a href="../index.html">← ICT studies</a> · <a href="../chemistry/index.html">Chemistry studies</a> · <a href="../../index.html">← Paper opener</a></p></header><form class="filters" onsubmit="return false"><div class="codes" role="radiogroup" aria-label="Paper code"><label><input type="radio" name="paper-code" value="" checked>All papers</label><label><input type="radio" name="paper-code" value="4PH1">4PH1</label><label><input type="radio" name="paper-code" value="4PH0">4PH0</label><label><input type="radio" name="paper-code" value="4420">4420</label></div>{chapter_picker(TOPICS)}<label>Year <select id="year"><option value="">All years</option>{''.join(f'<option>{y}</option>' for y in years)}</select></label><label>Tag <select id="tag"><option value="">All tags</option></select></label><label>Progress <select id="progress"><option value="">All</option><option value="solved">Solved</option><option value="unsolved">Unsolved</option></select></label><input id="search" type="search" placeholder="Search e.g. 4PH1/1P/M/J/25 Q3" autocomplete="off"><button id="reset" type="button">Clear filters</button></form><div class="toolbar"><button id="shorts-open" type="button" aria-haspopup="dialog">▶ Shorts mode</button> <button id="ai-settings-open" type="button" aria-haspopup="dialog">AI Answer Mode settings</button></div><p id="total" aria-live="polite">{total} question entries</p><p id="empty" hidden>No matching questions. Try clearing a filter.</p>{''.join(sections)}<dialog id="pdf-viewer-dialog" class="pdf-dialog" aria-label="PDF viewer"><div class="pdf-dialog-bar"><strong id="pdf-viewer-heading">PDF viewer</strong><button type="button" id="pdf-viewer-close">Close PDF</button></div><template id="pdf-viewer-template"><iframe id="pdf-viewer-frame" title="PDF viewer" loading="lazy"></iframe></template><a id="pdf-viewer-direct" href="#">Open PDF directly</a></dialog><dialog id="ai-settings" class="ai-dialog" aria-labelledby="ai-settings-title"><form id="ai-settings-form"><h2 id="ai-settings-title">AI Answer Mode settings</h2><label>LiteLLM API base URL<input id="ai-api-base" type="url" placeholder="http://localhost:4000/v1"></label><label>LiteLLM model name<input id="ai-model" type="text" placeholder="Enter a model name"></label><label>System prompt<textarea id="ai-system-prompt" rows="8"></textarea></label><p class="ai-help">Set the LiteLLM URL and model used by AI Answer Mode. Settings are saved in this browser.</p><button type="button" id="ai-test-connection">Test connection</button><p id="ai-connection-status" class="ai-status" role="status" aria-live="polite"></p><div class="ai-actions"><button type="button" id="ai-settings-cancel">Close</button><button type="submit">Save settings</button></div></form></dialog><footer>Questions are grouped by chapter across all three specifications.</footer></main><script src="study-tags.js?v=3" defer></script><script src="../question-filters.js?v=7" defer></script><script src="ai-answer.js?v=7" defer></script><script src="../question-highlight.js" defer></script><script src="../pdf-viewer.js" defer></script><script src="../shorts.js?v=16" defer></script></body></html>'''
    output_root.joinpath('index.html').write_text(page, encoding='utf-8')
    output_root.joinpath('manifest.json').write_text(json.dumps(
        {'questions': total,
         'unique_questions': len(references),
         'chapters': {str(n): sum(r['chapter'] == n for r in rows) for n in TOPICS},
         'tags': {tag: sum(tags[r['question']] == tag for r in rows) for tag in TAGS},
         'tag_chapters': {tag: {str(n): sum(r['chapter'] == n and tags[r['question']] == tag for r in rows)
                                for n in TOPICS} for tag in TAGS},
         'paper_menu': paper_counts},
        indent=2) + '\n', encoding='utf-8')
    for asset in ('ai-answer.css', 'ai-answer.js'):
        source = root / 'omars_studies/chemistry' / asset
        if source.is_file():
            output_root.joinpath(asset).write_bytes(source.read_bytes())
    return total


if __name__ == '__main__':
    print(json.dumps({'questions': build()}))
