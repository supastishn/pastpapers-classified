// Run against a local HTTP server serving the repository root.
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
(async () => {
  const browser = await chromium.launch();
  try {
    for (const subject of ['physics', 'chemistry']) {
      const mobile = subject === 'chemistry';
      const page = await browser.newPage(mobile ? {isMobile:true, hasTouch:true, viewport:{width:390,height:844}} : {});
      const errors = [];
      page.on('pageerror', e => errors.push(e.message));
      await page.goto((process.env.BASE_URL || 'http://127.0.0.1:8187') + '/omars_studies/' + subject + '/');
      const ref = mobile ? '0620/62/M/J/24 Q2' : '4PH1/1P/M/J/23 Q2';
      await page.fill('#search',ref);
      await page.click('#shorts-open');
      const dialog = await page.locator('#shorts').boundingBox();
      const viewport = page.viewportSize();
      assert.ok(Math.abs(dialog.x) < 1 && Math.abs(dialog.y) < 1);
      assert.ok(Math.abs(dialog.width - viewport.width) < 1);
      assert.ok(Math.abs(dialog.height - viewport.height) < 1);
      assert.equal(await page.evaluate(() => document.fullscreenElement === null), true);
      const ready = () => page.waitForSelector('#shorts canvas', {timeout:12000});
      const label = () => page.innerText('#shorts strong');
      await ready();
      const preview = page.locator('#shorts .question-start');
      const start = mobile ? 5 : 6;
      const pageNumber = () => page.locator('#shorts a').evaluate(a => Number(a.hash.split('=')[1]));
      assert.equal(await pageNumber(), 6);
      await preview.locator('img').waitFor();
      assert.equal(await preview.innerText(), 'Q2 start · Page ' + start);
      await page.waitForTimeout(250);
      const left = await page.locator('#shorts canvas').boundingBox();
      const right = await preview.locator('img').boundingBox();
      console.log(subject,left,right);
      assert.ok(Math.abs(left.width-right.width)<2 && Math.abs(left.height-right.height)<2);
      assert.ok(Math.abs(right.x-left.x-left.width-6)<2);
      const first = await label();
      assert.ok(first.startsWith(ref));
      if (mobile) assert.equal(await page.innerText('#shorts small'),'1 / 9');
      const session = await page.context().newCDPSession(page);
      async function swipe(x,y,startX=200,startY=400) {
        for (const type of ['touchStart','touchMove','touchEnd']) {
          await session.send('Input.dispatchTouchEvent',{type,touchPoints:type==='touchEnd'?[]:
            [{x:type==='touchStart'?startX:x,y:type==='touchStart'?startY:y}]});
        }
      }
      if (mobile) await swipe(60,400);
      else await page.click('#shorts [data-side="1"]');
      await ready();
      assert.match(await page.innerText('#shorts a'),/^MS · Page/);
      const paper = page.locator('#shorts canvas');
      const initialPage = await pageNumber();
      if (mobile) await swipe(100,200,100,400);
      else {
        await paper.hover();
        await page.mouse.wheel(0,150);
      }
      await page.waitForFunction(n => document.querySelector('#shorts a').hash === '#page=' + (n+1), initialPage);
      await ready();
      assert.equal(await label(), first);
      await page.keyboard.press('ArrowLeft');
      await ready();
      await page.keyboard.press('ArrowRight');
      await ready();
      assert.equal(await pageNumber(), initialPage + 1);
      await preview.locator('img').waitFor();
      assert.equal(await preview.innerText(), 'Q2 start · Page ' + start);
      const thumb = await preview.boundingBox();
      const main = await paper.boundingBox();
      assert.ok(thumb.x >= main.x + main.width - 1);
      await preview.click();
      await ready();
      assert.equal(await pageNumber(), start);
      assert.ok(await preview.isVisible());
      await page.keyboard.press('PageDown');
      await ready();
      await preview.click();
      await ready();
      assert.equal(await pageNumber(), start);
      await page.keyboard.press('ArrowRight');
      await ready();
      assert.equal(await pageNumber(), initialPage + 1);
      const bounds = await paper.boundingBox();
      if (mobile) {
        const footer = await page.locator('#shorts footer span').boundingBox();
        await swipe(200,400,200,footer.y+10);
      } else {
        assert.ok(bounds.x > 15);
        await page.mouse.move(bounds.x-12, bounds.y+100);
        await page.mouse.wheel(0,150);
      }
      await page.waitForFunction(first=>document.querySelector('#shorts strong').textContent!==first,first);
      await ready();
      await preview.locator('img').waitFor();
      assert.match(await page.innerText('#shorts a'),/^QP · Page/);
      await page.keyboard.press('ArrowUp');
      assert.equal(await label(),first);
      await page.keyboard.press('Escape');
      const second = page.locator('article:not([hidden])').nth(1);
      const selected = await second.locator('h3').innerText();
      await second.locator('.shorts-start').click();
      assert.equal(await label(),selected);
      const status = page.locator('.shorts-progress');
      assert.match(await status.innerText(),/Unsolved/);
      await status.click();
      assert.match(await status.innerText(),/Solved/);
      await page.keyboard.press('Escape');
      assert.equal(await second.locator('.question-done-button').getAttribute('aria-pressed'),'true');
      await page.selectOption('#progress','solved');
      await page.click('#shorts-open');
      assert.equal(await label(), selected);
      assert.match(await page.innerText('#shorts small'),/^1 \/ 1/);
      await page.keyboard.press('Escape');
      await page.selectOption('#progress','unsolved');
      await page.click('#shorts-open');
      assert.equal(await label(),first);
      await status.click();
      assert.equal(await label(),first);
      await page.keyboard.press('Escape');
      await page.reload();
      assert.equal(await page.inputValue('#progress'),'unsolved');
      await page.selectOption('#progress','solved');
      await page.click('#shorts-open');
      assert.match(await page.innerText('#shorts small'),/^1 \/ 2/);
      await page.keyboard.press('Escape');
      await page.click('#reset');
      if (!mobile) {
        await page.fill('#search','4420/');
        await page.click('#shorts-open');
        await ready();
        assert.ok(await page.isDisabled('#shorts [data-side="1"]'));
      }
      assert.deepEqual(errors,[]);
      console.log(subject,'passed');
      await page.close();
    }
  } finally { await browser.close(); }
})();
