const { chromium } = require('playwright');
const assert = require('node:assert/strict');
(async () => {
  const browser = await chromium.launch();
  try {
    for (const [subject, ref] of [['physics','4PH1/1P/M/J/23 Q2(b)(ii)'], ['chemistry','0620/62/M/J/24 Q2(e)(ii)'], ['chemistry','0620/22/M/J/24 Q32']]) {
      const p = await browser.newPage(subject === 'chemistry' ? {viewport:{width:390,height:844},isMobile:true,hasTouch:true} : {});
      p.on('pageerror', e=>console.error(e));
      await p.goto((process.env.BASE_URL || 'http://127.0.0.1:8195')+'/omars_studies/'+subject+'/');
      await p.fill('#search',ref);
      const card = p.locator('article:not([hidden])').first();
      const marker = 'canvas[data-highlight="'+ref.split(' ')[1]+'"]';
      await p.click('#shorts-open');
      await p.waitForSelector('#shorts '+marker);
      if (ref.includes(' Q2(')) {
        const start = subject === 'physics' ? 6 : 5;
        const preview = p.locator('#shorts .question-start');
        await preview.locator('img').waitFor();
        assert.equal(await preview.innerText(), 'Q2 start · Page ' + start);
        assert.match(await p.innerText('#shorts a'), /QP · Page 7 /);
        await preview.click();
        await p.waitForSelector('#shorts canvas[aria-label^="QP · Page ' + start + ' /"]');
        assert.ok(await preview.isVisible());
      }
      await p.click('#shorts [data-side="1"]');
      await p.waitForSelector('#shorts canvas[aria-label^="MS"][data-highlight]');
      await p.keyboard.press('Escape');
      await card.locator('details.question-paper summary').click();
      await card.frameLocator('details.question-paper iframe').locator(marker).waitFor();
      await card.locator('a.pdf.mark-scheme').evaluate(a=>a.click());
      const frame = p.frameLocator('#pdf-viewer-frame');
      await frame.locator(marker).waitFor();
      await frame.locator('[aria-label="Previous page"]').click();
      await frame.locator('canvas:not([data-highlight])').waitFor();
      await frame.locator('[aria-label="Next page"]').click();
      await frame.locator(marker).waitFor();
      assert.equal(await frame.locator('a').evaluate(a=>a.href),await card.locator('a.pdf.mark-scheme').evaluate(a=>a.href));
      console.log(ref,'passed');
      await p.close();
    }
  } finally { await browser.close(); }
})();
