(() => {
  const dialog = document.createElement('dialog');
  dialog.id = 'shorts';
  dialog.setAttribute('aria-label', 'Shorts mode');
  dialog.innerHTML = `
    <header><div aria-live="polite"><small></small><strong></strong></div>
      <button class="shorts-progress"></button><button aria-label="Close Shorts">✕</button></header>
    <div class="papers"><div class="sheet"></div>
      <button class="question-start" hidden><img alt=""><span></span></button>
    </div>
    <nav><button data-side="0">QP</button><button data-side="1">MS</button>
      <a target="_blank" rel="noopener"></a>
      <button aria-label="Previous question">↑</button><button aria-label="Next question">↓</button></nav>
    <footer>
      <button aria-label="Previous PDF page">‹</button>
      <span>Scroll on paper for pages, outside for questions<br>Swipe ← → to flip</span>
      <button aria-label="Next PDF page">›</button>

    </footer>`;
  document.body.append(dialog);
  const [status, close, qp, ms, prev, next, backPage, forwardPage] = dialog.querySelectorAll('button:not(.question-start)');
  const sheet = dialog.querySelector('.sheet');
  const preview = dialog.querySelector('.question-start');
  const thumbnail = preview.querySelector('img');
  let startPage, startRender;
  preview.onclick = () => {
    positions[0] = startPage;
    qp.focus({preventScroll:true});
    show(0);
  };
  const link = dialog.querySelector('a');
  const library = new URL('./pdfjs/', document.currentScript.src);
  let cards, index, side, links, generation = 0, gesture;
  let positions, lengths;
  const cache = new Map();
  const preloadRadius = 3;
  const openingPages = new Map();
  let preloadTimer, preloading = false, session = 0;

  // PDF.js can reject internal worker requests if destroyed mid-render.
  function release(entry) {
    entry.retired = true;
    if (!entry.active) entry.task.destroy().catch(console.warn);
  }

  async function draw(url, page, which, original, reference) {
    let entry;
    const currentSession = session;
    try {
      if (location.protocol === 'file:') throw new Error('Local file');
      const pdfjs = await import(new URL('pdf.min.mjs', library));
      if (!dialog.open || currentSession !== session) return null;
      pdfjs.GlobalWorkerOptions.workerSrc = new URL('pdf.worker.min.mjs', library).href;
      if (!cache.has(url)) {
        if (cache.size >= 4) {
          // Keep the active question's PDFs available for page turns and QP/MS flips.
          const currentPapers = links.filter(Boolean).map(link => link.href.split('#')[0]);
          const oldest = [...cache.keys()].find(cached => !currentPapers.includes(cached));
          release(cache.get(oldest));
          cache.delete(oldest);
        }
        cache.set(url, {task: pdfjs.getDocument({url, isEvalSupported: false}), active: 0});
      }
      entry = cache.get(url);
      entry.active++;
      const doc = await entry.task.promise.catch(error => {
        if (cache.get(url) === entry) {
          cache.delete(url);
          release(entry);
        }
        throw error;
      });

      const pdfPage = await doc.getPage(page);
      const viewport = pdfPage.getViewport({scale: 2});
      const canvas = document.createElement('canvas');
      canvas.width = viewport.width;
      canvas.height = viewport.height;
      await pdfPage.render({canvasContext: canvas.getContext('2d'), viewport}).promise;
      if (original.hash === '#page=' + page) {
        await window.highlightQuestion(pdfPage, canvas, reference, !!which)
          .catch(console.warn);
      }
      return {canvas, count:doc.numPages};
    } catch {
      return null;
    } finally {
      if (entry) {
        entry.active--;
        if (entry.retired && !entry.active) release(entry);
      }
    }
  }

  function paperLinks(card) {
    return [card.querySelector('a.pdf:not(.mark-scheme)'), card.querySelector('a.pdf.mark-scheme')];
  }

  function linkedPage(url) {
    return Number(new URLSearchParams(url.hash.slice(1)).get('page')) || 1;
  }

  function openingPage(position, retry = false) {
    const existing = openingPages.get(position);
    if (existing && !(retry && existing.failed)) return existing.promise;

    const card = cards[position];
    const [questionPaper, markScheme] = paperLinks(card);
    const original = new URL((questionPaper || markScheme).href);
    const url = new URL(original);
    url.hash = '';
    const entry = {};
    entry.promise = draw(url.href, linkedPage(original), !questionPaper, original,
      card.querySelector('h3').textContent).then(result => {
      entry.failed = !result;
      return result;
    });
    openingPages.set(position, entry);
    return entry.promise;
  }

  function preloadNearby() {
    if (document.hidden || !dialog.open || preloading || preloadTimer !== undefined) return;
    preloadTimer = setTimeout(async () => {
      preloadTimer = undefined;
      // Let the visible paper finish before starting another background render.
      if (document.hidden || !dialog.open || sheet.firstElementChild?.tagName !== 'CANVAS') return;
      for (let distance = 1; distance <= preloadRadius; distance++) {
        for (const position of [index + distance, index - distance]) {
          if (position < 0 || position >= cards.length || openingPages.has(position)) continue;
          const owner = session;
          preloading = true;
          try {
            await openingPage(position);
          } finally {
            if (owner === session) {
              preloading = false;
              preloadNearby();
            }
          }
          return;
        }
      }
    }, 0);
  }

  async function render(url, page, token) {
    const initial = side === 0 && page === startPage;
    const isOpeningPage = side === (links[0] ? 0 : 1) && page === linkedPage(links[side]);
    const load = () => isOpeningPage ? openingPage(index, true) :
      draw(url, page, side, new URL(links[side].href), dialog.querySelector('strong').textContent);
    if (startPage && !startRender) {
      const first = new URL(links[0].href);
      first.hash = '';
      const parent = dialog.querySelector('strong').textContent.match(/^.* Q\d+/)[0];
      const pending = startRender = initial ? load() :
        draw(first.href, startPage, 0, new URL('#page=' + startPage, first), parent);
      pending.then(result => {
        if (pending !== startRender || !result) return;
        thumbnail.src = result.canvas.toDataURL('image/png');
      });
    }
    const result = await (initial ? startRender : load());
    if (token !== generation) return;
    if (result) {
      lengths[side] = result.count;
      updatePages();
      result.canvas.setAttribute('aria-label', link.textContent);
      sheet.replaceChildren(result.canvas);
      preloadNearby();
    } else {
      if (initial) startRender = null;
      const frame = document.createElement('iframe');
      frame.title = link.textContent;
      frame.src = link.href;
      sheet.replaceChildren(frame);
    }
  }

  function updatePages() {
    const page = positions[side];
    const count = lengths[side];
    backPage.disabled = page <= 1;
    forwardPage.disabled = page >= count;
    link.textContent = (side ? 'MS' : 'QP') + ' · Page ' + page +
      (count ? ' / ' + count : '') + ' ↗';
  }

  function turn(delta) {
    const target = positions[side] + delta;
    if (target < 1 || target > lengths[side]) return;
    positions[side] = target;
    show(side);
  }

  function scrollByStep(delta, onPaper) {
    if (onPaper) turn(delta);
    else go(index + delta);
  }

  backPage.onclick = () => turn(-1);
  forwardPage.onclick = () => turn(1);

  function show(which) {
    if (!links[which]) return;
    side = which;
    [qp, ms].forEach((button, i) => button.setAttribute('aria-pressed', i === side));
    const url = new URL(links[side].href);
    const page = positions[side] ??= linkedPage(url);
    preview.hidden = !startPage;
    url.hash = 'page=' + page;
    link.href = url.href;
    updatePages();
    url.hash = '';
    sheet.textContent = 'Loading page…';
    render(url.href, page, ++generation);
  }

  function go(position) {
    if (position < 0 || position >= cards.length) return;
    index = position;
    for (const cached of openingPages.keys()) {
      if (Math.abs(cached - index) > preloadRadius) openingPages.delete(cached);
    }
    positions = [];
    lengths = [];
    const card = cards[index];
    links = paperLinks(card);
    startRender = null;
    thumbnail.removeAttribute('src');
    startPage = links[0] ? Number(card.dataset.questionPage) || linkedPage(links[0]) : null;
    preview.querySelector('span').textContent = card.querySelector('h3').textContent.match(/Q\d+/)[0] + ' start · Page ' + startPage;
    prev.disabled = !index;
    next.disabled = index === cards.length - 1;
    qp.disabled = !links[0];
    ms.disabled = !links[1];
    dialog.querySelector('small').textContent = (index + 1) + ' / ' + cards.length +
      (links[1] ? '' : ' · MS unavailable');
    dialog.querySelector('strong').textContent = card.querySelector('h3').textContent;
    updateStatus();
    show(links[0] ? 0 : 1);
  }

  function updateStatus() {
    if (!dialog.open) return;
    const done = isSolved(cards[index]);
    status.textContent = done ? '✓ Solved' : '○ Unsolved';
    status.setAttribute('aria-pressed', done);
    status.title = done ? 'Mark unsolved' : 'Mark solved';
  }
  status.onclick = () => toggleSolved(cards[index]);
  document.addEventListener('progresschange', updateStatus);

  // Snapshot the filtered list so marking a question doesn't interrupt review.
  window.openShorts = (start) => {
    if (dialog.open) return;
    cards = [...shortsCards.values()].filter(card => card.querySelector('a.pdf'));
    if (!cards.length) return;
    resetSession();
    dialog.showModal();
    go(start ? Math.max(0, cards.indexOf(shortsCards.get(start.dataset.search))) : 0);
  };
  shortsButton.onclick = () => openShorts();
  close.onclick = () => dialog.close();
  function resetSession() {
    generation++;
    session++;
    preloading = false;
    clearTimeout(preloadTimer);
    preloadTimer = undefined;
    openingPages.clear();
    startRender = null;
    thumbnail.removeAttribute('src');
    sheet.replaceChildren();
    gesture = null;
    cache.forEach(release);
    cache.clear();
  }
  dialog.onclose = () => {
    if (!dialog.open) resetSession();
  };
  // A suspended tab can lose both canvas pixels and PDF.js workers.
  // Keep the selected question, side and page numbers across a fresh render.
  let resumeFrame;
  function resumePaper() {
    if (!dialog.open || document.hidden || resumeFrame) return;
    const owner = session;
    resumeFrame = requestAnimationFrame(() => {
      resumeFrame = null;
      if (!dialog.open || document.hidden || session !== owner) return;
      resetSession();
      show(side);
    });
  }
  document.addEventListener('visibilitychange', resumePaper);
  window.addEventListener('pageshow', event => {
    if (event.persisted) resumePaper();
  });
  sheet.addEventListener('contextlost', resumePaper, true);

  qp.onclick = () => show(0);
  ms.onclick = () => show(1);
  prev.onclick = () => go(index - 1);
  next.onclick = () => go(index + 1);
  dialog.onkeydown = e => {
    if (e.key === 'PageDown') turn(1);
    else if (e.key === 'PageUp') turn(-1);
    else if (e.key === 'ArrowDown') scrollByStep(1);
    else if (e.key === 'ArrowUp') scrollByStep(-1);
    else if (['ArrowLeft', 'ArrowRight'].includes(e.key)) show(1 - side);
    else return;
    e.preventDefault();
  };
  // Use the starting point, even if the swipe ends beyond the page.
  function onPaper(event) {
    if (event.target === preview) {
      const rect = thumbnail.getBoundingClientRect();
      return event.clientX >= rect.left && event.clientX < rect.right &&
        event.clientY >= rect.top && event.clientY < rect.bottom;
    }
    const paper = sheet.firstElementChild;
    if (!paper) return sheet.contains(event.target);
    const box = paper.getBoundingClientRect();
    return event.clientX >= box.left && event.clientX < box.right &&
      event.clientY >= box.top && event.clientY < box.bottom;
  }

  let last = 0, distance = 0, wheelPaper;

  dialog.addEventListener('wheel', e => {
    if (e.ctrlKey) return;
    e.preventDefault();
    const now = performance.now();
    const inside = onPaper(e);
    if (now - last > 180 || inside !== wheelPaper) distance = 0;
    wheelPaper = inside;
    last = now;
    if (distance === null) return;
    distance += e.deltaY * (e.deltaMode ? 30 : 1);
    if (Math.abs(distance) >= 45) {
      scrollByStep(Math.sign(distance), wheelPaper);
      distance = null;
    }
  }, {passive: false});
  let suppressClick = false;
  dialog.onpointerdown = e => {
    suppressClick = false;
    gesture = e.isPrimary ? {id:e.pointerId, x:e.clientX, y:e.clientY, paper:onPaper(e)} : null;
    if (gesture) e.target.setPointerCapture(e.pointerId);
  };
  dialog.onpointercancel = () => { gesture = null; };
  dialog.onpointerup = e => {
    if (!gesture || gesture.id !== e.pointerId) return;
    const x = e.clientX - gesture.x, y = e.clientY - gesture.y;
    const inside = gesture.paper;
    gesture = null;
    if (Math.max(Math.abs(x), Math.abs(y)) < 40) return;
    suppressClick = true;
    if (Math.abs(y) > Math.abs(x)) scrollByStep(-Math.sign(y), inside);
    else show(1 - side);
  };
  // Swiping from a control must not activate it on release.
  dialog.addEventListener('click', e => {
    if (suppressClick && e.detail) {
      e.preventDefault();
      e.stopPropagation();
    }
    suppressClick = false;
  }, true);
})();
