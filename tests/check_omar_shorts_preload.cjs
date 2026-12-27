const assert = require('node:assert/strict');
const { readFile } = require('node:fs/promises');
const path = require('node:path');
const { chromium } = require('playwright');

(async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    const origin = 'https://shorts.test';
    const fixture = `<!doctype html><html><body>
      <button id="shorts-open">Shorts</button>
      <script>
        const shortsButton = document.querySelector('#shorts-open');
        const shortsCards = new Map();
        const isSolved = () => false;
        window.highlightQuestion = async () => {};
        window.draws = [];
        for (let n = 1; n <= 10; n++) {
          const card = document.createElement('article');
          card.dataset.search = String(n);
          card.innerHTML = '<h3>Test Q' + n + '</h3><a class="pdf" href="paper-' + n +
            '.pdf#page=' + n + '">QP</a>';
          if (n !== 5) shortsCards.set(String(n), card);
        }
      </script>
      <script src="/shorts.js"></script>
    </body></html>`;
    const module = `
      export const GlobalWorkerOptions = {};
      export function getDocument({url}) {
        const paper = Number(new URL(url).pathname.match(/paper-(\\d+)/)[1]);
        return { destroy: async () => {}, promise: Promise.resolve({
          numPages: 12,
          getPage: async number => ({
            getViewport: () => ({width:10, height:10}),
            render: ({canvasContext}) => {
              window.draws.push([paper, number]);
              canvasContext.canvas.dataset.paper = paper;
              return {promise: Promise.resolve()};
            },
          }),
        })};
      }`;
    await page.route(origin + '/**', async route => {
      const pathname = new URL(route.request().url()).pathname;
      if (pathname === '/shorts.js') return route.fulfill({
        contentType: 'text/javascript',
        body: await readFile(path.join(__dirname, '../omars_studies/shorts.js'), 'utf8'),
      });
      if (pathname === '/pdfjs/pdf.min.mjs') return route.fulfill({
        contentType: 'text/javascript', body: module,
      });
      return route.fulfill({ contentType: 'text/html', body: fixture });
    });
    await page.goto(origin);
    await page.evaluate(() => openShorts(shortsCards.get('6')));
    const rendered = () => page.evaluate(() => window.draws.map(([paper]) => paper));
    const shown = paper => page.locator(`#shorts .sheet canvas[data-paper="${paper}"]`).waitFor();
    await shown(6);
    await page.waitForFunction(() => window.draws.length === 7);
    assert.deepEqual(await rendered(), [6, 7, 4, 8, 3, 9, 2]);
    assert.ok(await page.evaluate(() => window.draws.every(([paper, number]) => paper === number)));

    await page.keyboard.press('ArrowDown');
    await shown(7);
    await page.waitForFunction(() => window.draws.length === 8);
    assert.deepEqual(await rendered(), [6, 7, 4, 8, 3, 9, 2, 10]);

    await page.keyboard.press('ArrowUp');
    await shown(6);
    await page.waitForFunction(() => window.draws.length === 9);
    assert.deepEqual((await rendered()).slice(7), [10, 2]);

    await page.keyboard.press('Escape');
    await page.locator('#shorts').waitFor({state:'hidden'});
    await page.evaluate(() => {
      const card = shortsCards.get('1');
      shortsCards.clear();
      shortsCards.set('1', card);
      openShorts();
    });
    await shown(1);
    assert.deepEqual((await rendered()).slice(7), [10, 2, 1]);
    assert.deepEqual(errors, []);
    console.log('Shorts preloading passed: nearest neighbors, filtering, render reuse, eviction and reset.');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
