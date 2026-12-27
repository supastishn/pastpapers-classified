const assert = require('node:assert/strict');
const { pathToFileURL } = require('node:url');
const path = require('node:path');
const { chromium } = require('playwright');

(async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage(process.env.MOBILE ? { viewport: {width: 390, height: 844}, hasTouch: true, isMobile: true } : {});
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    const snapshot = () => page.evaluate(() => ({
      chapter: document.querySelector('#chapter').value ??
        [...document.querySelectorAll('#chapter input:checked')].map(box => box.value).join(','),
      tag: document.querySelector('#tag').value,
      count: document.querySelector('#total').textContent,
      refs: [...document.querySelectorAll('article:not([hidden]) h3')].map(h => h.textContent),
    }));
    for (const subject of ['chemistry', 'physics', '']) {
      const file = path.resolve(__dirname, '../omars_studies', subject, 'index.html');
      await page.goto(pathToFileURL(file).href);
      const initial = await snapshot();
      assert.equal(initial.chapter, '');
      assert.equal(initial.tag, '');
      const tick = async value => {
        if (!await page.locator('#chapter').evaluate(el => el.open)) await page.click('#chapter summary');
        await page.check(`#chapter input[value="${value}"]`);
      };
      if (subject) {
        await tick('1');
        await tick('3');
        const multi = await snapshot();
        assert.equal(multi.chapter, '1,3');
        assert.deepEqual(await page.locator('section[data-chapter]:not([hidden])').evaluateAll(
          sections => sections.map(section => section.dataset.chapter)), ['1', '3']);
        await page.reload();
        assert.deepEqual(await snapshot(), multi);
        await page.click('#chapter summary');
        await page.click('#all-chapters');
        await page.click('#chapter summary');
        assert.deepEqual(await snapshot(), initial);
      }
      if (subject === 'chemistry') {
        await page.locator('section > button').first().evaluate(b => b.click());
        assert.ok((await snapshot()).refs.length > initial.refs.length);
        const parent = '0620/62/M/J/24 Q2';
        await page.fill('#search', parent);
        assert.equal(new Set((await snapshot()).refs).size, 9);
        for (const [skill, part] of [['readings', '(a)'], ['calculation', '(g)']]) {
          await page.selectOption('#tag', skill);
          assert.deepEqual([...new Set((await snapshot()).refs)], [parent + part]);
        }
        await page.locator('#reset').evaluate(b => b.click());
        assert.deepEqual(await snapshot(), initial);
      }
      if (subject === 'physics') {
        for (const code of ['4420', '4PH0', '4PH1']) {
          await page.locator('.codes label', {hasText: code}).click();
          const expected = initial.refs.filter(ref => ref.startsWith(code + '/'));
          assert.ok(expected.length);
          assert.deepEqual((await snapshot()).refs, expected);
          await page.selectOption('#tag', 'experiment');
          const sample = await page.locator('article:not([hidden])').first().evaluate(card => ({
            chapter: card.closest('section').dataset.chapter,
            year: card.dataset.year,
            ref: card.querySelector('h3').textContent,
          }));
          await tick(sample.chapter);
          await page.click('#chapter summary');
          await page.selectOption('#year', sample.year);
          await page.fill('#search', sample.ref);
          assert.deepEqual([...new Set((await snapshot()).refs)], [sample.ref]);
          await page.locator('#reset').evaluate(b => b.click());
          assert.deepEqual(await snapshot(), initial);
        }
      }
      const chapter = await page.evaluate(() => {
        const button = document.querySelector('.question-tag');
        return (button || document.querySelector('article')).closest('section').dataset.chapter;
      });
      if (subject) {
        await tick(chapter);
        await page.click('#chapter summary');
      } else await page.selectOption('#chapter', chapter);
      if (subject) {
        const mismatch = await page.evaluate(() => [...document.querySelectorAll('article:not([hidden])')].some(card => {
          const expected = window.studyTags.tags[card.querySelector('h3').textContent.trim()] || [];
          const buttons = [...card.querySelectorAll('.question-tag')];
          return expected.length !== buttons.length || buttons.some((b, i) =>
            b.dataset.tag !== expected[i] || b.textContent !== window.studyTags.labels[expected[i]]);
        }));
        assert.equal(mismatch, false);
        await page.locator('article:not([hidden]) .question-tag').first().evaluate(b => b.click());
      }
      const filtered = await snapshot();
      assert.equal(filtered.chapter, chapter);
      if (subject) assert.ok(filtered.tag);
      assert.ok(filtered.refs.length > 0 && filtered.refs.length < initial.refs.length);
      await page.reload();
      assert.deepEqual(await snapshot(), filtered);
      await page.locator('#reset').evaluate(b => b.click());
      await page.reload();
      assert.deepEqual(await snapshot(), initial);
      console.log(subject || 'ICT', initial.refs.length, '→', filtered.refs.length, '→ reset');
    }
    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
