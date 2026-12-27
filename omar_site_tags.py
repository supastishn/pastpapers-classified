"""Publish JSON as a classic script so file:// pages need no fetch or server."""
import json
import re


def question_key(reference):
    return re.match(r'.+ Q[0-9]+', reference)[0]


def question_starts(rows, starts=None):
    """Include the original classification pages before splitting into subparts."""
    starts = dict(starts or {})
    for row in rows:
        key = question_key(row['question'])
        page = int(row['page'])
        starts[key] = min(page, starts.get(key, page))
    return starts


def publish_tags(directory, labels, help_text, assignments):
    data = {'labels': labels, 'help': help_text, 'tags': assignments}
    (directory / 'study-tags.js').write_text(
        'window.studyTags = ' + json.dumps(data, indent=2) + ';\n', encoding='utf-8')


def chapter_picker(topics):
    from html import escape
    choices = ''.join(
        f'<label><input type="checkbox" name="chapter" value="{n}">{n}. {escape(title)}</label>'
        for n, title in topics.items()
    )
    return ('<details id="chapter"><summary>All chapters</summary>'
            '<div class="choices" role="group" aria-label="Chapters">'
            '<button type="button" id="all-chapters">All chapters</button>'
            f'{choices}</div></details>')


FILTER_STYLE = """
#chapter{position:relative;max-width:100%}
#chapter summary,.codes label{cursor:pointer;background:white;border:1px solid #aeb69f;border-radius:8px;padding:.55rem;font-weight:600}
.choices{position:absolute;top:100%;left:0;z-index:3;width:min(25rem,calc(100vw - 2rem));max-height:55vh;overflow:auto;background:white;border:1px solid #aeb69f;padding:.5rem;border-radius:8px;box-shadow:0 5px 15px #0002}
.choices label{display:flex;align-items:center;gap:.6rem;padding:.55rem;cursor:pointer}
.choices label:hover{background:#edf5ff}
.filters input[type=checkbox]{min-width:0;flex:none;width:1.15rem;height:1.15rem;accent-color:#12627a}
.codes{display:flex;flex-wrap:wrap;gap:.4rem;width:100%}
.codes label{position:relative;flex:0 1 auto}
.codes input{position:absolute;opacity:0;min-width:0;width:1px;height:1px}
.codes label:has(:checked){background:#12627a;color:white}
.codes label:focus-within{outline:2px solid #12627a;outline-offset:2px}
"""
