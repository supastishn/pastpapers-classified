const assert = require('node:assert/strict');
const { pathToFileURL } = require('node:url');
const path = require('node:path');
const { chromium } = require('playwright');

(async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
    page.setDefaultTimeout(60000);
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    const select = (label, value) => page.getByLabel(label, { exact: true }).selectOption(value);
    const checkOrder = async (keys, count) => {
      const result = await page.evaluate(keys => {
        const cards = [...document.querySelectorAll('article[data-year]')];
        const collator = new Intl.Collator('en', { numeric: true });
        const rows = cards.map(card => {
          const h = card.querySelector('h3');
          const ref = h.dataset.questionRef || h.textContent;
          return {
            chapter: +card.dataset.chapter, year: +card.dataset.year,
            paper: card.dataset.paper || ref.split('/')[1],
            question: +ref.match(/Q(\d+)/i)[1],
          };
        });
        const wrong = rows.findIndex((row, i) => {
          if (!i) return false;
          for (const key of keys) {
            const field = key.replace(/^-/, '');
            const diff = collator.compare(row[field], rows[i-1][field]);
            if (diff) return key.startsWith('-') ? diff > 0 : diff < 0;
          }
          return false;
        });
        return {
          count: cards.length,
          mismatch: wrong < 0 ? null : rows.slice(wrong - 1, wrong + 1),
          visible: cards.filter(card => !card.hidden).length,
        };
      }, keys);
      assert.equal(result.mismatch, null, JSON.stringify({keys, ...result}));
      assert.ok(result.visible > 0);
      if (count) assert.equal(result.count, count);
      return result;
    };

    for (const subject of ['', 'physics', 'chemistry']) {
      const file = path.resolve(__dirname, '../omars_studies', subject, 'index.html');
      await page.goto(pathToFileURL(file).href);
      const {count} = await checkOrder(['chapter', '-year']);
      await page.click('#sort-controls summary');
      await select('Sort priority 1', 'year');
      await checkOrder(['-year', 'chapter'], count);
      await select('Direction 1', 'asc');
      await select('Direction 2', 'desc');
      await select('Sort priority 3', 'question');
      const keys = ['year', '-chapter', 'question'];
      const sorted = await checkOrder(keys, count);
      if (subject === 'chemistry') {
        assert.equal(sorted.visible, 40);
        await page.locator('#mixed-questions > button').click();
        assert.equal((await checkOrder(keys, count)).visible, 80);
      }
      if (subject) {
        assert.ok(await page.evaluate(() => {
          const refs = [...new Set([...document.querySelectorAll('article')].map(c => c.dataset.search))];
          return refs.length === shortsCards.size && [...shortsCards.keys()].every((r,i) => r === refs[i]);
        }));
      }
      await page.reload();
      await checkOrder(keys, count);
      await page.click('#sort-controls summary');
      await select('Sort priority 1', 'chapter');
      await select('Sort priority 3', 'paper');
      await checkOrder(['-chapter', 'year', 'paper'], count);
      await page.click('#sort-controls button');
      await checkOrder(['chapter', '-year'], count);
      console.log(subject || 'ICT', count, 'entries passed');
    }
    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
