"""Synchronize Omar's ICT chapters 1–4 from the reviewed publication.

Run after prepare_ict_classifications.py --publish. --check detects stale output.
The page shell and AI scripts are preserved; only generated question sections,
counts, downloads and verification metadata are replaced.
"""

import argparse
from collections import Counter
import csv
from html import escape
import json
from pathlib import Path
import re

from ict_study_tags import CHAPTER_TAGS, TAG_HELP, load_study_tags
from prepare_ict_classifications import CHAPTERS, normalized, reference_parts, reference_sort_key

ROOT = Path(__file__).resolve().parent

# Short descriptions correct inherited rationales that described sibling parts.
DESCRIPTIONS = {
    '0417/12/F/M/17 Q1(a)': ('Barcode input', 'Choosing the input device used to read a product barcode.'),
    '0417/12/F/M/17 Q1(b)': ('Microphone input', 'Choosing the input device used to capture a human voice.'),
    '0417/12/F/M/17 Q1(d)': ('Biometric eye scans', 'Choosing an input device that captures biometric details of the eye.'),
    '0417/12/M/J/16 Q4(a)': ('Computer viruses', 'Identifying malicious code that deletes files.'),
    (1, '0417/11/M/J/17 Q1'): ('Hardware and software', 'Distinguishing physical computer components from software.'),
    (2, '0417/11/M/J/17 Q1'): ('Microphone input', 'Identifying the device used to input sound.'),
    (3, '0417/11/M/J/17 Q1'): ('Backing storage', 'Identifying a hard disk as a storage device.'),
    (1, '0417/11/O/N/24 Q3(b)'): ('Internal memory', 'Giving an example of internal memory.'),
    (3, '0417/11/O/N/24 Q3(b)'): ('Backing storage', 'Giving an example of backing storage.'),
    (1, '0417/13/O/N/24 Q1(b)'): ('RAM and ROM', 'Describing uses of RAM and ROM inside a computer.'),
    (3, '0417/13/O/N/24 Q1(b)'): ('Optical and magnetic storage', 'Describing uses of Blu-ray and magnetic tape storage.'),
    (2, '0417/13/M/J/23 Q3(b)'): ('Input and output devices', 'Choosing smartphone input and output devices for creating a newsletter.'),
    (3, '0417/13/M/J/23 Q3(b)'): ('Backing storage', 'Choosing storage devices for a newsletter.'),
    (3, '0417/12/M/J/21 Q3'): ('Magnetic tape backups', 'Using magnetic tape to back up a network.'),
    (1, '0417/11/O/N/11 Q3'): ('Hardware, software and interfaces', 'Distinguishing hardware, software and command-line interaction.'),
    '0417/12/O/N/14 Q10(b)': ('Computer viruses', 'Describing viruses and their effects on a computer.'),
    '0417/12/O/N/14 Q10(c)': ('Spyware', 'Explaining how spyware threatens data security.'),
    '0417/11/O/N/16 Q5(a)': ('Computer viruses', 'Explaining a virus and its effects on a computer.'),
    '0417/11/O/N/16 Q5(b)': ('Virus prevention', 'Protecting a home computer from infection through files and removable media.'),
    '0417/11/O/N/16 Q5(c)': ('Virus quarantine', 'Dealing with an infected file that must not be deleted.'),
    '0417/12/O/N/16 Q1(a)': ('Routers', 'Identifying the network device used to connect a LAN to the internet.'),
    '0417/12/O/N/16 Q1(b)': ('Network switches', 'Identifying the device that sends data to specific computers.'),
    '0417/12/O/N/16 Q1(c)': ('Network hubs', 'Identifying the device that broadcasts data to computers in a network.'),
    '0417/12/O/N/16 Q1(d)': ('Network bridges', 'Identifying the device used to connect compatible local networks.'),
    '0417/12/O/N/16 Q5(a)': ('Web conferencing', 'Using web conferencing for meetings in different locations.'),
    '0417/12/O/N/16 Q5(b)': ('Video-conferencing equipment', 'Choosing hardware for a video conference.'),
    '0417/12/O/N/16 Q5(c)': ('Video conferencing', 'Describing drawbacks of setting up and using video conferences.'),
    '0417/12/M/J/16 Q6(a)': ('Wireless LANs', 'Identifying the type of wireless network in the scenario.'),
    '0417/12/M/J/16 Q6(b)': ('Wireless access points', 'Identifying the network device that provides Wi-Fi coverage.'),
    '0417/12/M/J/16 Q6(c)': ('Wi-Fi coverage', 'Explaining the limited range of a Wi-Fi connection.'),
}


def topic_for(row, policy_topics):
    """Use assessed objectives, rather than words elsewhere on the PDF page."""
    ref, chapter = row['question'], row['chapter']
    if (chapter, ref) in DESCRIPTIONS:
        return dict(zip(('label', 'description'), DESCRIPTIONS[chapter, ref]))
    if ref in DESCRIPTIONS:
        return dict(zip(('label', 'description'), DESCRIPTIONS[ref]))
    description = row['rationale']
    description = re.sub(r' This record identifies the source paper’s separate part .*$', '', description)
    description = re.sub(r'^Part \([^)]+\) (?:classifies|identifies|explains|compares|defines|evaluates) ', '', description, flags=re.I)
    # Publication/audit commentary does not belong in the student's topic line.
    description = re.split(r' The unlettered MICR| Only that current content|; MICR audited|; light pens are explicitly', description)[0]
    description = re.sub(r'^(?:Reviewed mixed part (?:also )?|Reviewed memory/storage question )', '', description)
    description = re.sub(r'; (?:omit |data-protection legislation in |data.protection.* stays in ).*$', '', description)
    description = re.sub(r'; the other parts.*$', '', description)
    description = description[:1].upper() + description[1:]
    if not description.endswith('.'):
        description += '.'
    text = row['rationale'].lower()
    tests = []
    if chapter == 1:
        tests = [
            (r'robot', 'Robotics'),
            (r'analogue|digital conversion|digital.form|adc|dac', 'Analogue and digital data'),
            (r'gesture', 'Gesture interfaces'), (r'dialogue', 'Dialogue interfaces'),
            (r'command.line|\bcli\b', 'Command-line and graphical interfaces'),
            (r'graphical|\bgui\b|user.interface|operating.system.interface|operating.system interfaces', 'Graphical user interfaces'),
            (r'virtual.reality|\bvr\b|augmented|extended.reality', 'Virtual and augmented reality'),
            (r'artificial.intelligence|\bai\b', 'Artificial intelligence'),
            (r'hardware.*software|software.*hardware', 'Hardware and software'),
            (r'system.*application|application.*system', 'System and application software'),
            (r'software|compiler|interpreter|linker|applet', 'Software'),
            (r'\bram\b|\brom\b|volatile|internal.memory|primary.memory|memory.types|firmware', 'Internal memory: RAM and ROM'),
            (r'\bcpu\b|processor|processing.unit|control.unit|\balu\b', 'Processors and internal hardware'),
            (r'computer.type|mobile.computer|portable.computer|devices.for.internet.access|smartphone|tablet|laptop|desktop|phablet|smartwatch|satellite.phone', 'Types of computer'),
            (r'motherboard|internal|component|hardware|sound.card|video.card|graphics.card', 'Computer hardware'),
        ]
    elif chapter == 2:
        tests = [
            (r'biometric|fingerprint|facial.recognition|handprint|eye.recognition', 'Biometric input devices'),
            (r'input.*output|output.*input|device.roles', 'Input and output devices'),
            (r'sensor|physical.variables|weather.variables|greenhouse.variables', 'Sensors and measurement'),
            (r'3d.print|3-d.print', '3D printing'),
            (r'printer|plotter|printing|inkjet|multipart', 'Printers and plotters'),
            (r'rfid.*bar.?code|bar.?code.*rfid', 'RFID and barcode readers'),
            (r'\bomr\b.*\bocr\b|\bocr\b.*\bomr\b', 'Optical mark and character recognition'),
            (r'\bocr\b|optical.character', 'Optical character recognition'),
            (r'\bomr\b|optical.mark', 'Optical mark recognition'),
            (r'rfid', 'RFID readers'), (r'bar.?code|qr.code', 'Barcode and QR readers'),
            (r'microphone|audio|sound.input', 'Audio input and output'),
            (r'actuator|motor', 'Actuators and control outputs'),
            (r'touch.?screen', 'Touch screens'),
            (r'camera|photograph|scanner', 'Cameras and scanners'),
            (r'direct|reader|card|data.capture|data.entry|recognition.methods', 'Direct data-entry devices'),
            (r'output|monitor|speaker|projector|buzzer', 'Output devices'),
            (r'input|pointing|keyboard|mouse|joystick|peripheral', 'Input devices'),
            (r'hardware|devices', 'Input and output devices'),
        ]
    elif chapter == 3:
        tests = [
            (r'solid.state.*magnetic|ssd.*hdd|hdd.*ssd|magnetic.*solid.state', 'Solid-state and magnetic storage'),
            (r'optical.*magnetic|magnetic.*optical', 'Magnetic, optical and solid-state storage'),
            (r'tape.*flash|pen.drive.*tape|tape.*ssd', 'Tape and flash backups'),
            (r'optical|blu.ray|\bcd|\bdvd', 'Optical storage'),
            (r'tape|serial|sequential', 'Magnetic tape and sequential access'),
            (r'ssd|solid.state|flash|sd.card|pen.drive|memory.stick', 'Solid-state storage'),
            (r'direct|random|rapid', 'Direct and sequential storage access'),
            (r'magnetic|hard.dis[ck]', 'Magnetic storage'),
            (r'backing|secondary|persistent|storage|media', 'Backing storage'),
        ]
    else:
        tests = [
            (r'biometric|fingerprint|facial.recognition|handprint|voice.recognition|zero.login', 'Biometric authentication'),
            (r'physical.token|electronic.token', 'Authentication tokens'),
            (r'two.factor', 'Two-factor authentication'),
            (r'password|user.id|authentication|access.control', 'Passwords and authentication'),
            (r'virus|viruses|malware|spyware|infected|infection', 'Malware and virus protection'),
            (r'firewall', 'Firewalls and network security'),
            (r'encryption|encrypted|confidential|data.security|security|data.protection|secure', 'Network security and confidentiality'),
            (r'conferenc|voip', 'Electronic conferencing'),
            (r'cloud|network.based.storage', 'Cloud storage and computing'),
            (r'bluetooth|wi.?fi', 'Wi-Fi and Bluetooth'),
            (r'router|routing|packet|ip.address', 'Routers and network addressing'),
            (r'hub|switch|bridge|\bnic\b|network.interface|network.device|network.hardware|networking.component', 'Network hardware'),
            (r'lan|wan|wireless|network.type|networked|network', 'LAN, WAN and WLAN'),
            (r'communication|transfer|connection', 'Network connections and data transfer'),
        ]
    label = next((label for pattern, label in tests if re.search(pattern, text)), None)
    if not label:
        label = policy_topics.get((chapter, ref))
    if not label:
        raise ValueError(f'Needs a specific topic label: chapter {chapter}: {ref}: {description}')
    return {'label': label, 'description': description}


def card_html(row, topic, mark_scheme):
    ref = row['question']
    match = reference_parts(ref)
    qp = f'../{row["source_pdf"]}#page={row["page"]}'
    ms = f'../{mark_scheme["mark_scheme"]}#page={mark_scheme["page"]}'
    esc = escape
    tags = topic['tags']
    tag_html = ''.join(
        f'<button type="button" class="question-tag" data-tag="{tag}" '
        f'aria-label="{esc("Filter by " + CHAPTER_TAGS[row["chapter"]][tag])}"'
        + (f' title="{esc(TAG_HELP[tag])}"' if tag in TAG_HELP else '')
        + f'>{esc(CHAPTER_TAGS[row["chapter"]][tag])}</button>' for tag in tags)
    parts = [f'<article data-year="20{match[3]}" data-tags="{esc(" ".join(tags))}">',
             '<p class="focus topic-intro">'
             + (f'<span class="question-tags" aria-label="Question tags">{tag_html}</span>' if tags else '')
             + f'<span class="topic-description">{esc(topic["description"])}</span></p>',
             f'<h3>{esc(ref)}</h3>',
             f'<p class="extract"><span>Question extract</span> {esc(row["evidence"])}</p>']
    for kind, href, page, css in [('question', qp, row['page'], ''),
                                   ('mark scheme', ms, mark_scheme['page'], ' mark-scheme')]:
        parts.append(f'<a class="pdf{css}" target="_blank" rel="noopener" href="{esc(href)}">Open {kind} · PDF page {page} <span aria-hidden="true">↗</span></a> ')
    for kind, href, page, css in [('question paper', qp, row['page'], 'question-paper'),
                                   ('mark scheme', ms, mark_scheme['page'], 'mark-scheme')]:
        parts.append(f'<details class="inline-pdf-toggle {css}"><summary>Show full {kind} · PDF page {page}</summary>'
                     f'<div class="pdf-viewer"><template class="pdf-frame-template">'
                     f'<iframe title="{esc(ref)} {kind}" loading="lazy" data-pdf-src="{esc(href)}"></iframe>'
                     f'</template><a class="pdf-viewer-open" target="_blank" rel="noopener" href="{esc(href)}">'
                     f'Open {kind} in current tab ↗</a></div></details>')
    parts.append('</article>')
    return ''.join(parts)


def build(root):
    root = Path(root)
    site = root / 'omars_studies'
    audit = root / 'papers_ICT_text/audit'
    records = json.loads((audit / 'reviewed_records.json').read_text())
    tag_assignments = load_study_tags(root / 'papers_ICT_research/study_tags.json', records)
    groups = {chapter: sorted((r for r in records if r['chapter'] == chapter), key=reference_sort_key)
              for chapter in range(1, 5)}
    policy = json.loads((root / 'papers_ICT_research/study_grouping.json').read_text())
    policy_topics = {(a['chapter'], a['question']): a['topic'] for a in policy['adjustments']}
    mappings = json.loads((audit / 'mark_scheme_pages.json').read_text())['references']
    outputs, topic_metadata = {}, {}
    used_mappings = {}
    sections = []
    markdown = ['# ICT 0417 · Paper 1 classified questions', '',
                f'Chapters 1–4 · {sum(map(len, groups.values()))} classified question entries · Available past papers from 2009–2026.', '',
                'Chapter 4 includes authentication, biometrics and network security. Standalone internet/intranet/extranet questions are grouped under chapter 10 (Communication).', '',
                'Open the original PDF for the complete question, diagrams and answer spaces. Page numbers count from the PDF cover.', '']
    for chapter, rows in groups.items():
        # Verify authoritative TXT/CSV and publication records agree before touching site outputs.
        classified = root / f'papers_ICT_text/paper1/CLASSIFIED/chapter{chapter}'
        txt = classified.with_suffix('.txt').read_bytes()
        sidecar = classified.with_suffix('.csv').read_bytes()
        with classified.with_suffix('.csv').open(newline='') as f:
            csv_rows = list(csv.DictReader(f))
        if txt.decode().splitlines() != [r['question'] for r in rows] or [(r['question'], r['page']) for r in rows] != [(r['question'], int(r['page'])) for r in csv_rows]:
            raise ValueError(f'Canonical TXT/CSV and reviewed records disagree: chapter {chapter}')
        outputs[site / f'paper1/chapter{chapter}.txt'] = txt
        outputs[site / f'paper1/chapter{chapter}.csv'] = sidecar
        sections.append(f'<section data-chapter="{chapter}" aria-labelledby="chapter-{chapter}"><header class="chapter-heading">'
                        f'<p class="eyebrow">CHAPTER {chapter}</p><h2 id="chapter-{chapter}">{escape(CHAPTERS[chapter])}</h2>'
                        f'<p class="chapter-count">{len(rows)} questions · <a href="paper1/chapter{chapter}.txt">TXT</a> · '
                        f'<a href="paper1/chapter{chapter}.csv">CSV</a></p></header>')
        markdown += [f'<a id="chapter-{chapter}"></a>', f'## Chapter {chapter} · {CHAPTERS[chapter]}', '']
        for row in rows:
            ref = row['question']
            ms = mappings[ref]
            if ms['mark_scheme'] != row['source_pdf'].replace('_qp_', '_ms_') or not (root / ms['mark_scheme']).is_file():
                raise ValueError(f'Missing or mismatched mark scheme: {ref}')
            topic = topic_for(row, policy_topics)
            topic['tags'] = tag_assignments.get(f'{chapter}:{ref}', [])
            if len(topic['description']) > 260:
                raise ValueError(f'Topic description needs shortening: {ref}')
            topic_metadata[f'{chapter}:{ref}'] = topic
            used_mappings[ref] = ms
            sections.append(card_html(row, topic, ms))
            tag_text = ', '.join(CHAPTER_TAGS[chapter][tag] for tag in topic['tags'])
            markdown.append(f'- {ref}' + (f' · **{tag_text}**' if tag_text else '')
                            + f' · [Question PDF, p. {row["page"]}](../../{row["source_pdf"]}#page={row["page"]}) · [Mark scheme, p. {ms["page"]}](../../{ms["mark_scheme"]}#page={ms["page"]})')
        sections.append('</section>')
        markdown.append('')
    source = (site / 'index.html').read_text()
    # Match only generated question sections; preserve forms, dialogs and scripts.
    pattern = r'<section data-chapter="[1-4]".*?</section>'
    matches = list(re.finditer(pattern, source, re.S))
    if len(matches) != 4:
        raise ValueError('Expected four generated chapter sections')
    source = source[:matches[0].start()] + '\n'.join(sections) + '\n' + source[matches[-1].end():].lstrip('\n')
    total = sum(map(len, groups.values()))
    tag_options = '<option value="">All tags</option>' + ''.join(
        f'<optgroup label="Chapter {chapter}" data-chapter="{chapter}">'
        + ''.join(f'<option value="{tag}" data-chapter="{chapter}">{escape(label)}</option>'
                  for tag, label in tags.items()) + '</optgroup>'
        for chapter, tags in CHAPTER_TAGS.items() if tags)
    source, replaced = re.subn(r'(<select id="tag"[^>]*>).*?(</select>)',
                               lambda match: match[1] + tag_options + match[2], source, count=1, flags=re.S)
    if replaced != 1:
        raise ValueError('Expected one tag filter')
    source = re.sub(r'(<p id="total"[^>]*>).*?(</p>)', rf'\g<1>{total} questions\2', source, count=1)
    outputs[site / 'index.html'] = source.encode()
    outputs[site / 'paper1/questions.md'] = ('\n'.join(markdown) + '\n').encode()
    outputs[audit / 'study_topics.json'] = (json.dumps(topic_metadata, indent=2, ensure_ascii=False) + '\n').encode()
    ms_summary = dict(source_count=len({v['mark_scheme'] for v in used_mappings.values()}),
                      reference_count=len(used_mappings),
                      match_counts=dict(Counter(v['match'] for v in used_mappings.values())),
                      references=used_mappings)
    outputs[site / 'paper1/mark_scheme_pages.json'] = (json.dumps(ms_summary, indent=2) + '\n').encode()
    verification = dict(
        chapter_1_to_4_displayed_rows=total,
        chapter_counts={str(k): len(v) for k, v in groups.items()},
        chapter_1_to_4_unique_references=len(used_mappings),
        mark_scheme_reference_mappings=len(used_mappings),
        new_mark_scheme_mappings_reviewed=json.loads((audit / 'mark_scheme_pages.json').read_text())['new_reference_mappings_reviewed'],
        topic_descriptions=len(topic_metadata),
        tag_counts={str(chapter): dict(Counter(tag for row in rows
                                             for tag in tag_assignments.get(f'{chapter}:{row["question"]}', [])))
                    for chapter, rows in groups.items()},
        untagged_rows={str(chapter): sum(not tag_assignments.get(f'{chapter}:{row["question"]}') for row in rows)
                       for chapter, rows in groups.items()},
        source_papers=len({r['source_pdf'] for rows in groups.values() for r in rows}),
        all_classified_assignments=len(records),
        inline_pdf_templates=total * 2,
        initial_live_pdf_frames=0,
        scope='Counts and consistency from sync_omar_ict_site.py; QP evidence validated by the canonical publisher. New MS mappings reviewed against extracted answer text. Existing MS mappings retained, including the corrected 2024 Q3(b) page 6. Browser behavior is checked separately by tests/check_omar_loading.cjs and tests/check_omar_ai.cjs.',
        grouping_policy='papers_ICT_research/study_grouping.json',
    )
    outputs[site / 'paper1/pdf_exhaustive_verification.json'] = (json.dumps(verification, indent=2) + '\n').encode()
    return outputs, verification


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    outputs, summary = build(args.root)
    stale = [str(p.relative_to(args.root)) for p, body in outputs.items() if not p.exists() or p.read_bytes() != body]
    if args.check and stale:
        raise SystemExit('Stale study site output:\n' + '\n'.join(stale))
    if not args.check:
        for p, body in outputs.items():
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(body)
    print(json.dumps({'check': args.check, 'changed_files': len(stale), 'chapters': summary['chapter_counts'],
                      'questions': summary['chapter_1_to_4_displayed_rows'], 'unique_references': summary['chapter_1_to_4_unique_references']}, indent=2))


if __name__ == '__main__':
    main()
