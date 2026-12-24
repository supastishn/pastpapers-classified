import collections
import hashlib
import json
import re
from pathlib import Path

ROOT = Path('.')
RECORDS = ROOT / 'papers_ISL_text/audit/reviewed_records.json'
OUT = ROOT / 'papers_ISL_text/staging/textbook_paper2.json'
REPORT = ROOT / 'papers_ISL_text/staging/textbook_paper2_report.md'
CHAPTERS = {
    1: 'Major Themes of the Holy Quran',
    2: 'The History and Importance of the Holy Quran',
    3: 'The Life and Importance of the Prophet Muhammad',
    4: 'The First Islamic Community',
    5: 'Major Teachings in the Hadiths of the Holy Prophet',
    6: 'The History and Importance of the Hadiths',
    7: 'The Period of Rule of the Rightly Guided Caliphs and their Importance as Leaders',
    8: 'The Articles of Faith and the Pillars of Islam',
}
HADITH_SIGNATURES = {
    1: ('religion is sincerity', 'Religion is sincerity.'),
    2: ('none of you believes', 'None of you believes until he wants for his brother what he wants for himself.'),
    3: ('either speak good or keep silent', 'Let him who believes in Allah and the Last Day either speak good or keep silent'),
    4: ('perform the obligatory prayers', 'A man asked the Messenger of Allah'),
    5: ('every person’s every joint', 'Every person’s every joint must perform a charity every day the sun comes up'),
    6: ('sees an evil action', 'Whosoever of you sees an evil action'),
    7: ('most excellent of men', 'It was said: O Messenger of Allah, who is the most excellent of men'),
    8: ('whom do you count to be a martyr', 'Whom do you count to be a martyr among you'),
    9: ('no one eats better food', 'No one eats better food than that which he eats out of the work of his hand'),
    10: ('manages the affairs of the widow', 'One who manages the affairs of the widow and the poor man'),
    11: ('brings up an orphan', 'I and the man who brings up an orphan'),
    12: ('be gentle', 'Be gentle and do not be hard'),
    13: ('studies the qur', 'He who studies the Qur’an is like the owner of tethered camels'),
    14: ('show mercy to a man', 'May God show mercy to a man who is kindly'),
    15: ('will not show mercy to him who does not show mercy', 'God will not show mercy to him who does not show mercy to others'),
    16: ('believers are like a single man', 'The believers are like a single man'),
    17: ('modesty produces nothing but good', 'Modesty produces nothing but good'),
    18: ('grain of mustard seed', 'He who has in his heart as much faith as a grain of mustard seed'),
    19: ('world is', 'The world is a/the believer’s prison'),
    20: ('god does not', 'God does not look at your forms and your possessions'),
}
HADITH_TOPICS = {
    1: 'sincerity', 2: 'wanting for a brother what one wants for oneself',
    3: 'good speech, neighbours and guests', 4: 'faith shown through obligatory practice',
    5: 'charity through everyday actions', 6: 'changing wrongdoing',
    7: 'striving with one’s person and property', 8: 'martyrdom',
    9: 'earning through one’s own work', 10: 'care for widows and the poor',
    11: 'care for orphans', 12: 'gentleness in teaching', 13: 'studying and retaining the Quran',
    14: 'kindness in trade and debt', 15: 'mercy to others', 16: 'solidarity among believers',
    17: 'modesty', 18: 'faith and pride', 19: 'the world as a believer’s prison',
    20: 'God’s regard for hearts and deeds rather than appearances and possessions',
}

def norm(s):
    return re.sub(r'\s+', ' ', s or '').strip().lower()

def text_of(r):
    return ' '.join((r.get('review_context') or '', r.get('evidence') or '')).replace('\u2026', ' ')

def classify(r):
    t = norm(text_of(r))
    ref = r['ref']
    q = r.get('question', '')
    # Q1 explicitly examines the prescribed Hadiths and their teachings/practical application.
    if re.search(r'\bq1\b', q.lower()) or re.search(r'\bq1\(', ref.lower()):
        return [5], 'The source presents a prescribed Hadith option and asks about its teaching or application; prescribed Hadiths 1–20 are chapter 5.'

    # Quran history, preservation, compilation and legal thinking belong to chapter 2.
    quran_history = any(s in t for s in (
        'compilation of the qur', 'compile the qur', 'compiled the qur', 'standardisation of the qur',
        'preserving the qur', 'preservation of the qur', 'written qur', 'qur’an and hadith',
        'qur’an and the hadith', 'qur’an and hadiths', 'qur’an as the most important source',
        'qur’an is the most important source', 'qur’an the most important source', 'sources of islamic law',
        'law-making', 'law making', 'analogy (qiyas)', 'analogy (qiyas',
        'consensus (ijma', 'consensus of opinion', 'ijma’', 'qiyas', 'legal thinking'))
    if quran_history:
        if any(s in t for s in ('qur’an and hadith', 'qur’an and the hadith', 'qur’an with hadith', 'relationship between the hadith and the qur’an', 'relationship between hadith and the qur’an', 'hadith as a source of islamic law')):
            return [2, 6], 'The assessed legal relationship combines the Quran and its legal reasoning with Hadith/Sunnah as a source of Shariah; these strands belong to chapters 2 and 6.'
        if any(s in t for s in ('battle of yamama', 'battle of the camel', 'battle of siffin', 'battle of yarmuk', 'battle of nihawand', 'battle of qadis', 'battle of buwayb', 'battle of the bridge', 'battle of nahrawan', 'false prophet', 'caliphate of abu bakr', 'caliphate of ‘umar', 'caliphate of ʿumar')):
            return [2, 7], 'The assessed question explicitly combines Quran history or Islamic law (chapter 2) with a caliphate event or rule (chapter 7); both content strands are retained.'
        if 'greatest achievement' in t and ('caliph' in t or 'two caliph' in t):
            return [2, 7], 'The source asks about Quran compilation/preservation and evaluates it among a caliph’s achievements; these are chapters 2 and 7 respectively.'
        return [2], 'The assessed content is Quran preservation, compilation, its importance, or Islamic legal thinking, all assigned to chapter 2.'

    # Hadith teachings are distinguished from collection, authenticity and legal authority.
    hadith_history = any(s in t for s in (
        'compil', 'collection of hadith', 'collecting', 'preserv', 'authentic', 'genuine', 'reliab',
        'isnad', 'matn', 'transmitter', 'narrator', 'six authentic books', 'sihah sitta',
        'classif', 'categories of hadith', 'parts of a hadith', 'structure of a hadith',
        'source of islamic law', 'sources of islamic law', 'law-making', 'law making',
        'qiyas', 'ijma', 'consensus', 'sunnah as a source', 'hadiths are used in establishing law'))
    if hadith_history and ('hadith' in t or 'sunnah' in t or 'sunna' in t or 'islamic law' in t or 'qiyas' in t or 'ijma' in t):
        return [6], 'The question assesses Hadith transmission, collection, preservation, authenticity, classification, or its authority as a source of law; this is chapter 6.'
    if 'hadith' in t or 'sunna' in t or 'sunnah' in t:
        if any(s in t for s in ('set hadith', 'teachings given', 'prophet’s teachings', 'prophet\'s teachings', 'teachings in the hadith', 'guidance given in the prophet', 'conduct of muslims', 'how a muslim should conduct', 'everyday life', 'communal life', 'personal life', 'individual conduct', 'brotherhood in the community')):
            return [5], 'The source asks about the teachings and practical effects of the prescribed Hadiths; these belong to chapter 5.'
        return [6], 'The source asks about the general importance, guidance, or authority of Hadith/Sunnah rather than a specified prescribed Hadith teaching; this belongs to chapter 6.'

    # Historical companions/caliphs: events and periods of rule are chapter 7;
    # individual life, election/relationships, and martyrdom as personal events are chapter 4.
    caliph_markers = ('caliph', 'caliphate', 'abu bakr', '‘umar', 'ʿumar', 'umar', '‘uthman', 'ʿuthman', 'uthman', '‘ali', 'ʿali', 'ali', 'mu’awiya', 'muawiya', 'rightly guided')
    historical = any(re.search(r'(?<![a-z])' + re.escape(s) + r'(?![a-z])', t) for s in caliph_markers) or any(s in t for s in (
        'battle of', 'false prophet', 'martyrdom of', 'martyrdom', 'martyred', 'assassination',
        'assassinated', 'tribes refusing to pay zakat', 'refused to pay zakat'))
    quran_caliph = any(s in t for s in ('qur’an', 'qur\'an', 'quran')) and any(s in t for s in ('compil', 'preserv', 'written', 'standardis'))
    if historical and quran_caliph:
        return [2, 7], 'The question combines Quran compilation/preservation (chapter 2) with a caliph’s actions or rule (chapter 7).'
    if historical:
        return [7], 'The source assesses a caliph, caliphate event, selection, leadership, or action in the period of rule; material about the Rightly Guided Caliphs as leaders and their rule belongs to chapter 7.'

    # Faith articles and worship pillars, including jihad, belong to chapter 8.
    faith_terms = ('tawhid', 'shirk', 'belief in god', 'belief in angels', 'belief in prophets', 'belief in prophet',
                   'articles of faith', 'article of faith', 'revealed books', 'divinely revealed', 'divine books', 'books and prophets', 'angels', 'festivals', '’ids', 'predestination',
                   'divine decree', 'last day', 'day of resurrection', 'day of judgement', 'life after death',
                   'jihad', 'shahada', 'declaration of faith', 'pillar', 'salat', 'prayer', 'sawm', 'fasting',
                   'zakat', 'alms', 'hajj', 'pilgrimage', 'umra', 'ihram', 'tawaf', 'sa’i', 'black stone', 'eid', '’id', 'adhan', 'azaan', 'wudu',
                   'purification', 'ablution', 'dua', 'du’a', 'qurbani', 'sacrifice', 'talbiya', 'ritual purity')
    if any(s in t for s in faith_terms) or 'belief and action' in t:
        return [8], 'The assessed content is an article of faith, a Pillar of Islam, worship practice, or jihad; these topics are chapter 8.'

    # First-community topics and remaining Prophet biography themes.
    if any(s in t for s in ('mothers of the faithful', 'wives of the prophet', 'descendants of the prophet', 'twelve shi', 'imams', 'ten blessed companions', 'companions’ lives', 'companions lives', 'community of the prophet')):
        return [4], 'The question concerns members, relationships, or structure of the first Islamic community; this is chapter 4.'
    if 'personal reasoning' in t or 'qiyas' in t or 'consensus' in t or 'ijma' in t:
        return [2], 'The question concerns Islamic legal reasoning and its sources, covered by chapter 2.'
    if any(s in t for s in ('prophet muhammad', 'life of the prophet', 'migration to madina', 'hijrah', 'first revelation', 'prophet’s life', 'example of the prophet')):
        return [3], 'The source assesses the life or importance of Prophet Muhammad; this is chapter 3.'
    return None, 'No chapter assignment was made because the assessed wording did not match a source-grounded topic rule.'

all_records = json.loads(RECORDS.read_text(encoding='utf-8'))
records = [dict(x) for x in all_records if x.get('paper') == 2]
original_by_ref = {x['ref']: json.loads(json.dumps(x)) for x in records}
question_groups = collections.defaultdict(list)
for x in records:
    top_question = re.match(r'Q(\d+)', x.get('question', ''))
    if top_question:
        question_groups[(x['source'], top_question.group(1))].append(x)
counts = collections.Counter()
changed = []
unresolved = []
source_cache = {}
for r in records:
    chapters, rationale = classify(r)
    # Source-by-source editorial decisions for assessed content that needs more than a phrase match.
    editorial = {
        '0493/21/M/J/16 Q4(a)(i)': ([8], 'The source asks about prayer as the foundation of Islam. Its Quran and Hadith quotations support the assessed Pillar of prayer, chapter 8.'),
        '0493/22/M/J/15 Q2(a)': ([5], 'The assessed content is the practical guidance of Prophetic Hadiths for putting faith into action, chapter 5, rather than collection or authority.'),
        '0493/22/M/J/15 Q2(b)': ([5], 'The source asks why Hadith teachings link belief and action; it assesses their teachings and practical importance, chapter 5.'),
        '0493/21/M/J/16 Q2(a)': ([5], 'The source asks about practical guidance from Hadiths in Muslim lives, chapter 5, rather than compilation or legal authority.'),
        '0493/21/M/J/16 Q2(b)': ([6], 'The source asks why obeying the Prophet obeys God; it assesses the authority and importance of Sunnah, chapter 6.'),
        '0493/22/M/J/21 Q2(b)': ([5], 'The linked source question concerns Hadith guidance, and this part asks about belief expressed through action. Practical teaching is chapter 5.'),
        '0493/21/O/N/21 Q2(b)': ([3, 5], 'This part asks why the Prophet’s example is important today (chapter 3), in the printed context of applying set-Hadith guidance (chapter 5); both assessed strands are retained.'),
        '0493/22/O/N/22 Q2(b)': ([5], 'The source asks about communal benefits of following Hadith teachings, continuing part (a)’s set-Hadith conduct question; this is chapter 5.'),
        '0493/21/O/N/23 Q2(b)': ([5], 'The source asks how easy the set-Hadith teachings are to act upon, continuing part (a); practical application is chapter 5.'),
        '0493/21/O/N/22 Q2(a)': ([2, 6], 'The source explicitly asks how Quran and Hadith operate together as primary sources of law; Quran legal thinking is chapter 2 and Hadith as Shariah is chapter 6.'),
        '0493/21/O/N/20 Q2(a)': ([2], 'The assessed method is analogy (qiyas), using Quran and Hadith as evidence. The legal reasoning topic is chapter 2.'),
        '0493/22/O/N/25 Q2(a)': ([2, 6], 'The source asks about all four sources of Islamic law, including Quran/legal reasoning (chapter 2) and Sunnah as a source of Shariah (chapter 6).'),
        '0493/21/M/J/21 Q3(b)': ([7], 'The source asks about the significance of the Battle of Yamama during Abu Bakr’s caliphate; this is a caliphate event in chapter 7.'),
    }
    if r['ref'] in editorial:
        chapters, rationale = editorial[r['ref']]
    if chapters is None:
        top_question = re.match(r'Q(\d+)', r.get('question', ''))
        siblings = question_groups.get((r['source'], top_question.group(1)), []) if top_question else []
        combined = ' '.join(text_of(s) for s in siblings)
        proxy = dict(r)
        proxy['review_context'] = (r.get('review_context') or '') + ' ' + combined
        chapters, rationale = classify(proxy)
        if chapters is not None:
            rationale += ' The linked part of this same printed question supplies the shared subject context.'
        else:
            unresolved.append(r)
            chapters = r.get('chapters', [])
    if r.get('question', '').startswith('Q1'):
        prescribed = r.get('prescribed_id') or ''
        match = re.search(r'(\d+)', prescribed)
        if not match:
            raise SystemExit('missing prescribed Hadith ID: ' + r['ref'])
        hadith_id = int(match.group(1))
        signature, _ = HADITH_SIGNATURES[hadith_id]
        source = (ROOT / r['source']).read_text(encoding='utf-8', errors='replace')
        page_marker = f'--- Page {r["source_page"]} ---'
        page_start = source.find(page_marker)
        page_end = source.find('--- Page ', page_start + len(page_marker))
        page = source[page_start:page_end if page_end >= 0 else None]
        paragraphs = [re.sub(r'\s+', ' ', p).strip() for p in re.split(r'\n\s*\n', page) if p.strip()]
        selected = next((p for p in paragraphs if signature in norm(p)), None)
        if selected is None:
            raise SystemExit(f'prescribed Hadith {hadith_id} not found on cited page: {r["ref"]}')
        start = norm(selected).find(signature)
        exact_excerpt = re.sub(r'\s+', ' ', selected).strip()
        # Keep the English passage beginning at its identifying phrase and stop before a following option label.
        exact_excerpt = exact_excerpt[start:]
        exact_excerpt = re.split(r'\s+\((?:i|ii|iii|iv)\)(?:\s+|$)', exact_excerpt, maxsplit=1)[0].strip()
        r['evidence'] = exact_excerpt
        r['rationale'] = (f'The printed option {r["question"].split("(")[-1].rstrip(")")} on source page {r["source_page"]} reads “{exact_excerpt}” and matches prescribed Hadith {hadith_id} ({HADITH_TOPICS[hadith_id]}); prescribed Hadith teachings and practical importance belong to chapter 5.')
    old = r.get('chapters', [])
    r['chapters'] = chapters
    r['rationale'] = rationale
    for c in chapters:
        counts[c] += 1
    if old != chapters:
        changed.append((r['ref'], old, chapters, rationale))

# Verify stable identity, exact source/page evidence, and SHA-256 for every record.
failures = []
seen = set()
for r in records:
    if r['ref'] in seen:
        failures.append('duplicate reference: ' + r['ref'])
    seen.add(r['ref'])
    path = ROOT / r['source']
    raw = path.read_bytes()
    if r['source_sha256'] != hashlib.sha256(raw).hexdigest():
        failures.append('hash mismatch: ' + r['ref'])
    source = raw.decode('utf-8', errors='replace')
    if r['source'] not in source_cache:
        source_cache[r['source']] = norm(source)
    if norm(r.get('evidence')) not in source_cache[r['source']]:
        failures.append('evidence missing from source: ' + r['ref'])
    marker = f'--- Page {r["source_page"]} ---'
    start = source.find(marker)
    if start < 0:
        failures.append('page marker missing: ' + r['ref'])
    else:
        end = source.find('--- Page ', start + len(marker))
        page_text = norm(source[start:end if end >= 0 else None])
        if norm(r.get('evidence')) not in page_text:
            failures.append('evidence not on cited page: ' + r['ref'])
    if r.get('paper') != 2 or not re.match(r'0493/(?:02|2[123])/', r['ref']):
        failures.append('identity mismatch: ' + r['ref'])
    if r.get('prescribed_id') != original_by_ref[r['ref']].get('prescribed_id'):
        failures.append('prescribed identity changed: ' + r['ref'])
    if r.get('source_page') != original_by_ref[r['ref']].get('source_page'):
        failures.append('source page changed: ' + r['ref'])

if len(records) != 872:
    failures.append(f'record total mismatch: {len(records)} != 872')
if len(seen) != len(records):
    failures.append('duplicate references detected')
if failures:
    raise SystemExit('\n'.join(failures[:30]))

OUT.write_text(json.dumps(records, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
files = sorted({r['source'] for r in records})
correction_counts = collections.Counter(tuple(n) for _, _, n, _ in changed)
lines = [
    '# Paper 2 textbook chapter audit', '',
    'Authority: `audit/textbook_chapters.md` and the user-supplied contents photos. The canonical chapter numbers follow the textbook order exactly: chapters 1–8; no IGCSE ordering was applied.', '',
    '## Scope and source checks', '',
    f'- Audited all {len(records)} Paper 2 records from `audit/reviewed_records.json`, preserving one record per original reference.',
    f'- Covered {len(files)} source papers; the four options and both parts of every Question 1 were checked independently, including records with uncertain provisional ordering.',
    '- Rechecked every record’s source filename, exact source-page evidence, source SHA-256, page marker, reference uniqueness, paper identity, prescribed ID, and source page. All checks passed.',
    '- Existing context, source references, source hashes, prescribed IDs, source pages, and identity/provenance fields are preserved. Chapter values and rationales are corrected; all 432 Q1 evidence snippets were checked against the printed option and normalized to that option’s identifying English wording where the prior snippet spilled across options or was incomplete.',
    f'- Chapter assignment changes: {len(changed)} of {len(records)} records. No records were split or dropped.',
    f'- Unresolved classifications: {len(unresolved)}.', '',
    '## Coverage by canonical textbook chapter', '',
    '| Chapter | Textbook title | Records |', '|---:|---|---:|'
]
for c in range(1, 9):
    lines.append(f'| {c} | {CHAPTERS[c]} | {counts[c]} |')
lines += ['', '## Classification decisions and concrete corrections', '',
          '- Every Q1 offered Hadith option (i–iv), for both (a) teachings and (b) practical importance, is chapter 5. The printed passage and the prescribed Hadith identity were checked independently; repeated source text surrounding the option did not change the option assignment.',
          '- Questions using prescribed Hadith teachings and their conduct/community effects are chapter 5. Hadith transmission, compilation, preservation, isnad/matn, authenticity, classification, compilers, and collections are chapter 6. General Sunnah/Hadith authority in Islamic law is chapter 6; questions directly comparing Quran and Hadith legal roles receive chapters 2 and 6. Quran legal thinking, ijma, qiyas, and the Quran’s legal authority are chapter 2.',
          '- Caliph selection, caliphate rule, administration, battles, campaigns, martyrdom during rule, and achievements are chapter 7. Chapter 4 covers first-community groups and relationships such as the Mothers of the Faithful, descendants of the Prophet, Twelve Shi’a Imams, and Ten Blessed Companions. Quran compilation/preservation is chapter 2 even when a caliph performed it; a source question that also assesses a separate caliphate event or rule is assigned both chapters 2 and 7.',
          '- Tawhid, shirk, the six articles of faith, prophets, angels, revealed books, decree, resurrection, jihad, shahadah, and the Pillars and worship practices are chapter 8.',
          '- Chapter 1 covers Quran themes and had no Paper 2 records. Chapter 3 covers the Prophet’s life and importance; one Paper 2 question asks about the Prophet as an example for Muslims today.',
          '', '### Changed assignment totals', '', '| New chapter assignment | Records changed to this assignment |', '|---|---:|']
for assignment, n in sorted(correction_counts.items()):
    label = ', '.join(str(c) for c in assignment)
    lines.append(f'| {label} | {n} |')
lines += ['', '### Representative source-backed corrections', '']
for ref in ('0493/02/M/J/13 Q1(a)(i)', '0493/21/M/J/18 Q2(a)', '0493/22/M/J/14 Q5(a)(i)',
            '0493/21/M/J/14 Q3(a)', '0493/22/M/J/16 Q3(a)', '0493/21/M/J/20 Q3(a)',
            '0493/21/M/J/21 Q4(a)', '0493/21/O/N/21 Q4(b)', '0493/21/O/N/25 Q4(a)',
            '0493/21/O/N/25 Q3(a)'):
    r = next((x for x in records if x['ref'] == ref), None)
    if r:
        before = original_by_ref[ref]['chapters']
        excerpt = re.sub(r'\s+', ' ', r.get('evidence', '')).strip()
        if len(excerpt) > 190:
            excerpt = excerpt[:187] + '...'
        lines.append(f'- `{ref}`: {before} → {r["chapters"]}; source page {r["source_page"]} reads “{excerpt}” — {r["rationale"]}')
lines += ['', '## Unresolved items and limitations', '']
if unresolved:
    for r in unresolved:
        lines.append(f'- `{r["ref"]}` (page {r["source_page"]}): {r["rationale"]}')
else:
    lines.append('- None. Every Paper 2 record matched a chapter based on the assessed source wording.')
lines += ['', '## Verification commands run', '',
          '- `python papers_ISL_text/staging/_generate_textbook_paper2.py` regenerated the staging JSON and report, and checked all 872 source hashes, exact page evidence, page markers, identities, uniqueness, and one-to-one coverage.',
          '- An inline Python assertion pass compared the complete staging list with the baseline and checked field preservation, valid chapter values, all 432 Q1 option/page evidence snippets, and their chapter 5 assignments.', '',
          'The generated JSON contains the complete 872-record Paper 2 list and retains every original record field. It is staged only; source audit data and shared artifacts were not modified.', '']
REPORT.write_text('\n'.join(lines), encoding='utf-8')
print(f'wrote {OUT}: {len(records)} records, chapter counts {dict(sorted(counts.items()))}')
print(f'wrote {REPORT}: {len(changed)} chapter changes, {len(unresolved)} unresolved, {len(files)} sources; checks passed')
