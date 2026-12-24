// Requires Playwright. Set CHROMIUM_PATH when using an existing Chromium install.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const http = require('node:http');
const path = require('node:path');
const { chromium } = require('playwright');
const root = path.resolve(__dirname, '..');
const listen = server => new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
const close = server => new Promise(resolve => server.close(resolve));
let allowCors = true;
let apiStatus = 200;
const requests = [];
const api = http.createServer(async (request, response) => {
  if (allowCors) {
    response.setHeader('Access-Control-Allow-Origin', '*');
    response.setHeader('Access-Control-Allow-Headers', 'content-type');
    response.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
  }
  if (request.method === 'OPTIONS') return response.writeHead(204).end();
  response.setHeader('Content-Type', 'application/json');
  if (request.url === '/v1/models') return response.end(JSON.stringify({ data: [{ id: 'test-model' }] }));
  let body = '';
  for await (const chunk of request) body += chunk;
  requests.push({ url: request.url, payload: JSON.parse(body) });
  response.writeHead(apiStatus);
  response.end(JSON.stringify(apiStatus === 200
    ? { choices: [{ message: { content: 'Awarded 1/1. Correct answer.' } }] }
    : { error: { message: 'Requested model is unavailable.' } }));
});
const site = http.createServer(async (request, response) => {
  try {
    const pathname = new URL(request.url, 'http://localhost').pathname;
    const filename = path.join(root, pathname, pathname.endsWith('/') ? 'index.html' : '');
    const body = await fs.readFile(filename);
    response.setHeader('Content-Type', filename.endsWith('.js') ? 'text/javascript' : filename.endsWith('.css') ? 'text/css' : 'text/html');
    response.end(body);
  } catch { response.writeHead(404).end(); }
});
// A small PDF.js fixture isolates request handling from external CDN availability.
const pdfModule = `
export const GlobalWorkerOptions = {};
export function getDocument({url}) {
  return {promise: fetch(url).then(response => {
    if (!response.ok) throw new Error('PDF returned HTTP ' + response.status);
    return { numPages: 3, getPage: async pageNumber => ({
      getTextContent: async () => ({items: [{str: (url.includes('_ms_') ? 'Mark scheme text' : 'Question paper text') + ' page ' + pageNumber}]}),
      getViewport: ({scale}) => ({width: 100 * scale, height: 100 * scale}),
      render: () => ({promise: Promise.resolve()}),
    })};
  })};
}`;

(async () => {
  await listen(api);
  await listen(site);
  let browser;
  try {
    browser = await chromium.launch({
      ...(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {}),
      args: ['--no-sandbox', '--disable-dev-shm-usage'],
    });
    const page = await browser.newPage();
    page.setDefaultTimeout(10000);
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    let failReader = false;
    let failPdf = false;
    await page.route('https://cdn.jsdelivr.net/**/pdf.min.mjs', route => failReader
      ? route.abort('failed')
      : route.fulfill({ contentType: 'text/javascript', headers: { 'Access-Control-Allow-Origin': '*' }, body: pdfModule }));
    await page.route('**/*.pdf', route => route.fulfill({ status: failPdf ? 404 : 200, body: 'PDF fixture' }));
    await page.goto(`http://127.0.0.1:${site.address().port}/omars_studies/`, { waitUntil: 'load' });
    await page.locator('#ai-settings-open').click();
    assert.equal(await page.locator('#ai-api-base').inputValue(), 'http://localhost:4000/v1');
    // Accept pasting the complete completion URL, and persist a normalized base.
    await page.locator('#ai-api-base').fill(`http://127.0.0.1:${api.address().port}/v1/chat/completions`);
    await page.locator('#ai-model').fill('test-model');
    await page.locator('#ai-test-connection').click();
    await page.waitForFunction(() => document.querySelector('#ai-connection-status').textContent.startsWith('Connected'));
    await page.locator('#ai-settings-form button[type="submit"]').click();
    assert.equal(await page.evaluate(() => JSON.parse(localStorage.getItem('omarsStudies.aiSettings.v1')).apiBaseUrl), `http://127.0.0.1:${api.address().port}/v1`);
    const box = page.locator('.ai-answer-box').first();
    await box.locator('summary').click();
    await box.locator('textarea').fill('My answer');
    async function mark() {
      await box.locator('.ai-mark-button').click();
      await page.waitForFunction(() => !document.querySelector('.ai-mark-button').disabled);
      return box.locator('.ai-status').textContent();
    }
    assert.match(await mark(), /^Marked using/);
    let last = requests.at(-1);
    assert.equal(last.url, '/v1/chat/completions');
    assert.equal(last.payload.model, 'test-model');
    assert.equal(typeof last.payload.messages[1].content, 'string');
    for (const source of ['Question paper', 'Mark scheme']) {
      for (let page = 1; page <= 3; page++) {
        assert(last.payload.messages[1].content.includes(`PDF page ${page}:\n${source} text page ${page}`));
      }
    }
    assert.match(last.payload.messages[1].content, /Complete question paper \(3 PDF pages; selected question starts on PDF page 2\)/);
    assert.match(last.payload.messages[1].content, /Complete mark scheme \(3 PDF pages; selected question starts on PDF page 2\)/);
    assert(!JSON.stringify(last.payload).includes('image_url'));
    assert.equal(await box.locator('.ai-response').textContent(), 'Awarded 1/1. Correct answer.');

    apiStatus = 400;
    assert.match(await mark(), /Reading the LiteLLM response failed: LiteLLM returned HTTP 400\. Requested model is unavailable/);
    apiStatus = 200;
    await box.locator('.ai-context-mode').selectOption('page');
    assert.match(await mark(), /^Marked using/);
    last = requests.at(-1);
    assert.equal(last.payload.messages[1].content.filter(part => part.type === 'image_url').length, 2);
    await box.locator('.ai-context-mode').selectOption('text');

    failPdf = true;
    const beforePdfFailure = requests.length;
    const pdfFailure = await mark();
    assert.match(pdfFailure, /Loading the question paper and mark scheme failed: Could not load the .* PDF at .*HTTP 404/);
    assert(!pdfFailure.includes('LiteLLM'));
    assert.equal(requests.length, beforePdfFailure);
    failPdf = false;

    allowCors = false;
    await page.locator('#ai-settings-open').click();
    await page.locator('#ai-test-connection').click();
    await page.waitForFunction(() => !document.querySelector('#ai-test-connection').disabled);
    assert.match(await page.locator('#ai-connection-status').textContent(), /CORS settings/);
    await page.locator('#ai-settings-cancel').click();
    allowCors = true;

    await page.route(`http://127.0.0.1:${api.address().port}/v1/chat/completions`, route => route.abort('connectionrefused'));
    const networkFailure = await mark();
    assert.match(networkFailure, /Sending the answer to LiteLLM failed: The browser could not connect/);
    assert(!networkFailure.includes('image'));
    await page.unroute(`http://127.0.0.1:${api.address().port}/v1/chat/completions`);

    failReader = true;
    await page.reload({ waitUntil: 'load' });
    await box.locator('summary').click();
    await box.locator('textarea').fill('My answer');
    assert.match(await mark(), /Could not load the PDF text\/image reader from cdn.jsdelivr.net/);
    failReader = false;
    assert.match(await mark(), /^Marked using/);
    assert.deepEqual(errors, []);
    console.log('AI checks passed: full text from every page of both PDFs, configurable endpoint, connection test, text-only payload, image payload, API errors, PDF errors, CORS failure, network failure, CDN failure and retry.');
  } finally {
    await browser?.close();
    await Promise.all([close(api), close(site)]);
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
