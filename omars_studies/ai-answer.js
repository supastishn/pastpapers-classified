(function () {
  const DEFAULT_PROMPT = `You are a Cambridge IGCSE examiner marking a student's response to the supplied question. Mark fairly and consistently using the question and any supplied mark scheme. Award credit for each correct point that answers the question. If an answer is correct and relevant but phrased differently from the mark scheme, give credit; accept valid alternative answers. Do not require exact wording unless the question or mark scheme requires it. Do not award credit for incorrect or contradictory statements. Explain the marks awarded point by point, state the total and maximum marks when the maximum is known, and give brief feedback on how to improve. If the source is unclear or incomplete, say so rather than guessing.`;
  const SETTINGS_KEY = 'omarsStudies.aiSettings.v1';
  const SCROLL_KEY = 'omarsStudies.scrollY.v1';
  const settingsDialog = document.getElementById('ai-settings');
  const settingsForm = document.getElementById('ai-settings-form');
  const DEFAULT_API_BASE = 'http://localhost:4000/v1';
  const apiBaseInput = document.getElementById('ai-api-base');
  const connectionButton = document.getElementById('ai-test-connection');
  const connectionStatus = document.getElementById('ai-connection-status');
  const modelInput = document.getElementById('ai-model');
  const promptInput = document.getElementById('ai-system-prompt');
  let pdfjsPromise;

  function readSettings() {
    try {
      return JSON.parse(localStorage.getItem(SETTINGS_KEY) || '{}');
    } catch {
      return {};
    }
  }
  function populateSettings() {
    const settings = readSettings();
    apiBaseInput.value = settings.apiBaseUrl || DEFAULT_API_BASE;
    connectionStatus.textContent = '';
    modelInput.value = settings.model || '';
    promptInput.value = settings.systemPrompt || DEFAULT_PROMPT;
  }
  function openSettings() {
    populateSettings();
    try {
      if (typeof settingsDialog.showModal === 'function') settingsDialog.showModal();
      else settingsDialog.setAttribute('open', '');
    } catch {
      settingsDialog.setAttribute('open', '');
    }
  }
  function closeSettings() {
    if (typeof settingsDialog.close === 'function' && settingsDialog.open) settingsDialog.close();
    else settingsDialog.removeAttribute('open');
  }
  document.getElementById('ai-settings-open').addEventListener('click', openSettings);
  document.getElementById('ai-settings-cancel').addEventListener('click', closeSettings);
  settingsDialog.addEventListener('click', event => {
    if (event.target === settingsDialog) closeSettings();
  });
  function apiBaseUrl(value) {
    let url;
    try {
      url = new URL((value || DEFAULT_API_BASE).trim());
    } catch {
      throw new Error('Enter a valid LiteLLM API URL, for example http://localhost:4000/v1.');
    }
    if (!['http:', 'https:'].includes(url.protocol) || url.username || url.password) {
      throw new Error('Use an http:// or https:// LiteLLM URL without embedded credentials.');
    }
    url.search = '';
    url.hash = '';
    url.pathname = url.pathname.replace(/\/+$/, '').replace(/\/chat\/completions$/, '') || '/v1';
    return url.href.replace(/\/$/, '');
  }
  async function fetchLiteLLM(url, options) {
    try {
      return await fetch(url, options);
    } catch (error) {
      if (error.name === 'TimeoutError') throw new Error(`LiteLLM connection timed out at ${url}.`);
      if (window.location.protocol === 'file:') {
        throw new Error('Open Omar’s Studies through its HTTP server instead of a file:// URL so the browser can load PDFs and contact LiteLLM.');
      }
      if (window.location.protocol === 'https:' && url.startsWith('http:') && !['localhost', '127.0.0.1', '[::1]'].includes(new URL(url).hostname)) {
        throw new Error(`The HTTPS page cannot contact the HTTP LiteLLM address ${url}. Use HTTPS for LiteLLM or open the study site over HTTP.`);
      }
      throw new Error(`The browser could not connect to LiteLLM at ${url}. Check the API base URL in AI Answer Mode settings and use Test connection. If LiteLLM is on another device, enter that device’s address; localhost refers to this browser’s device. If the address is correct, allow the study site’s origin (${window.location.origin}) in LiteLLM’s CORS settings. Browser detail: ${error.message || 'Network request failed'}.`);
    }
  }
  connectionButton.addEventListener('click', async () => {
    connectionButton.disabled = true;
    connectionStatus.textContent = 'Testing LiteLLM connection…';
    try {
      const url = `${apiBaseUrl(apiBaseInput.value)}/models`;
      const response = await fetchLiteLLM(url, { signal: AbortSignal.timeout(10000) });
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(`LiteLLM is reachable but returned HTTP ${response.status}. ${payload.error?.message || (response.status === 401 ? 'This server requires authentication.' : 'Check its API address and configuration.')}`);
      if (!Array.isArray(payload.data)) throw new Error(`The server at ${url} did not return an OpenAI-compatible models list. Check the API base URL.`);
      connectionStatus.textContent = `Connected to LiteLLM. ${payload.data.length} model(s) available. Save settings to use this address.`;
    } catch (error) {
      connectionStatus.textContent = error.message || 'Could not test the connection.';
    } finally {
      connectionButton.disabled = false;
    }
  });
  settingsForm.addEventListener('submit', event => {
    event.preventDefault();
    try {
      localStorage.setItem(SETTINGS_KEY, JSON.stringify({
        apiBaseUrl: apiBaseUrl(apiBaseInput.value),
        model: modelInput.value.trim(),
        systemPrompt: promptInput.value.trim() || DEFAULT_PROMPT,
      }));
      closeSettings();
    } catch (error) {
      connectionStatus.textContent = error.message || 'Could not save settings.';
    }
  });

  function loadPdfJs() {
    if (!pdfjsPromise) {
      pdfjsPromise = import('https://cdn.jsdelivr.net/npm/pdfjs-dist@4.10.38/build/pdf.min.mjs').then(pdfjs => {
        pdfjs.GlobalWorkerOptions.workerSrc = 'https://cdn.jsdelivr.net/npm/pdfjs-dist@4.10.38/build/pdf.worker.min.mjs';
        return pdfjs;
      }).catch(error => {
        pdfjsPromise = null;
        throw new Error(`Could not load the PDF text/image reader from cdn.jsdelivr.net: ${error.message}. Check access to that host and retry.`);
      });
    }
    return pdfjsPromise;
  }
  function getPdfLink(card, selector) {
    const link = card.querySelector(selector);
    if (!link) return null;
    const url = new URL(link.href, window.location.href);
    const match = url.hash.match(/page=(\d+)/i);
    url.hash = '';
    return { url: url.href, page: match ? Number(match[1]) : 1 };
  }
  async function loadPdf(linkInfo, source) {
    const pdfjs = await loadPdfJs();
    try {
      const pdf = await pdfjs.getDocument({ url: linkInfo.url }).promise;
      return { pdf, page: Math.min(Math.max(linkInfo.page, 1), pdf.numPages), url: linkInfo.url };
    } catch (error) {
      throw new Error(`Could not load the ${source} PDF at ${linkInfo.url}: ${error.message}. Open its PDF link to check that the file is accessible.`);
    }
  }
  async function extractPageText(pdf, pageNumber) {
    const page = await pdf.getPage(pageNumber);
    const content = await page.getTextContent();
    return content.items.map(item => item.str).join(' ').replace(/\s+/g, ' ').trim();
  }
  async function extractPdfText(pdf, source, onProgress) {
    const pages = [];
    for (let pageNumber = 1; pageNumber <= pdf.numPages; pageNumber++) {
      onProgress(`${source}: extracting page ${pageNumber} of ${pdf.numPages}…`);
      const text = await extractPageText(pdf, pageNumber);
      pages.push(`PDF page ${pageNumber}:\n${text || 'No extractable text found on this page.'}`);
    }
    return pages.join('\n\n');
  }
  async function renderPage(pdf, pageNumber) {
    const page = await pdf.getPage(pageNumber);
    const base = page.getViewport({ scale: 1 });
    const scale = Math.min(1200 / base.width, 1.6);
    const viewport = page.getViewport({ scale });
    const canvas = document.createElement('canvas');
    canvas.width = Math.ceil(viewport.width);
    canvas.height = Math.ceil(viewport.height);
    await page.render({ canvasContext: canvas.getContext('2d'), viewport }).promise;
    const dataUrl = canvas.toDataURL('image/jpeg', 0.78);
    canvas.width = 0;
    canvas.height = 0;
    return dataUrl;
  }
  function dataUrlToBase64(dataUrl) {
    return dataUrl.slice(dataUrl.indexOf(',') + 1);
  }
  const COMPLETED_KEY = 'omarsStudies.completedQuestions.v1';
  function loadCompletedQuestions() {
    try {
      const saved = JSON.parse(localStorage.getItem(COMPLETED_KEY) || '[]');
      return new Set(Array.isArray(saved) ? saved : []);
    } catch {
      return new Set();
    }
  }
  const completedQuestions = loadCompletedQuestions();
  function questionId(card) {
    const heading = card.querySelector('h3');
    return heading?.dataset.questionRef || heading?.textContent.trim() || '';
  }
  function setQuestionCompleted(card, completed, persist = true) {
    const id = questionId(card);
    card.classList.toggle('is-completed', completed);
    const button = card.querySelector('.question-done-button');
    if (button) {
      button.setAttribute('aria-pressed', String(completed));
      button.textContent = completed ? '✓ Done' : '✓ Mark done';
    }
    if (completed) completedQuestions.add(id);
    else completedQuestions.delete(id);
    if (persist) for (const duplicate of document.querySelectorAll('article[data-year]')) {
      if (duplicate === card || questionId(duplicate) !== id) continue;
      duplicate.classList.toggle('is-completed', completed);
      const duplicateButton = duplicate.querySelector('.question-done-button');
      if (duplicateButton) {
        duplicateButton.setAttribute('aria-pressed', String(completed));
        duplicateButton.textContent = completed ? '✓ Done' : '✓ Mark done';
      }
    }
    if (persist) {
      try {
        localStorage.setItem(COMPLETED_KEY, JSON.stringify([...completedQuestions]));
      } catch {
        // Keep the current page state if browser storage is unavailable.
      }
    }
  }
  function addControls(card) {
    if (card.querySelector('.ai-answer-box')) return;
    const doneButton = document.createElement('button');
    doneButton.type = 'button';
    doneButton.className = 'question-done-button';
    doneButton.addEventListener('click', () => setQuestionCompleted(card, !card.classList.contains('is-completed')));
    card.append(doneButton);
    setQuestionCompleted(card, completedQuestions.has(questionId(card)), false);
    const box = document.createElement('div');
    box.className = 'ai-answer-box';
    box.innerHTML = `<details class="ai-details"><summary>AI Answer Mode</summary><div class="ai-content"><label>Question context<select class="ai-context-mode"><option value="text">Text from both complete PDFs</option><option value="page">Images of the QP and MS pages</option><option value="whole">Images of both complete PDFs</option></select></label><label>Your answer<textarea class="ai-student-answer" rows="4" placeholder="Type your answer here"></textarea></label><button type="button" class="ai-mark-button">Mark my answer</button><p class="ai-status" role="status" aria-live="polite"></p><div class="ai-context-preview" hidden></div><div class="ai-response" hidden></div></div></details>`;
    card.append(box);
    box.querySelector('.ai-mark-button').addEventListener('click', () => markAnswer(card, box));
  }
  function unloadPdfPreview(details) {
    previewObserver?.unobserve(details);
    details.querySelector('iframe')?.remove();
  }
  function updatePdfPreview(details) {
    if (!details.open) {
      unloadPdfPreview(details);
      return;
    }
    if (details.querySelector('iframe')) return;
    const template = details.querySelector('.pdf-frame-template');
    const viewer = details.querySelector('.pdf-viewer');
    if (!template || !viewer) return;
    const frame = template.content.querySelector('iframe').cloneNode(true);
    frame.src = frame.dataset.pdfSrc;
    viewer.prepend(frame);
    previewObserver?.observe(details);
  }
  const previewObserver = 'IntersectionObserver' in window
    ? new IntersectionObserver(entries => {
        entries.forEach(entry => {
          const details = entry.target;
          if (entry.isIntersecting || !details.open) return;
          details.open = false;
          unloadPdfPreview(details);
        });
      }, { rootMargin: '0px', threshold: 0 })
    : null;
  // Capture toggle events so previews work even before a card's controls initialize.
  document.addEventListener('toggle', event => {
    if (event.target.matches('.inline-pdf-toggle')) updatePdfPreview(event.target);
  }, true);
  const cardObserver = 'IntersectionObserver' in window
    ? new IntersectionObserver(entries => {
        entries.forEach(entry => {
          if (!entry.isIntersecting) return;
          cardObserver.unobserve(entry.target);
          initializeCard(entry.target);
        });
      }, { rootMargin: '700px 0px', threshold: 0 })
    : null;
  function initializeCard(card) {
    if (card.dataset.aiInitialized === 'true') return;
    card.dataset.aiInitialized = 'true';
    addControls(card);
  }
  const questionCards = document.querySelectorAll('article[data-year]');
  questionCards.forEach((card, index) => {
    const heading = card.querySelector('h3');
    if (heading && !heading.querySelector('.question-number')) {
      const number = document.createElement('span');
      heading.dataset.questionRef = heading.textContent.trim();
      number.className = 'question-number';
      number.textContent = `${index + 1}. `;
      number.setAttribute('aria-hidden', 'true');
      heading.prepend(number);
    }
    if (completedQuestions.has(questionId(card))) card.classList.add('is-completed');
  });
  filterQuestions();
  const immediateCards = Math.min(12, questionCards.length);
  for (let index = 0; index < immediateCards; index++) initializeCard(questionCards[index]);
  if (cardObserver) questionCards.forEach(card => {
    if (card.dataset.aiInitialized !== 'true') cardObserver.observe(card);
  });
  else questionCards.forEach(initializeCard);
  const pdfDialog = document.getElementById('pdf-viewer-dialog');
  const pdfTemplate = document.getElementById('pdf-viewer-template');
  let pdfFrame = null;
  const pdfHeading = document.getElementById('pdf-viewer-heading');
  const pdfDirectLink = document.getElementById('pdf-viewer-direct');
  let pdfReturnFocus = null;
  let pdfReturnScroll = 0;
  function openPdfViewer(link, label) {
    pdfReturnFocus = document.activeElement;
    pdfReturnScroll = window.scrollY;
    pdfHeading.textContent = label;
    pdfFrame?.remove();
    pdfFrame = pdfTemplate.content.querySelector('iframe').cloneNode(true);
    pdfFrame.src = link.href;
    pdfDirectLink.href = link.href;
    pdfDirectLink.before(pdfFrame);
    if (typeof pdfDialog.showModal === 'function') pdfDialog.showModal();
    else pdfDialog.setAttribute('open', '');
  }
  function closePdfViewer() {
    if (!pdfDialog.open) return;
    if (typeof pdfDialog.close === 'function') pdfDialog.close();
    else pdfDialog.removeAttribute('open');
    pdfFrame?.remove();
    pdfFrame = null;
    if (pdfReturnFocus instanceof HTMLElement) pdfReturnFocus.focus({ preventScroll: true });
    window.scrollTo(0, pdfReturnScroll);
  }
  document.getElementById('pdf-viewer-close').addEventListener('click', closePdfViewer);
  pdfDialog.addEventListener('click', event => {
    if (event.target === pdfDialog) closePdfViewer();
  });
  pdfDialog.addEventListener('cancel', event => {
    event.preventDefault();
    closePdfViewer();
  });
  document.addEventListener('click', event => {
    const link = event.target.closest('a.pdf, a.pdf-viewer-open');
    if (!link || link.id === 'pdf-viewer-direct') return;
    event.preventDefault();
    const card = link.closest('article');
    const label = card?.querySelector('h3')?.textContent.trim() || 'Cambridge PDF';
    const type = link.classList.contains('mark-scheme') || link.closest('.mark-scheme') ? 'Mark scheme' : 'Question paper';
    openPdfViewer(link, `${label} · ${type}`);
  });

  function addPreview(box, images) {
    const preview = box.querySelector('.ai-context-preview');
    preview.replaceChildren();
    if (!images.length) {
      preview.hidden = true;
      return;
    }
    const heading = document.createElement('p');
    heading.textContent = images.length === 1 ? `${images[0].source} page image sent to the model:` : `All ${images.length} QP/MS PDF page images sent to the model:`;
    preview.append(heading);
    images.forEach((image, index) => {
      const figure = document.createElement('figure');
      const img = document.createElement('img');
      img.src = image.dataUrl;
      img.alt = `${image.source} PDF page ${image.pageNumber} included as image context`;
      const caption = document.createElement('figcaption');
      caption.textContent = `${image.source} · PDF page ${image.pageNumber}`;
      figure.append(img, caption);
      preview.append(figure);
    });
    preview.hidden = false;
  }
  async function markAnswer(card, box) {
    const settings = readSettings();
    if (!settings.model) {
      box.querySelector('.ai-status').textContent = 'Enter the LiteLLM model name in AI Answer Mode settings first.';
      return;
    }
    const answer = box.querySelector('.ai-student-answer').value.trim();
    if (!answer) {
      box.querySelector('.ai-status').textContent = 'Enter your answer first.';
      return;
    }
    const button = box.querySelector('.ai-mark-button');
    const status = box.querySelector('.ai-status');
    const result = box.querySelector('.ai-response');
    const mode = box.querySelector('.ai-context-mode').value;
    button.disabled = true;
    status.textContent = 'Preparing question context…';
    result.hidden = true;
    addPreview(box, []);
    let stage = 'Preparing question context';
    try {
      const endpoint = `${apiBaseUrl(settings.apiBaseUrl)}/chat/completions`;
      const qpLink = getPdfLink(card, 'a.pdf:not(.mark-scheme)');
      const msLink = getPdfLink(card, 'a.pdf.mark-scheme');
      if (!qpLink) throw new Error('This question has no question-paper PDF link.');
      if (!msLink) throw new Error('This question has no mark-scheme PDF link.');
      stage = 'Loading the question paper and mark scheme';
      status.textContent = `${stage}…`;
      const [qp, ms] = await Promise.all([loadPdf(qpLink, 'question paper'), loadPdf(msLink, 'mark scheme')]);
      stage = mode === 'text' ? 'Extracting PDF text' : 'Rendering PDF images';
      status.textContent = `${stage}…`;
      const ref = card.querySelector('h3')?.textContent.trim() || 'Cambridge question';
      const subject = card.querySelector('.focus')?.innerText.trim() || '';
      let contextText = '';
      let images = [];
      if (mode === 'text') {
        const onProgress = message => { status.textContent = message; };
        const [qpText, msText] = await Promise.all([
          extractPdfText(qp.pdf, 'Question paper', onProgress),
          extractPdfText(ms.pdf, 'Mark scheme', onProgress),
        ]);
        contextText = `Complete question paper (${qp.pdf.numPages} PDF pages; selected question starts on PDF page ${qp.page}):\n${qpText}\n\nComplete mark scheme (${ms.pdf.numPages} PDF pages; selected question starts on PDF page ${ms.page}):\n${msText}`;
      } else if (mode === 'page') {
        const [qpImage, msImage] = await Promise.all([
          renderPage(qp.pdf, qp.page),
          renderPage(ms.pdf, ms.page),
        ]);
        images = [
          { dataUrl: qpImage, source: 'Question paper', pageNumber: qp.page },
          { dataUrl: msImage, source: 'Mark scheme', pageNumber: ms.page },
        ];
      } else {
        for (const [source, documentInfo] of [['Question paper', qp], ['Mark scheme', ms]]) {
          for (let pageNumber = 1; pageNumber <= documentInfo.pdf.numPages; pageNumber++) {
            const dataUrl = await renderPage(documentInfo.pdf, pageNumber);
            images.push({ dataUrl, source, pageNumber });
          }
        }
      }
      addPreview(box, images);
      const userText = `Question reference: ${ref}\nTopic classification: ${subject}\n\n${contextText || 'Question paper and mark scheme are supplied as PDF page image(s). The question paper contains the question; the mark scheme contains the official marking guidance.'}\n\nStudent answer:\n${answer}`;
      const content = [{ type: 'text', text: userText }];
      images.forEach(image => content.push(
        { type: 'text', text: `${image.source}, PDF page ${image.pageNumber}:` },
        { type: 'image_url', image_url: { url: `data:image/jpeg;base64,${dataUrlToBase64(image.dataUrl)}` } },
      ));
      stage = 'Sending the answer to LiteLLM';
      status.textContent = `${stage}…`;
      const response = await fetchLiteLLM(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          model: settings.model,
          messages: [
            { role: 'system', content: settings.systemPrompt || DEFAULT_PROMPT },
            { role: 'user', content: mode === 'text' ? userText : content },
          ],
        }),
      });
      stage = 'Reading the LiteLLM response';
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(`LiteLLM returned HTTP ${response.status}. ${payload.error?.message || response.statusText || 'Check the server response.'}`);
      const text = payload.choices?.[0]?.message?.content;
      if (!text) throw new Error('LiteLLM returned an empty answer.');
      result.textContent = Array.isArray(text) ? text.map(part => part.text || '').join('\n') : text;
      result.hidden = false;
      status.textContent = 'Marked using the question paper and mark scheme. Check the feedback against the official mark scheme.';
    } catch (error) {
      status.textContent = `${stage} failed: ${error.message || 'Unknown error.'}`;
    } finally {
      button.disabled = false;
    }
  }

  // Keep refresh/back navigation anchored to the page's last intentional scroll position.
  if ('scrollRestoration' in history) history.scrollRestoration = 'manual';
  let scrollSaveTimer;
  function saveScroll() {
    sessionStorage.setItem(SCROLL_KEY, String(window.scrollY));
  }
  window.addEventListener('scroll', () => {
    clearTimeout(scrollSaveTimer);
    scrollSaveTimer = setTimeout(saveScroll, 80);
  }, { passive: true });
  document.addEventListener('click', event => {
    if (event.target.closest('a.pdf, .pdf-viewer, .inline-pdf-toggle summary')) saveScroll();
  }, true);
  window.addEventListener('pagehide', saveScroll);
  window.addEventListener('pageshow', event => {
    const navigation = performance.getEntriesByType('navigation')[0];
    const shouldRestore = event.persisted || navigation?.type === 'reload' || navigation?.type === 'back_forward';
    if (!shouldRestore) return;
    const savedY = Number(sessionStorage.getItem(SCROLL_KEY));
    if (!Number.isFinite(savedY)) return;
    requestAnimationFrame(() => window.scrollTo(0, savedY));
    setTimeout(() => window.scrollTo(0, savedY), 120);
    setTimeout(() => window.scrollTo(0, savedY), 500);
  });
})();
