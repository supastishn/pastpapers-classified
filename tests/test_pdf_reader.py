import re
import subprocess
import unittest
from html.parser import HTMLParser
from pathlib import Path


ROOT = Path(__file__).parents[1]


def function_source(source, name):
    match = re.search(rf'function {name}\([^)]*\) \{{', source)
    if not match:
        raise AssertionError(f'Missing function: {name}')
    depth = 0
    for i in range(match.end() - 1, len(source)):
        if source[i] == '{':
            depth += 1
        elif source[i] == '}':
            depth -= 1
            if depth == 0:
                return source[match.start():i + 1]
    raise AssertionError(f'Unclosed function: {name}')


class ReaderTests(unittest.TestCase):
    def test_ict_uses_downloaded_source_and_preserves_physical_page(self):
        source = (ROOT / 'app.js').read_text()
        functions = '\n'.join(function_source(source, name) for name in
                              ('buildPaperUrls', 'buildChapterPdfUrl', 'buildSearchTerm'))
        script = r'''
const assert = require('node:assert/strict');
const PAPACAMBRIDGE_UPLOAD_BASE = 'https://archive.test/upload/';
const PAPACAMBRIDGE_DOWNLOAD_BASE = 'https://archive.test/download?files=';
const prefixQCheckbox = {checked:true};
const paperAliases = new Map(), physicsPaperSources = new Map();
const ictPaperSources = new Map([['0417/01/M/J/09', {pdf:'papers/0417_s09_qp_1.pdf'}]]);
''' + functions + r'''
const result = buildPaperUrls({subjectCode:'0417', paperCode:'01', sessionCode:'s',
  yearTwoDigit:'09', docType:'qp', questionNumber:'2'}, undefined, 3);
assert.equal(result.viewerPdfUrl, 'papers/0417_s09_qp_1.pdf#page=3');
const ms = buildPaperUrls({subjectCode:'0417', paperCode:'01', sessionCode:'s',
  yearTwoDigit:'09', docType:'qp', questionNumber:'2'}, 'ms');
assert.equal(ms.basePdfUrl, 'https://archive.test/upload/0417_s09_ms_01.pdf');
'''
        result = subprocess.run(['node', '-e', script], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_reader_is_a_native_dialog_for_focus_and_escape_behavior(self):
        class Tags(HTMLParser):
            def __init__(self):
                super().__init__()
                self.reader_tag = None

            def handle_starttag(self, tag, attrs):
                if dict(attrs).get('id') == 'pdfReader':
                    self.reader_tag = tag

        tags = Tags()
        tags.feed((ROOT / 'index.html').read_text())
        self.assertEqual(tags.reader_tag, 'dialog')

    def test_open_retains_exact_page_url_and_close_unloads_and_restores_focus(self):
        source = (ROOT / 'app.js').read_text()
        functions = '\n'.join(function_source(source, name) for name in ('openPdfReader', 'closePdfReader'))
        script = r'''
const assert = require('node:assert/strict');
class HTMLElement { constructor() {this.focused = 0;} focus() {this.focused++;} }
const trigger = new HTMLElement();
const cssClasses = new Set();
const document = {activeElement: trigger, body: {classList: {
  add: name => cssClasses.add(name), remove: name => cssClasses.delete(name)
}}};
const pdfReader = {open: false, showModal() {this.open = true;}, close() {this.open = false;}};
const pdfReaderFrame = {}, pdfReaderTitle = {}, pdfReaderOpenLink = {};
const closePdfReaderBtn = new HTMLElement();
let pdfReaderReturnFocus = null;
''' + functions + r'''
const url = 'papers/0417_s26_qp_12.pdf#page=7';
openPdfReader(url, '0417_s26_qp_12.pdf');
assert.equal(pdfReader.open, true);
assert.equal(pdfReaderFrame.src, url);
assert.equal(pdfReaderOpenLink.href, url);
assert.equal(pdfReaderTitle.textContent, '0417_s26_qp_12.pdf');
assert.equal(closePdfReaderBtn.focused, 1);
assert.equal(cssClasses.has('pdf-reader-open'), true);
closePdfReader();
assert.equal(pdfReader.open, false);
assert.equal(pdfReaderFrame.src, 'about:blank');
assert.equal(trigger.focused, 1);
assert.equal(cssClasses.has('pdf-reader-open'), false);
closePdfReader();
assert.equal(trigger.focused, 1);
'''
        result = subprocess.run(['node', '-e', script], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_classified_question_opens_its_csv_page_in_reader(self):
        source = (ROOT / 'app.js').read_text()
        function = function_source(source, 'openChapterQuestion')
        script = r'''
const assert = require('node:assert/strict');
let opened;
const paperInput = {};
function getSelectedDocType() {return 'qp';}
function parsePaperReference() {return {subjectCode:'0417'};}
function buildPaperUrls(parsed, doc, page) {
  assert.equal(page, 9);
  return {viewerPdfUrl:'papers/0417_s26_qp_12.pdf#page=9', filename:'paper.pdf'};
}
function renderPreview() {}
function saveHistoryItem() {}
function showStatus() {}
function openPdfReader(url) {opened = url;}
''' + function + r'''
openChapterQuestion({reference:'0417/12/M/J/26 Q5', page:9});
assert.equal(opened, 'papers/0417_s26_qp_12.pdf#page=9');
'''
        result = subprocess.run(['node', '-e', script], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
