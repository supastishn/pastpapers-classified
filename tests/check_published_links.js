// Run from the repository root after publishing the chapter CSVs.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const text = path => fs.readFileSync(path, 'utf8');
const data = path => JSON.parse(text(path));
const source = text('app.js');
const viewer = {
  PAPACAMBRIDGE_UPLOAD_BASE: 'https://archive.test/', PAPACAMBRIDGE_DOWNLOAD_BASE: '',
  prefixQCheckbox: {checked: true},
  paperAliases: new Map(Object.entries({...data('papers_CHEM_text/paper_aliases.json'), ...data('page_pdf_aliases.json')})),
  ictPaperSources: new Map(Object.entries(data('papers_ICT_text/paper_sources.json'))),
  physicsPaperSources: new Map(),
};
vm.runInNewContext(source.slice(source.indexOf('function mapSessionToken'), source.indexOf('function showStatus')), viewer);
for (const [key, value] of Object.entries(data('papers_PHYS_text/paper_sources.json'))) {
  viewer.physicsPaperSources.set(viewer.parsePaperReference(key, 'qp')?.normalizedReference || key, value);
}
let count = 0;
const errors = [];
for (const chapter of data('page_csv_manifest.json').chapters) {
  const rows = viewer.validateChapterCsv(text(chapter.csv), viewer.parseChapterText(text(chapter.chapter)));
  assert.equal(rows.length, chapter.rows.length);
  for (const [index, row] of rows.entries()) {
    count++;
    const parsed = viewer.parsePaperReference(row.reference, 'qp');
    if (parsed.error) { errors.push(row.reference); continue; }
    const url = viewer.buildPaperUrls(parsed, undefined, row.page).viewerPdfUrl;
    const reviewed = chapter.rows[index];
    const fragment = reviewed.page ? `#page=${reviewed.page}` : `#search=Q${parsed.questionNumber}`;
    if (!url.endsWith('/' + reviewed.source_pdf.split('/').pop() + fragment)) errors.push([row.reference, url, reviewed.source_pdf]);
    assert.ok(!viewer.buildPaperUrls(parsed, 'ms', row.page).viewerPdfUrl.includes('#page='));
  }
}
assert.ok(count > 0);
console.log(`${count} chapter links checked, ${errors.length} mismatches`);
assert.deepEqual(errors.slice(0, 5), []);
