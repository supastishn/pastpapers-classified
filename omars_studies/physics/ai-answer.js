(function () {
  const DEFAULT_PROMPT = `You are a Cambridge IGCSE Chemistry examiner helping a student. Use the supplied question-paper context to assess the student's answer where possible. Give a clear, scientifically accurate explanation, identify correct points, correct misconceptions, and say when the question or mark scheme context is insufficient. Do not invent a mark scheme or marks that are not visible.`;
  const SETTINGS_KEY = 'omarsStudies.aiSettings.v1';

  const DEFAULT_API_BASE = 'http://localhost:4000/v1';
  const dialog = document.getElementById('ai-settings');
  const form = document.getElementById('ai-settings-form');
  const apiInput = document.getElementById('ai-api-base');
  const modelInput = document.getElementById('ai-model');
  const promptInput = document.getElementById('ai-system-prompt');
  const status = document.getElementById('ai-connection-status');
  let pdfjsPromise;
  function settings() { try { return JSON.parse(localStorage.getItem(SETTINGS_KEY) || '{}'); } catch { return {}; } }
  function base(value) {
    let url; try { url = new URL((value || DEFAULT_API_BASE).trim()); } catch { throw Error('Enter a valid LiteLLM API URL.'); }
    if (!['http:', 'https:'].includes(url.protocol) || url.username || url.password) throw Error('Use an http:// or https:// URL without credentials.');
    url.search = ''; url.hash = ''; url.pathname = url.pathname.replace(/\/+$/, '').replace(/\/chat\/completions$/, '') || '/v1';
    return url.href.replace(/\/$/, '');
  }
  function openSettings() { const s = settings(); apiInput.value = s.apiBaseUrl || DEFAULT_API_BASE; modelInput.value = s.model || ''; promptInput.value = s.systemPrompt || DEFAULT_PROMPT; status.textContent = ''; dialog.showModal?.() || dialog.setAttribute('open', ''); }
  function closeSettings() { dialog.close?.() || dialog.removeAttribute('open'); }
  document.getElementById('ai-settings-open').addEventListener('click', openSettings);
  document.getElementById('ai-settings-cancel').addEventListener('click', closeSettings);
  dialog.addEventListener('click', e => { if (e.target === dialog) closeSettings(); });
  form.addEventListener('submit', e => { e.preventDefault(); try { localStorage.setItem(SETTINGS_KEY, JSON.stringify({ apiBaseUrl: base(apiInput.value), model: modelInput.value.trim(), systemPrompt: promptInput.value.trim() || DEFAULT_PROMPT })); closeSettings(); } catch (err) { status.textContent = err.message; } });
  document.getElementById('ai-test-connection').addEventListener('click', async e => { e.target.disabled = true; status.textContent = 'Testing LiteLLM connection…'; try { const r = await fetch(`${base(apiInput.value)}/models`, { signal: AbortSignal.timeout(10000) }); const p = await r.json().catch(() => ({})); if (!r.ok) throw Error(`LiteLLM returned HTTP ${r.status}.`); status.textContent = `Connected to LiteLLM. ${Array.isArray(p.data) ? p.data.length : 0} model(s) available.`; } catch (err) { status.textContent = err.message || 'Could not connect.'; } finally { e.target.disabled = false; } });
  function loadPdfJs() { if (!pdfjsPromise) pdfjsPromise = import('https://cdn.jsdelivr.net/npm/pdfjs-dist@4.10.38/build/pdf.min.mjs').then(p => { p.GlobalWorkerOptions.workerSrc = 'https://cdn.jsdelivr.net/npm/pdfjs-dist@4.10.38/build/pdf.worker.min.mjs'; return p; }); return pdfjsPromise; }
  function linkInfo(card, selector) { const link = card.querySelector(selector); if (!link) return null; const url = new URL(link.href); const m = url.hash.match(/page=(\d+)/i); url.hash = ''; return { url: url.href, page: m ? Number(m[1]) : 1 }; }
  async function loadPdf(info) { const p = await loadPdfJs(); const pdf = await p.getDocument({ url: info.url }).promise; return { pdf, page: Math.min(Math.max(info.page, 1), pdf.numPages) }; }
  async function pageText(pdf, n) { const p = await pdf.getPage(n); const c = await p.getTextContent(); return c.items.map(i => i.str).join(' ').replace(/\s+/g, ' ').trim(); }
  async function allText(pdf, progress) { const out = []; for (let n = 1; n <= pdf.numPages; n++) { progress(`Extracting page ${n} of ${pdf.numPages}…`); out.push(`PDF page ${n}:\n${await pageText(pdf, n) || 'No extractable text.'}`); } return out.join('\n\n'); }
  async function image(pdf, n) { const p = await pdf.getPage(n), v = p.getViewport({ scale: Math.min(1200 / p.getViewport({ scale: 1 }).width, 1.6) }), c = document.createElement('canvas'); c.width = Math.ceil(v.width); c.height = Math.ceil(v.height); await p.render({ canvasContext: c.getContext('2d'), viewport: v }).promise; const d = c.toDataURL('image/jpeg', .78); c.width = c.height = 0; return d; }
  function id(card) { return card.querySelector('h3')?.textContent.trim() || ''; }
  function addControls(card) { if (card.querySelector('.ai-answer-box')) return; const b = document.createElement('button');
    b.type = 'button';
    b.className = 'question-done-button';
    b.addEventListener('click', () => toggleSolved(card));
    const start = document.createElement('button');
    start.type = 'button';
    start.className = 'shorts-start';
    start.textContent = '▶ Start Shorts here';
    start.onclick = () => openShorts(card);
    card.prepend(b, start);
    paintProgress(card);
    const box = document.createElement('div'); box.className = 'ai-answer-box'; box.innerHTML = `<details class="ai-details"><summary>AI Answer Mode</summary><div class="ai-content"><label>Question context<select class="ai-context-mode"><option value="text">Text from both complete PDFs</option><option value="page">Images of the QP and MS pages</option><option value="whole">Images of both complete PDFs</option></select></label><label>Your answer<textarea class="ai-student-answer" rows="4" placeholder="Type your answer here"></textarea></label><button type="button" class="ai-mark-button">Check my answer</button><p class="ai-status" role="status" aria-live="polite"></p><div class="ai-response" hidden></div></div></details>`; card.append(box); box.querySelector('.ai-mark-button').addEventListener('click', () => answerWithMarkScheme(card, box)); }
  async function answer(card, box) { const s = settings(), a = box.querySelector('.ai-student-answer').value.trim(), st = box.querySelector('.ai-status'), out = box.querySelector('.ai-response'), button = box.querySelector('.ai-mark-button'); if (!s.model) { st.textContent = 'Enter the LiteLLM model name in AI Answer Mode settings first.'; return; } if (!a) { st.textContent = 'Enter your answer first.'; return; } button.disabled = true; out.hidden = true; try { const info = linkInfo(card); if (!info) throw Error('No question-paper PDF is available for this entry.'); st.textContent = 'Loading question paper…'; const q = await loadPdf(info), mode = box.querySelector('.ai-context-mode').value, ref = id(card); let text = '', images = []; if (mode === 'text') text = await allText(q.pdf, x => { st.textContent = x; }); else if (mode === 'page') images = [{ n: q.page, data: await image(q.pdf, q.page) }]; else for (let n = 1; n <= q.pdf.numPages; n++) images.push({ n, data: await image(q.pdf, n) }); const user = `Question reference: ${ref}\n${text || 'The question paper is supplied as page image(s).'}\n\nStudent answer:\n${a}`; const content = [{ type: 'text', text: user }]; images.forEach(x => content.push({ type: 'text', text: `Question paper PDF page ${x.n}:` }, { type: 'image_url', image_url: { url: `data:image/jpeg;base64,${x.data.slice(x.data.indexOf(',') + 1)}` } })); st.textContent = 'Sending the answer to LiteLLM…'; const r = await fetch(`${base(s.apiBaseUrl)}/chat/completions`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ model: s.model, messages: [{ role: 'system', content: s.systemPrompt || DEFAULT_PROMPT }, { role: 'user', content: mode === 'text' ? user : content }] }) }); const p = await r.json().catch(() => ({})); if (!r.ok) throw Error(`LiteLLM returned HTTP ${r.status}. ${p.error?.message || ''}`); const result = p.choices?.[0]?.message?.content; if (!result) throw Error('LiteLLM returned an empty answer.'); out.textContent = Array.isArray(result) ? result.map(x => x.text || '').join('\n') : result; out.hidden = false; st.textContent = 'Answer checked using the Chemistry question paper.'; } catch (e) { st.textContent = e.message || 'Could not check the answer.'; } finally { button.disabled = false; } }
  async function answerWithMarkScheme(card, box) {
    const s = settings(), a = box.querySelector('.ai-student-answer').value.trim();
    const st = box.querySelector('.ai-status'), out = box.querySelector('.ai-response'), button = box.querySelector('.ai-mark-button');
    if (!s.model) { st.textContent = 'Enter the LiteLLM model name in AI Answer Mode settings first.'; return; }
    if (!a) { st.textContent = 'Enter your answer first.'; return; }
    button.disabled = true; out.hidden = true;
    try {
      const qpInfo = linkInfo(card, 'a.pdf:not(.mark-scheme)'), msInfo = linkInfo(card, 'a.pdf.mark-scheme');
      if (!qpInfo || !msInfo) throw Error('Question paper or mark-scheme PDF is unavailable for this entry.');
      st.textContent = 'Loading question paper and mark scheme…';
      const [qp, ms] = await Promise.all([loadPdf(qpInfo), loadPdf(msInfo)]);
      const mode = box.querySelector('.ai-context-mode').value, ref = id(card);
      let text = '', images = [];
      if (mode === 'text') {
        const progress = x => { st.textContent = x; };
        const [qtext, mtext] = await Promise.all([allText(qp.pdf, progress), allText(ms.pdf, progress)]);
        text = `Complete question paper (question starts on page ${qp.page}):\\n${qtext}\\n\\nComplete mark scheme:\\n${mtext}`;
      } else if (mode === 'page') {
        images = [{ source: 'Question paper', page: qp.page, data: await image(qp.pdf, qp.page) },
          { source: 'Mark scheme', page: ms.page, data: await image(ms.pdf, ms.page) }];
      } else {
        for (const [source, doc] of [['Question paper', qp], ['Mark scheme', ms]])
          for (let n = 1; n <= doc.pdf.numPages; n++) images.push({ source, page: n, data: await image(doc.pdf, n) });
      }
      const user = `Question reference: ${ref}\\n${text || 'Question paper and mark scheme are supplied as page images.'}\\n\\nStudent answer:\\n${a}`;
      const content = [{ type: 'text', text: user }];
      images.forEach(x => content.push({ type: 'text', text: `${x.source}, PDF page ${x.page}:` },
        { type: 'image_url', image_url: { url: `data:image/jpeg;base64,${x.data.slice(x.data.indexOf(',') + 1)}` } }));
      st.textContent = 'Sending the answer to LiteLLM…';
      const r = await fetch(`${base(s.apiBaseUrl)}/chat/completions`, { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ model: s.model, messages: [{ role: 'system', content: s.systemPrompt || DEFAULT_PROMPT },
          { role: 'user', content: mode === 'text' ? user : content }] }) });
      const p = await r.json().catch(() => ({}));
      if (!r.ok) throw Error(`LiteLLM returned HTTP ${r.status}. ${p.error?.message || ''}`);
      const result = p.choices?.[0]?.message?.content;
      if (!result) throw Error('LiteLLM returned an empty answer.');
      out.textContent = Array.isArray(result) ? result.map(x => x.text || '').join('\\n') : result;
      out.hidden = false; st.textContent = 'Answer checked using the question paper and mark scheme. Verify the feedback against the PDFs.';
    } catch (err) { st.textContent = err.message || 'Could not check the answer.'; }
    finally { button.disabled = false; }
  }
  const cards = [...document.querySelectorAll('article[data-year]')];
  cards.slice(0, 12).forEach(addControls);
  if ('IntersectionObserver' in window) {
    const observer = new IntersectionObserver(entries => entries.forEach(entry => {
      if (!entry.isIntersecting) return;
      observer.unobserve(entry.target);
      addControls(entry.target);
    }), { rootMargin: '700px 0px', threshold: 0 });
    cards.slice(12).forEach(card => observer.observe(card));
  } else cards.slice(12).forEach(addControls);
})();
