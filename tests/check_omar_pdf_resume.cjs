// Run against a local HTTP server serving the repository root.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');

(async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({isMobile:true, hasTouch:true, viewport:{width:390,height:844}});
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.goto((process.env.BASE_URL || 'http://127.0.0.1:8187') + '/omars_studies/chemistry/');
    await page.fill('#search', '0620/62/M/J/24 Q2(e)(ii)');
    const card = page.locator('article:not([hidden])').first();

    async function suspendAndResume(canvas) {
      await canvas.waitFor();
      const label = await canvas.getAttribute('aria-label');
      const previous = await canvas.elementHandle();
      await previous.evaluate(el => {
        el.getContext('2d').clearRect(0, 0, el.width, el.height);
      });
      // Headless Chromium keeps tabs visible. Replay the lifecycle in each frame.
      for (const hidden of [true, false]) {
        await Promise.all(page.frames().map(frame => frame.evaluate(value => {
          Object.defineProperty(document, 'hidden', {configurable:true, value});
          document.dispatchEvent(new Event('visibilitychange'));
          delete document.hidden;
        }, hidden)));
      }
      await previous.waitForElementState('hidden', {timeout:15000});
      await canvas.waitFor();
      assert.equal(await canvas.getAttribute('aria-label'), label);
      assert.ok(await canvas.evaluate(el => el.getContext('2d')
        .getImageData(0, 0, el.width, el.height).data.some(value => value !== 0)));
    }

    await page.click('#shorts-open');
    await page.waitForSelector('#shorts canvas');
    await page.click('#shorts [data-side="1"]');
    await page.waitForSelector('#shorts canvas[aria-label^="MS"]');
    await page.click('#shorts [aria-label="Next PDF page"]');
    await suspendAndResume(page.locator('#shorts .sheet canvas'));
    await page.click('#shorts [data-side="0"]');
    await page.waitForSelector('#shorts canvas[aria-label^="QP"]');
    await page.keyboard.press('Escape');

    await card.locator('a.pdf.mark-scheme').evaluate(a => a.click());
    const reader = page.frameLocator('#pdf-viewer-frame');
    await reader.locator('canvas').waitFor();
    await reader.locator('[aria-label="Previous page"]').click();
    await suspendAndResume(reader.locator('canvas:not([data-highlight])'));
    await reader.locator('[aria-label="Next page"]').click();
    await reader.locator('canvas[data-highlight]').waitFor();
    await page.click('#pdf-viewer-close');
    await card.locator('details.question-paper summary').click();
    await suspendAndResume(card.frameLocator('details.question-paper iframe').locator('canvas'));
    assert.deepEqual(errors, []);
    console.log('Mobile PDF resume passed for Shorts, dialog and inline reader.');
  } finally {
    await browser.close();
  }
})();
