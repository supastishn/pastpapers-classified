"""Build Omar's Chemistry 0620 classified-question study page."""
import csv
import html
import json
import re
from pathlib import Path
from omar_site_tags import question_starts, question_key, publish_tags, chapter_picker, FILTER_STYLE

from chemistry_parts import expand
from chemistry_tags import TAGS, TAG_HELP, load_study_tags
from functools import cache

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
YEAR = re.compile(r'^[^/]+/[^/]+/[^/]+/[^/]+/(\d{2})\b')


OLD_PAPER = {'11': '1', '12': '1', '21': '2', '22': '2', '23': '2',
             '31': '3', '32': '3', '33': '3', '51': '5', '52': '5', '53': '5',
             '61': '6', '62': '6', '63': '6'}


def paper_file(prefix, component):
    candidates = [component, str(int(component))]
    if component in OLD_PAPER:
        candidates.append(OLD_PAPER[component])
    for value in list(candidates):
        candidates.append(value.zfill(2))
    for value in dict.fromkeys(candidates):
        path = ROOT / f'papers_CHEM/{prefix}_{value}.pdf'
        if path.is_file():
            return path
    return ROOT / f'papers_CHEM/{prefix}_{int(component)}.pdf'


@cache
def pdf_for(reference):
    match = REF.fullmatch(reference)
    if not match:
        return None
    component, session, year, _ = match.groups()
    stem = f'0620_{SESSION[session]}{year}'
    return pdf_path(stem, component)


@cache
def pdf_path(stem, component):
    path = paper_file(stem + '_qp', component)
    return path.relative_to(ROOT).as_posix() if path.is_file() else None


def build(root=ROOT):
    root = Path(root)
    source_root = root / 'papers_CHEM_text'
    output_root = root / 'omars_studies/chemistry'
    output_root.mkdir(parents=True, exist_ok=True)
    rows = []
    for paper_dir in sorted(source_root.glob('paper[246]')):
        for csv_path in sorted((paper_dir / 'CLASSIFIED').glob('chapter*.csv'), key=lambda p: int(p.stem[7:])):
            chapter = int(csv_path.stem[7:])
            with csv_path.open(newline='') as handle:
                for row in csv.DictReader(handle):
                    row['chapter'] = chapter
                    row['paper'] = int(paper_dir.name[5:])
                    row['pdf'] = pdf_for(row['question'])
                    rows.append(row)
    references = {r['question'] for r in rows if r['paper'] == 6}
    reviewed = load_study_tags(root / 'papers_CHEM_research/study_tags.json', references)
    starts = question_starts(rows)
    chapter_reviews = json.loads((root / 'papers_CHEM_research/subpart_chapters.json').read_text())
    rows, tags = expand(rows, source_root, reviewed, chapter_reviews)
    starts = question_starts(rows, starts)
    corrections = json.loads((root / 'papers_CHEM_research/experiment_review.json').read_text())
    for ref, skills in corrections.items():
        if ref.startswith('0620/5'):
            continue  # Preserve reviews of regular practical papers outside this menu.
        if ref not in tags or not skills or not set(skills) <= TAGS.keys():
            raise ValueError(f'Invalid Chemistry review entry: {ref}')
        tags[ref] = sorted(set(skills))
    rows.sort(key=lambda r: (r['chapter'], r['question']))
    for paper in (2, 4, 6):
        folder = output_root / f'paper{paper}/CLASSIFIED'
        folder.mkdir(parents=True, exist_ok=True)
        for chapter in TOPICS:
            with (folder / f'chapter{chapter}.csv').open('w', newline='') as handle:
                writer = csv.writer(handle, lineterminator='\n')
                writer.writerow(['question', 'page'])
                writer.writerows((r['question'], r['page']) for r in rows
                                 if r['paper'] == paper and r['chapter'] == chapter)
    paper6_rows = [r for r in rows if r['paper'] == 6]
    publish_tags(output_root, TAGS, TAG_HELP, tags)
    schemes = {r["pdf"] for r in rows if r["pdf"]}
    schemes = {pdf for pdf in schemes if (root / pdf.replace("_qp_", "_ms_")).is_file()}
    ms_pages = json.loads((source_root / 'mark_scheme_pages.json').read_text())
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
            ms_available = row["pdf"] in schemes
            ms_page = ms_pages.get(ms_path, {}).get(row['question'].split(' Q')[1])
            fragment = f'#page={ms_page}' if ms_page else ''
            page_label = f' · PDF page {ms_page}' if ms_page else ' PDF'
            ms_link = (f'<a class="pdf mark-scheme" target="_blank" rel="noopener" '
                       f'href="../../{html.escape(ms_path)}{fragment}">Open mark scheme{page_label} ↗</a>' if ms_available else
                       '<span class="unavailable">Mark-scheme PDF unavailable for this entry</span>')
            year_match = YEAR.match(row['question'])
            if not year_match:
                raise ValueError(f'Unrecognised Chemistry reference: {row["question"]}')
            cards.append(f'<article hidden data-year="20{year_match.group(1)}" '
                         f'data-paper="{row["paper"]}" '
                         f'data-question-page="{starts[question_key(row["question"])]}" '
                         f'data-search="{html.escape(row["question"].lower())}">'
                         f'<h3>{ref}</h3><p class="muted">Chapter {chapter} · Paper {row["paper"]}</p>'
                         f'{link} {ms_link}</article>')
        sections.append(f'<section data-batch="40" data-chapter="{chapter}"><header><p class="eyebrow">CHAPTER {chapter}</p>'
                        f'<h2>{html.escape(TOPICS[chapter])}</h2><p class="count">{len(chapter_rows)} question entries</p>'
                        f'</header>{"".join(cards)}</section>')
    total = len(rows)
    page = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Omar’s studies · Chemistry</title><link rel="stylesheet" href="ai-answer.css"><link rel="stylesheet" href="../shorts.css?v=14"><style>
*{{box-sizing:border-box}}body{{margin:0;background:#f7f4ee;color:#302d28;font:16px/1.5 system-ui,sans-serif}}main{{max-width:980px;margin:auto;padding:1rem}}h1,h2,h3{{line-height:1.25}}h1{{margin:.3rem 0}}h2{{margin:.2rem 0}}h3{{font-size:1rem;margin:0;overflow-wrap:anywhere}}a{{color:#1268a8;text-underline-offset:3px}}.eyebrow{{font-size:.78rem;letter-spacing:.1em;font-weight:700;color:#81653d;margin:0}}.intro{{padding:.5rem 0 1rem}}.muted,.count,.unavailable{{color:#6e665d}}.filters{{position:sticky;top:0;z-index:1;background:#f7f4ee;border-bottom:1px solid #d8cfc2;padding:1rem 0;display:flex;gap:.7rem;flex-wrap:wrap}}label{{font-weight:650}}input,select,button{{font:inherit;border:1px solid #b9aa98;border-radius:8px;padding:.55rem;background:#fff;color:inherit}}input{{flex:1;min-width:14rem}}button{{cursor:pointer}}section header{{padding:1.5rem 0 .2rem}}article{{background:#fff;border:1px solid #e0d8ce;border-radius:10px;margin:.65rem 0;padding:.85rem}}article p{{margin:.3rem 0}}.question-tags{{display:flex;flex-wrap:wrap;align-items:center;gap:.4rem}}.question-tag{{display:inline-block;width:auto;padding:.18rem .6rem;border:1px solid #b7d0eb;border-radius:999px;background:#edf5ff;color:#164e87;font-size:.78rem;font-weight:650;line-height:1.5;text-align:left}}.question-tag:hover{{background:#dcecff;border-color:#6d9dce}}.pdf{{font-weight:650}}.inline-pdf-toggle{{margin-top:.55rem}}.inline-pdf-toggle summary{{cursor:pointer;color:#145cb3;font-weight:700;padding:.35rem 0}}.pdf-viewer{{margin-top:.45rem;min-width:0;background:#f4f7fb;border:1px solid #d5e0ec;border-radius:9px;padding:.6rem}}.pdf-viewer iframe{{display:block;width:100%;height:min(68vh,620px);min-height:400px;border:1px solid #a5b8ce;border-radius:5px;background:#fff}}.pdf-viewer>a{{display:inline-block;padding:.45rem 0;font-size:.9rem;font-weight:600}}[hidden]{{display:none!important}}#total{{margin:.8rem 0;font-weight:650}}footer{{padding:2rem 0;color:#6e665d}}@media(max-width:600px){{.filters{{position:static}}input{{min-width:100%}}}}@media(max-width:700px){{.pdf-viewer iframe{{height:65vh;min-height:350px}}}}
{FILTER_STYLE}
</style></head><body><main><header class="intro"><p class="eyebrow">OMAR’S STUDIES · CAMBRIDGE IGCSE 0620</p><h1>Chemistry classified questions</h1><p>Paper 2, Paper 4 and Paper 6 (Alternative to Practical) · 2002–2026</p><p class="muted">Search by question reference, filter by chapter, year or skill tag for Papers 4 and 6, open question-paper and mark-scheme PDFs where available, mark your progress, and use AI Answer Mode with both documents where available.</p><p><a href="../index.html">← ICT studies</a> · <a href="../physics/index.html">Physics studies</a> · <a href="../../index.html">← Paper opener</a></p></header><form class="filters" onsubmit="return false">{chapter_picker(TOPICS)}<label>Year <select id="year"><option value="">All years</option>{''.join(f'<option>{y}</option>' for y in range(2026,2001,-1))}</select></label><label>Tag <select id="tag"><option value="">All tags</option></select></label><label>Progress <select id="progress"><option value="">All</option><option value="solved">Solved</option><option value="unsolved">Unsolved</option></select></label><input id="search" type="search" placeholder="Search e.g. 0620/42/M/J/24 Q3(a)" autocomplete="off"><button id="reset" type="button">Clear filters</button></form><div class="toolbar"><button id="shorts-open" type="button" aria-haspopup="dialog">▶ Shorts mode</button> <button id="ai-settings-open" type="button" aria-haspopup="dialog">AI Answer Mode settings</button></div><p id="total" aria-live="polite">{total} question entries</p><p id="empty" hidden>No matching questions. Try clearing a filter.</p>{''.join(sections)}<dialog id="pdf-viewer-dialog" class="pdf-dialog" aria-label="PDF viewer"><div class="pdf-dialog-bar"><strong id="pdf-viewer-heading">PDF viewer</strong><button type="button" id="pdf-viewer-close">Close PDF</button></div><template id="pdf-viewer-template"><iframe id="pdf-viewer-frame" title="PDF viewer" loading="lazy"></iframe></template><a id="pdf-viewer-direct" href="#">Open PDF directly</a></dialog><dialog id="ai-settings" class="ai-dialog" aria-labelledby="ai-settings-title"><form id="ai-settings-form"><h2 id="ai-settings-title">AI Answer Mode settings</h2><label>LiteLLM API base URL<input id="ai-api-base" type="url" placeholder="http://localhost:4000/v1"></label><label>LiteLLM model name<input id="ai-model" type="text" placeholder="Enter a model name"></label><label>System prompt<textarea id="ai-system-prompt" rows="8"></textarea></label><p class="ai-help">Set the LiteLLM URL and model used by AI Answer Mode. Settings are saved in this browser.</p><button type="button" id="ai-test-connection">Test connection</button><p id="ai-connection-status" class="ai-status" role="status" aria-live="polite"></p><div class="ai-actions"><button type="button" id="ai-settings-cancel">Close</button><button type="submit">Save settings</button></div></form></dialog><footer>Written questions are split and skill-tagged automatically using the reviewed Chemistry classifications and paper text. Historical papers may retain their original component numbers.</footer></main><script src="study-tags.js?v=10" defer></script><script src="../question-filters.js?v=7" defer></script><script src="ai-answer.js?v=7" defer></script><script src="../question-highlight.js" defer></script><script src="../pdf-viewer.js" defer></script><script src="../shorts.js?v=16" defer></script></body></html>'''
    output_root.joinpath('index.html').write_text(page)
    output_root.joinpath('manifest.json').write_text(json.dumps({
        'questions': total,
        'chapters': {str(n): sum(r['chapter'] == n for r in rows) for n in TOPICS},
        'paper6_questions': len(paper6_rows),
        'paper6_unique_questions': len({r['question'] for r in paper6_rows}),
        'tags': {tag: sum(1 for r in rows if tag in tags.get(r['question'], ())) for tag in TAGS},
        'tag_chapters': {tag: {str(n): sum(1 for r in rows if r['chapter'] == n and tag in tags.get(r['question'], ()))
                                for n in TOPICS} for tag in TAGS},
    }, indent=2) + '\n')
    return total


if __name__ == '__main__':
    print(json.dumps({'questions': build()}))
