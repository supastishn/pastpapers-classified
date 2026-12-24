// Run with Node and Playwright available: node tests/check_omar_loading.cjs
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const http = require('node:http');
const path = require('node:path');
const { chromium } = require('playwright');

const root = path.resolve(__dirname, '..');
const types = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css' };
const server = http.createServer(async (request, response) => {
  try {
    const pathname = decodeURIComponent(new URL(request.url, 'http://localhost').pathname);
    const filename = path.resolve(root, `.${pathname.endsWith('/') ? `${pathname}index.html` : pathname}`);
    if (!filename.startsWith(`${root}${path.sep}`)) throw new Error('Invalid path');
    const body = await fs.readFile(filename);
    response.writeHead(200, { 'Content-Type': types[path.extname(filename)] || 'application/octet-stream' });
    response.end(body);
  } catch {
    response.writeHead(404);
    response.end();
  }
});

(async () => {
  const dataset = JSON.parse(await fs.readFile(path.join(root, 'omars_studies/paper1/pdf_exhaustive_verification.json'), 'utf8'));
  const expectedTotal = dataset.chapter_1_to_4_displayed_rows;
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  let browser;
  try {
    browser = await chromium.launch({
      ...(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {}),
      args: ['--no-sandbox', '--disable-dev-shm-usage'],
    });
    for (const mobile of [false, true]) {
      const context = await browser.newContext({
        viewport: mobile ? { width: 390, height: 844 } : { width: 1440, height: 900 },
        isMobile: mobile,
        hasTouch: mobile,
      });
      const page = await context.newPage();
      page.setDefaultTimeout(10000);
      const errors = [];
      const pdfRequests = [];
      page.on('pageerror', error => errors.push(error.message));
      await page.route('**/*.pdf', route => {
        pdfRequests.push(route.request().url());
        return route.fulfill({ contentType: 'text/html', body: '<p>PDF preview fixture</p>' });
      });
      const started = Date.now();
      await page.goto(`http://127.0.0.1:${server.address().port}/omars_studies/`, { waitUntil: 'load', timeout: 15000 });
      assert.equal(await page.evaluate(() => document.readyState), 'complete');
      assert.equal(await page.locator('article[data-year]').count(), expectedTotal);
      assert.equal(await page.locator('iframe').count(), 0);
      assert.equal(await page.locator('.pdf-frame-template').count(), expectedTotal * 2);
      assert.equal(pdfRequests.length, 0);
      const initialControls = await page.locator('.ai-answer-box').count();
      assert(initialControls > 0 && initialControls < 100, `Expected lazy controls, got ${initialControls}`);
      console.log(`${mobile ? 'Mobile' : 'Desktop'}: load completed in ${Date.now() - started}ms, zero live iframes or PDF requests.`);

      const preview = page.locator('.inline-pdf-toggle').first();
      await preview.locator('summary').click();
      await page.waitForFunction(() => document.querySelectorAll('iframe').length === 1);
      assert.match(await preview.locator('iframe').getAttribute('src'), /\.pdf#page=\d+$/);
      await page.waitForFunction(() => document.querySelector('iframe')?.contentDocument?.body?.textContent.includes('PDF preview fixture'));
      await preview.locator('summary').click();
      await page.waitForFunction(() => document.querySelectorAll('iframe').length === 0);
      await preview.locator('summary').click();
      await page.waitForFunction(() => document.querySelectorAll('iframe').length === 1);
      await page.evaluate(() => window.scrollTo(0, 10000));
      await page.waitForFunction(() => document.querySelectorAll('iframe').length === 0);
      assert.equal(await preview.getAttribute('open'), null);

      // Opening an uninitialized card must also work before its observer fires.
      await page.evaluate(() => {
        const card = document.querySelector('section[data-chapter="4"] article');
        card.scrollIntoView();
        card.querySelector('.inline-pdf-toggle').open = true;
      });
      await page.waitForFunction(() => document.querySelectorAll('iframe').length === 1);
      await page.selectOption('#chapter', '1');
      await page.waitForFunction(() => document.querySelectorAll('iframe').length === 0);
      assert.equal(await page.locator('article:visible').count(), dataset.chapter_counts['1']);
      await page.fill('#term', 'no-such-question-reference-12345');
      assert.equal(await page.locator('article:visible').count(), 0);
      assert(await page.locator('#empty').isVisible());
      await page.locator('#reset').click();
      assert.equal(await page.locator('article:visible').count(), expectedTotal);
      assert.equal(await page.locator('iframe').count(), 0);

      async function checkNumbers() {
        const values = await page.locator('article:visible .question-number').allTextContents();
        assert(values.length > 0);
        assert.deepEqual(values, values.map((_, i) => `${i + 1}. `));
      }
      await checkNumbers();
      assert(await page.evaluate(() => [...document.querySelectorAll('article')].every(card => {
        const intro = card.querySelector('.topic-intro');
        return intro?.textContent.trim() && intro.querySelector('.topic-description')?.textContent.trim()
          && intro.nextElementSibling?.tagName === 'H3' && card.firstElementChild === intro;
      })));
      for (let chapter = 1; chapter <= 4; chapter++) {
        await page.selectOption('#chapter', String(chapter));
        assert.equal(await page.locator('article:visible').count(), dataset.chapter_counts[String(chapter)]);
        await checkNumbers();
      }
      await page.fill('#term', 'biometric');
      assert(await page.locator('article:visible').count() >= 20);
      await checkNumbers();
      await page.selectOption('#year', '2024');
      await checkNumbers();
      await page.locator('#reset').click();
      for (const [chapter, tags] of Object.entries(dataset.tag_counts)) {
        await page.selectOption('#chapter', chapter);
        if (chapter === '3') {
          assert(await page.locator('#tag').isDisabled());
          assert.equal(await page.locator('section[data-chapter="3"] .question-tag').count(), 0);
          continue;
        }
        assert(await page.locator('#tag').isEnabled());
        for (const [tag, count] of Object.entries(tags)) {
          await page.selectOption('#tag', tag);
          assert.equal(await page.locator('article:visible').count(), count, `${chapter}: ${tag}`);
          await checkNumbers();
        }
      }
      // Chapter switches clear incompatible tags; year/search intersect the selected tag.
      await page.selectOption('#chapter', '2');
      assert.equal(await page.inputValue('#tag'), '');
      await page.selectOption('#tag', 'dde-inputs');
      await page.selectOption('#year', '2024');
      await page.fill('#term', '0417/');
      const expectedFiltered = await page.evaluate(() => [...document.querySelectorAll('section[data-chapter="2"] article')]
        .filter(card => card.dataset.year === '2024' && card.dataset.tags.split(' ').includes('dde-inputs')).length);
      assert(expectedFiltered > 0);
      assert.equal(await page.locator('article:visible').count(), expectedFiltered);
      await checkNumbers();
      await page.selectOption('#chapter', '3');
      assert.equal(await page.inputValue('#tag'), '');
      assert(await page.locator('#tag').isDisabled());
      await page.locator('#reset').click();
      assert.equal(await page.inputValue('#tag'), '');
      assert(await page.locator('#tag').isEnabled());
      const pill = page.locator('.question-tag').first();
      const clickedTag = await pill.getAttribute('data-tag');
      const clickedChapter = await pill.evaluate(button => button.closest('section').dataset.chapter);
      await pill.click();
      assert.equal(await page.inputValue('#tag'), clickedTag);
      assert.equal(await page.inputValue('#chapter'), clickedChapter);
      assert.equal(await page.locator('article:visible').count(), dataset.tag_counts[clickedChapter][clickedTag]);
      await checkNumbers();
      await page.selectOption('#year', '2009');
      await page.fill('#term', 'no-such-tagged-question-12345');
      assert(await page.locator('#empty').isVisible());
      await page.locator('#reset').click();
      assert.equal(await page.locator('article:visible').count(), expectedTotal);
      await checkNumbers();

      const pdfLink = page.locator('a.pdf').first();
      const expectedPdf = await pdfLink.evaluate(link => link.href);
      await pdfLink.click();
      assert(await page.locator('#pdf-viewer-dialog').isVisible());
      assert.equal(await page.locator('#pdf-viewer-frame').getAttribute('src'), expectedPdf);
      assert.equal(await page.locator('iframe').count(), 1);
      await page.locator('#pdf-viewer-close').click();
      assert.equal(await page.locator('iframe').count(), 0);
      await pdfLink.click();
      await page.keyboard.press('Escape');
      assert.equal(await page.locator('iframe').count(), 0);

      const firstCard = page.locator('article').first();
      const ref = await firstCard.locator('h3').getAttribute('data-question-ref');
      await firstCard.locator('.question-done-button').click();
      const duplicateStates = await page.evaluate(ref => [...document.querySelectorAll('article')]
        .filter(card => card.querySelector('h3').dataset.questionRef === ref)
        .map(card => card.classList.contains('is-completed')), ref);
      assert(duplicateStates.every(Boolean));
      await page.evaluate(() => window.scrollTo(0, 15000));
      await page.waitForTimeout(800);
      const savedY = await page.evaluate(() => window.scrollY);
      const requestsBeforeReload = pdfRequests.length;
      await page.reload({ waitUntil: 'load', timeout: 15000 });
      await page.waitForTimeout(800);
      assert.equal(await page.evaluate(() => document.readyState), 'complete');
      assert.equal(await page.locator('iframe').count(), 0);
      assert.equal(pdfRequests.length, requestsBeforeReload);
      assert(Math.abs(await page.evaluate(() => window.scrollY) - savedY) < 5, 'Reload should restore the saved scroll position');
      assert(await firstCard.evaluate(card => card.classList.contains('is-completed')));
      assert.deepEqual(errors, []);
      console.log(`${mobile ? 'Mobile' : 'Desktop'}: preview open/close/reopen, offscreen unload, filters, modal close/Escape, completion and reload passed.`);
      await context.close();
    }
  } finally {
    await browser?.close();
    await new Promise(resolve => server.close(resolve));
  }
})().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
