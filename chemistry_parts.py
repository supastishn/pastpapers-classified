"""Split reviewed Chemistry references using the layout-preserving PDF text."""
from collections import defaultdict
import re

from chemistry_chapters import choose

NUMBER = re.compile(r'^([1-9])\s+(?=[A-Za-z(])')
PART = re.compile(r'^\(([a-mv]|ii|iii|iv|vi|vii|viii|ix|xi|xii)\)\s*')
ROMAN = 'i ii iii iv v vi vii viii ix x xi xii'.split()


def extract(text, pages, contexts=None):
    starts = {}
    lines = []
    for page, body in enumerate(text.split('\f'), 1):
        # Bundled variants share a PDF. A later cover starts a different paper.
        if page > max(pages.values()) and re.search(r'(?m)^\s*CHEMISTRY\s+0620/\d+\s*$', body):
            break
        for line in body.split('\n'):
            line = line.replace('\x07', '').replace('(Ii)', '(ii)').strip()
            match = NUMBER.match(line)
            if match:
                n = match[1]
                if n in pages and (pages[n] == page or pages[n]-1 == page and page >= 2) and (n not in starts or lines[starts[n]][0] < page):
                    starts[n] = len(lines)
                    line = line[match.end():]
            lines.append((page, line))
    offsets = {n: starts.get(n, next(i for i, pair in enumerate(lines) if pair[0] == page))
               for n, page in pages.items()}
    result = {}
    for n, page in sorted(pages.items()):
        start = offsets[n]
        end = min((i for i in offsets.values() if i > start), default=len(lines))
        roman = 0
        parts = {}
        letter = ''
        key = n
        parts[key] = [page, []]
        for pos, (p, line) in enumerate(lines[start:end], start):
            while match := PART.match(line):
                label = match[1]
                if label == chr(97 if not letter else ord(letter)+1) and not (
                        letter == 'h' and label == 'i' and next((l.startswith('(ii)') for _, l in lines[pos+1:end] if PART.match(l)), False) and not line[match.end():].startswith('(i)')):
                    roman = 0
                    letter = label
                    key = n + '(' + label + ')'
                elif roman < len(ROMAN) and label == ROMAN[roman]:
                    roman += 1
                    key = n + ('('+letter+')' if letter else '') + '(' + label + ')'
                else:
                    break
                parts[key] = [p, []]
                line = line[match.end():]
            parts[key][1].append(line)
        for k, (p, body) in parts.items():
            if not any(other != k and other.startswith(k) for other in parts):
                if contexts is not None:
                    contexts[k] = ' '.join(' '.join(lines) for prefix, (_, lines) in reversed(parts.items())
                                           if k != prefix and k.startswith(prefix))
                result[k] = (p, ' '.join(' '.join(body).split()))
    return result


SKILLS = {
    'calculation': r'\bcalculat(e|ion)\b|work out|(?:deduce|determine|find) the (?:mass|volume|number|amount|rate|concentration|percentage|time)',
    'graph': r'\bgraph[s]?\b|\bplot\b|best fit|anomalous point|inaccurate (?:point|result)|on the grid',
    'readings': r'\breadings?\b|(?:complete|record|enter|fill in|measure).{0,100}\btable\b|record the (?:time|temperature|volume|mass|height|results)',
    'explanation': r'\b(?:why|explain|explanation|compare|predict|justify|conclude|conclusion|reasons?|differences?|similarities|relationship|trend)\b',
    'error': r'\b(?:mistakes?|errors?|faults?)\b(?![^.]{0,60} (?:is|are) corrected)|incorrectly|wrong with',
    'improvement': r'\bimprov\w*|more accurate|more reliable|increase the accuracy|reduce (?:the )?(?:error|uncertainty)',
    'plan': r'\b(?:plan|design|devise|describe) (?:an? |the )?(?:experiment |experiment\.|investigation|procedure ).{0,20}(?:to |that |which |how )|\bplan (?:an? |the )?(?:experiment|investigation|method)',
    'observations': r'\b(?:observations?|observed|colours?|colour changes?|what (?:would|will|do) you see)\b',
    'identification': r'\bidentify\b|(?:name|give the name of|what is).{0,40}\b(?:gas|solid|liquid|substance|compound|element|ion|metal|solution|reaction|acid|salt|alkane|alkene|polymer)\b',
    'diagram': r'\bdraw\b(?![^.]{0,40}(?:graph|line of best fit|curve|conclusion|circle))|\blabel\b|(?:complete|add to|on) (?:the )?diagram',
    'method': r'(?:describe|explain|suggest|state|outline) (?:a |an |the |one |two )?(?:how|method|test|procedure|steps?|way)|how (?:can|could|would) you',
    'equation': r'(?:write|complete|give|balance|construct|deduce|state).{0,65}\bequations?\b',
    'formula': r'(?:write|complete|give|draw|deduce|state|what is).{0,50}\bformula(?:e|s)?\b(?! mass)',
    'definition': r'meaning of|meant by|\bdefine\b|definition of',
}


# Match the object of the question. "Name the gas in apparatus A" and
# "identify an error in the apparatus" both ask for something else.
EQUIPMENT = (
    r'(?:(?:the|an?|each|another|of|suitable|two|other|more accurate|necessary|these) )*'
    r'(?:(?:items?|pieces?|parts?|set) of (?:the )?)?(?:laboratory )?'
    r'(?:apparatus|equipment|instruments?)\b'
)
NAME_EQUIPMENT = re.compile(
    r'\b(?:name|identify|what|(?<!in )which|state|suggest|complete the (?:empty )?box(?:es)? to (?:label|show)) '
    + EQUIPMENT
    + r'|\bwhat (?:is|(?:could|should) be) used to (?:transfer|add|put)\b'
)


# A symbol equation must balance even when the instruction only says "write".
BALANCING = re.compile(
    r"\b(?:write|complete|give|balance|construct|deduce|include|suggest|change into|convert into) "
    r"(?:(?:the|a|an|one|two|following|different|overall|balanced|chemical|symbol|ionic|"
    r"and balance|at least|in your description) )*(?:half-)?equations?\b"
    r"|(?:\binto|\band|●+|\breagent|\bgiving) (?:the |an? |one )?"
    r"(?:(?:balanced|chemical|symbol|ionic|reaction) )*(?:half-)?equations?\b"
    r"|(?:\breagent \.{3,} |\bionic (?:half-)?)equation \.{3,}"
    r"|\bequations for all the reactions\b"
)


def requires_balancing(body):
    body = re.split(r'\[total', body, maxsplit=1, flags=re.I)[0]
    prompt = ' '.join(body.lower().replace('‑', '-').replace('do not write in this margin', '').split())
    for match in BALANCING.finditer(prompt):
        if match[0].startswith('and the ') and 'use your answer' in prompt[:match.start()]:
            continue
        tail = prompt[match.end():]
        if re.match(r' for r\s*f\b|[^.]{0,100}by (?:adding|inserting) [^.]{0,35}state symbols?', tail):
            continue
        return True
    return False


def classify(body):
    prompt = re.split(r'\[total|permission to reproduce|notes for use in qualitative|periodic table of the elements', body.lower())[0]
    prompt = re.sub(r'\.{3,}|do not write in this margin', ' ', prompt)
    tags = {tag for tag, pattern in SKILLS.items() if re.search(pattern, prompt)}
    if NAME_EQUIPMENT.search(prompt):
        tags.add('apparatus')
    if 'apparatus' in tags or ('apparatus' in prompt and 'error' in tags and
                               re.search(r'\bidentify (?:the )?(?:one|two|an?) (?:errors?|mistakes?)\b', prompt)):
        tags.discard('identification')
    if 'improvement' in tags:
        tags.add('error')
    return sorted(tags or {'short'})


def expand(rows, source_root, reviewed, chapter_reviews):
    """Publish each written part once, using reviewed chapters and its own task."""
    from pathlib import Path
    papers = defaultdict(list)
    output = []
    tags = {}
    tables = set()
    for row in rows:
        # Some papers award marks for a results table before the lettered parts.
        if row['question'].endswith(' (table)'):
            if row['question'] not in tables:
                output.append(dict(row, chapter=12))
                tables.add(row['question'])
                tags[row['question']] = reviewed[row['question']]
        elif row['paper'] == 2:
            output.append(row)
        else:
            papers[row['question'].split(' Q')[0]].append(row)
    for code, group in sorted(papers.items()):
        pages = {}
        chapters = defaultdict(set)
        for row in group:
            label = row['question'].split(' Q')[1]
            n = label[0]
            pages[n] = min(pages.get(n, 999), int(row['page']))
            chapters[label].add(row['chapter'])
        source = source_root / 'audit/sources' / (Path(group[0]['pdf']).stem + '.txt')
        contexts = {}
        parts = extract(source.read_text(), pages, contexts)
        for label in chapters:
            if not any(part.startswith(label) for part in parts):
                raise ValueError(f'Missing {code} Q{label}')
        for part, (page, body) in parts.items():
            ref = f'{code} Q{part}'
            parent = max((key for key in chapters if part.startswith(key)), key=len, default=None)
            if parent is None:
                continue
            tags[ref] = reviewed.get(ref) or classify(body)
            if requires_balancing(body):
                tags[ref] = sorted((set(tags[ref]) - {'short'}) | {'equation', 'balancing'})
            chapter = chapter_reviews.get(ref)
            if chapter is None:
                chapter = choose(body, contexts[part], chapters[parent], group[0]['paper'], set(tags[ref]))
            if chapter not in range(1, 13):
                raise ValueError(f'Chapter review required for {ref}')
            output.append(dict(group[0], question=ref, page=page, chapter=chapter))
    stale = chapter_reviews.keys() - tags.keys()
    if stale:
        raise ValueError(f'Unknown reviewed Chemistry parts: {sorted(stale)}')
    return output, tags
