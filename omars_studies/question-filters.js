const paperCodes = [...document.querySelectorAll('input[name="paper-code"]')];
const chapterBoxes = [...document.querySelectorAll('input[name="chapter"]')];

function selectedChapters() {
  if (ict) return chapter.value ? [chapter.value] : [];
  return chapterBoxes.filter(box => box.checked).map(box => box.value);
}

function setChapters(values) {
  if (ict) {
    chapter.value = values[0] || '';
    if (chapter.selectedIndex < 0) chapter.value = '';
  }
  for (const box of chapterBoxes) box.checked = values.includes(box.value);
}

function selectedPaper() {
  return paperCodes.find(radio => radio.checked)?.value || '';
}

function setPaper(code) {
  const radio = paperCodes.find(input => input.value === code) || paperCodes[0];
  if (radio) radio.checked = true;
}

const chapter = document.getElementById('chapter');
const year = document.getElementById('year');
const ict = document.getElementById('term');
const term = ict || document.getElementById('search');
const tagFilter = document.getElementById('tag');
const storageKey = `omar:filters:${location.pathname.replace(/index\.html$/, '')}`;
const data = window.studyTags;
if (data) {
  for (const [id, label] of Object.entries(data.labels)) {
    tagFilter.add(new Option(label, id));
  }
} else if (!ict) {
  tagFilter.disabled = true;
  tagFilter.options[0].textContent = 'Tags unavailable';
}

function cardTags(card) {
  if (!data) return (card.dataset.tags || '').split(' ').filter(Boolean);
  const tags = data.tags[card.querySelector('h3').textContent.trim()] || [];
  return tags;
}

function renderTags(card, tags) {
  if (!data || !tags.length || card.querySelector('.question-tags')) return;
  const row = document.createElement('p');
  row.className = 'question-tags';
  row.setAttribute('aria-label', 'Question tags');
  for (const id of tags) {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'question-tag';
    button.dataset.tag = id;
    button.textContent = data.labels[id];
    button.title = data.help[id];
    button.setAttribute('aria-label', `Filter by ${data.labels[id]}`);
    row.append(button);
  }
  card.prepend(row);
}

const sections = Array.from(document.querySelectorAll('section[data-chapter]'));
const chapterGroups = sections.map(section => ({
  section,
  original: Array.from(section.querySelectorAll('article'), card => {
    const ref = card.querySelector('h3').textContent.trim();
    card.dataset.chapter = section.dataset.chapter;
    return {
      card, ref, tags: cardTags(card),
      search: card.dataset.search ?? card.textContent.toLowerCase(),
      chapter: Number(section.dataset.chapter),
      year: Number(card.dataset.year),
      paper: card.dataset.paper || ref.split('/')[1],
      question: Number(ref.match(/Q(\d+)/i)?.[1] || 0),
    };
  }),
}));
const allCards = chapterGroups.flatMap(group => group.original);
const questionCount = allCards.length;
const mixedSection = document.createElement('section');
mixedSection.id = 'mixed-questions';
mixedSection.setAttribute('aria-label', 'Sorted questions');
mixedSection.hidden = true;
sections.at(-1).after(mixedSection);
const mixedGroup = {section: mixedSection, cards: []};
let groups = chapterGroups;

if (sections[0].dataset.batch) {
  mixedSection.dataset.batch = sections[0].dataset.batch;
  mixedSection.innerHTML = '<p class="count"></p>';
}
for (const group of [...chapterGroups, mixedGroup]) {
  if (!group.section.dataset.batch) continue;
  group.batch = Number(group.section.dataset.batch);
  group.more = document.createElement('button');
  group.more.type = 'button';
  group.more.addEventListener('click', () => {
    group.limit += group.batch;
    filterQuestions(true);
  });
  group.section.append(group.more);
}

const sortFields = {chapter: 'Chapter', year: 'Year', paper: 'Paper', question: 'Question no.'};
const defaultSort = [{key: 'chapter', dir: 'asc'}, {key: 'year', dir: 'desc'}, {key: '', dir: 'asc'}];
const natural = new Intl.Collator('en', {numeric: true});
let sortOrder = defaultSort;
let appliedSort = '';

function sortQuestions() {
  const signature = JSON.stringify(sortOrder);
  if (signature === appliedSort) return;
  const keys = sortOrder.filter(rule => rule.key);
  function compare(a, b) {
    for (const {key, dir} of keys) {
      const diff = key === 'paper' ? natural.compare(a.paper, b.paper) : a[key] - b[key];
      if (diff) return dir === 'asc' ? diff : -diff;
    }
    return 0;
  }
  const grouped = keys[0].key === 'chapter';
  mixedSection.hidden = grouped;
  groups = grouped ? chapterGroups.slice() : [mixedGroup];
  if (grouped) {
    if (keys[0].dir === 'desc') groups.reverse();
    for (const group of groups) mixedSection.before(group.section);
    mixedGroup.cards = [];
  } else {
    for (const section of sections) section.hidden = true;
  }
  // Always start from source order so ties never depend on earlier sort choices.
  for (const group of groups) {
    const source = grouped ? group.original : allCards;
    group.cards = source.slice().sort(compare);
    const fragment = document.createDocumentFragment();
    for (const {card} of group.cards) fragment.append(card);
    group.section.insertBefore(fragment, group.more || null);
  }
  appliedSort = signature;
}

const sortPanel = document.createElement('details');
sortPanel.id = 'sort-controls';
sortPanel.innerHTML = '<summary></summary><div class="sort-rows"></div><button type="button">Reset order</button>';
document.querySelector('.filters').after(sortPanel);
const sortStyle = document.createElement('style');
sortStyle.textContent = `
  #sort-controls {margin:.8rem 0;font-size:.92rem}
  #sort-controls summary {cursor:pointer;font-weight:650;padding:.4rem 0}
  .sort-rows {display:grid;gap:.5rem;margin:.5rem 0 .75rem;max-width:26rem}
  .sort-rows div {display:grid;grid-template-columns:auto 1fr 1fr;align-items:center;gap:.5rem}
  .sort-rows select {width:100%;min-width:0;padding:.55rem .3rem}
  ${ict ? '#mixed-questions' : '#mixed-questions.ict'} article[data-chapter]::before {content:"Chapter " attr(data-chapter);font-weight:650;font-size:.85rem}
  @media print {#sort-controls {display:none}}
`;
document.head.append(sortStyle);
const sortRows = defaultSort.map((_, index) => {
  const row = document.createElement('div');
  const rank = index + 1;
  row.innerHTML = `<span>${rank}.</span><select aria-label="Sort priority ${rank}"></select>
    <select aria-label="Direction ${rank}"><option value="asc">↑ Ascending</option><option value="desc">↓ Descending</option></select>`;
  const [field, direction] = row.querySelectorAll('select');
  if (index) field.add(new Option('None', ''));
  for (const [key, label] of Object.entries(sortFields)) field.add(new Option(label, key));
  field.addEventListener('change', () => {
    const next = sortOrder.slice();
    const other = next.findIndex(rule => rule.key === field.value);
    if (field.value && other !== -1) {
      // Swap priorities, keeping each field's direction with it.
      [next[index], next[other]] = [next[other], next[index]];
    } else {
      next[index] = {key: field.value, dir: field.value === 'year' ? 'desc' : 'asc'};
    }
    setSort(next);
    saveFilters();
  });
  direction.addEventListener('change', () => {
    const next = sortOrder.slice();
    next[index] = {key: field.value, dir: direction.value};
    setSort(next);
    saveFilters();
  });
  sortPanel.querySelector('.sort-rows').append(row);
  return {field, direction};
});
sortPanel.querySelector('button').addEventListener('click', () => {
  setSort(defaultSort);
  saveFilters();
});

function setSort(order) {
  const active = Array.isArray(order) ? order.filter(rule => rule?.key) : [];
  if (!active.length || active.length > sortRows.length ||
      new Set(active.map(rule => rule.key)).size !== active.length ||
      active.some(rule => !Object.hasOwn(sortFields, rule.key) || !['asc', 'desc'].includes(rule.dir))) {
    return setSort(defaultSort);
  }
  sortOrder = sortRows.map(({field, direction}, i) => {
    const rule = active[i] || {key: '', dir: 'asc'};
    field.value = rule.key;
    field.disabled = i > active.length;
    direction.value = rule.dir;
    direction.disabled = !rule.key;
    return rule;
  });
  sortPanel.querySelector('summary').textContent = 'Sort by ' + active.map(({key, dir}) =>
    sortFields[key] + (dir === 'asc' ? ' ↑' : ' ↓')).join('  ·  ');
  sortQuestions();
}

function updateTagOptions() {
  if (!ict) return;
  for (const option of tagFilter.querySelectorAll('option[data-chapter]')) {
    option.disabled = Boolean(chapter.value && option.dataset.chapter !== chapter.value);
    option.hidden = option.disabled;
  }
  for (const group of tagFilter.querySelectorAll('optgroup')) {
    group.disabled = Boolean(chapter.value && group.dataset.chapter !== chapter.value);
    group.hidden = group.disabled;
  }
  if (tagFilter.selectedOptions[0]?.disabled) tagFilter.value = '';
  tagFilter.disabled = chapter.value === '3';
  document.getElementById('tag-help').textContent = tagFilter.disabled
    ? 'Chapter 3 has no tags. Use year or search to filter its questions.'
    : 'DDE means direct data entry. Click a question’s tag to filter.';
}

// Keep all matching cards available to Shorts, including later batches.
const shortsButton = document.getElementById('shorts-open');
const shortsCards = new Map();
const progressFilter = document.getElementById('progress');
const progressKey = 'omarsStudies.completedQuestions.v1';
let solved = new Set();
function readProgress() {
  try { solved = new Set(JSON.parse(localStorage.getItem(progressKey) || '[]')); }
  catch { /* Keep in-memory progress when storage is unavailable. */ }
}
function isSolved(card) {
  return solved.has(card.querySelector('h3').textContent.trim());
}
function paintProgress(card) {
  const value = isSolved(card);
  card.classList.toggle('is-completed', value);
  const button = card.querySelector('.question-done-button');
  button.textContent = value ? '✓ Solved' : '○ Unsolved';
  button.setAttribute('aria-pressed', value);
  button.title = value ? 'Mark unsolved' : 'Mark solved';
}
function refreshProgress() {
  document.querySelectorAll('article .question-done-button').forEach(b => paintProgress(b.closest('article')));
  if (progressFilter.value) filterQuestions(true);
  document.dispatchEvent(new Event('progresschange'));
}
function toggleSolved(card) {
  readProgress();
  const ref = card.querySelector('h3').textContent.trim();
  if (solved.has(ref)) solved.delete(ref);
  else solved.add(ref);
  try { localStorage.setItem(progressKey, JSON.stringify([...solved])); }
  catch { /* Keep in-memory progress. */ }
  refreshProgress();
}
if (progressFilter) {
  readProgress();
  progressFilter.addEventListener('change', saveFilters);
  window.addEventListener('storage', e => {
    if (e.key === progressKey || e.key === null) {
      readProgress();
      refreshProgress();
    }
  });
}

function filterQuestions(keepLimits = false) {
  const query = term.value.trim().toLowerCase();
  const chapters = selectedChapters();
  const paper = selectedPaper();
  if (!ict) {
    chapter.querySelector('summary').textContent = chapters.length ? 'Chapters ' + chapters.join(', ') : 'All chapters';
  }
  shortsCards.clear();
  let total = 0;
  for (const group of groups) {
    const {section, cards, batch, more} = group;
    if (keepLimits !== true) group.limit = batch || Infinity;
    let shown = 0;
    for (const {card, search, tags, ref} of cards) {
      const matches = (!chapters.length || chapters.includes(card.dataset.chapter))
        && (!paper || card.dataset.paperCode === paper)
        && (!year.value || card.dataset.year === year.value)
        && (!tagFilter.value || tags.includes(tagFilter.value))
        && (!progressFilter?.value || solved.has(ref) === (progressFilter.value === 'solved'))
        && (!query || search.includes(query));
      const visible = matches && shown < group.limit;
      if (card.hidden === visible) card.hidden = !visible;
      if (!visible && card.querySelector(".inline-pdf-toggle")) card.querySelectorAll('.inline-pdf-toggle[open]').forEach(details => { details.open = false; });
      if (matches) {
        if (shortsButton && !shortsCards.has(search)) shortsCards.set(search, card);
        shown++;
        if (!visible) continue;
        renderTags(card, tags);
        const number = card.querySelector('.question-number');
        if (number) number.textContent = `${total + shown}. `;
      }
    }
    section.hidden = shown === 0;
    if (more) {
      more.hidden = shown <= group.limit;
      more.textContent = 'Show more (' + (shown - group.limit) + ' remaining)';
      section.querySelector('.count').textContent = Math.min(group.limit, shown) + ' of ' + shown + ' matching entries';
    }
    total += shown;
  }
  if (shortsButton) shortsButton.disabled = !shortsCards.size;
  document.getElementById('total').textContent = `${total} of ${questionCount} question entries`;
  const empty = document.getElementById('empty');
  if (empty) empty.hidden = total !== 0;
}

function saveFilters() {
  try {
    localStorage.setItem(storageKey, JSON.stringify({paperCode: selectedPaper(), chapters: selectedChapters(), tag: tagFilter.value, progress: progressFilter?.value, sortOrder}));
  } catch { /* Filtering still works when browser storage is blocked. */ }
  filterQuestions();
}

function restoreFilters() {
  let saved;
  try {
    saved = JSON.parse(localStorage.getItem(storageKey));
  } catch { /* Use the current controls instead. */ }
  setSort(saved?.sortOrder || sortOrder);
  if (saved) {
    if (progressFilter) progressFilter.value = saved.progress || '';
    setPaper(saved.paperCode);
    setChapters(Array.isArray(saved.chapters) ? saved.chapters : [saved.chapter]);
    tagFilter.value = saved.tag || '';
    if (tagFilter.selectedIndex < 0) tagFilter.value = '';
  }
  updateTagOptions();
  filterQuestions();
}

for (const radio of paperCodes) radio.addEventListener('change', saveFilters);
if (chapterBoxes.length) {
  document.getElementById('all-chapters').addEventListener('click', () => {
    setChapters([]);
    saveFilters();
  });
  document.addEventListener('click', event => {
    if (!chapter.contains(event.target)) chapter.open = false;
  });
  chapter.addEventListener('keydown', event => {
    if (event.key === 'Escape') {
      chapter.open = false;
      chapter.querySelector('summary').focus();
    }
  });
}
chapter.addEventListener('change', () => { updateTagOptions(); saveFilters(); });
year.addEventListener('change', filterQuestions);
tagFilter.addEventListener('change', saveFilters);
term.addEventListener('input', filterQuestions);
document.addEventListener('click', event => {
  const button = event.target.closest('.question-tag');
  if (!button) return;
  if (ict) chapter.value = button.closest('article').dataset.chapter;
  updateTagOptions();
  tagFilter.value = button.dataset.tag;
  saveFilters();
  tagFilter.focus({ preventScroll: true });
  document.querySelector('article:not([hidden])')?.scrollIntoView({ block: 'center' });
});
document.getElementById('reset').addEventListener('click', () => {
  setPaper('');
  if (progressFilter) progressFilter.value = '';
  setChapters([]);
  year.value = ''; 
  term.value = '';
  tagFilter.value = '';
  updateTagOptions();
  saveFilters();
});
restoreFilters();
// History navigation can restore form values after pageshow without a change event.
window.addEventListener('pageshow', () => setTimeout(restoreFilters, 0));
