(function () {
  const dialog = document.getElementById('pdf-viewer-dialog');
  const template = document.getElementById('pdf-viewer-template');
  if (!dialog || !template) return;

  const heading = document.getElementById('pdf-viewer-heading');
  const directLink = document.getElementById('pdf-viewer-direct');
  const closeButton = document.getElementById('pdf-viewer-close');
  let dialogFrame = null;
  let returnFocus = null;
  let returnScroll = 0;

  const reader = new URL('highlight-reader.html', document.currentScript.src);
  function viewerSource(href, card, scheme) {
    const pdf = new URL(href, document.baseURI);
    if (!window.highlightQuestion || location.protocol === 'file:' ||
        !pdf.hash.startsWith('#page=') || !card) return href;
    const src = new URL(reader);
    src.searchParams.set('pdf', pdf.href);
    src.searchParams.set('ref', card.querySelector('h3').textContent.trim());
    if (scheme) src.searchParams.set('ms', '1');
    return src.href;
  }

  function openPdfViewer(link, label) {
    returnFocus = document.activeElement;
    returnScroll = window.scrollY;
    heading.textContent = label;
    dialogFrame?.remove();
    dialogFrame = template.content.querySelector('iframe').cloneNode(true);
    dialogFrame.src = viewerSource(link.href, link.closest('article'), !!link.closest('.mark-scheme'));
    directLink.href = link.href;
    directLink.before(dialogFrame);
    if (typeof dialog.showModal === 'function') dialog.showModal();
    else dialog.setAttribute('open', '');
  }

  function closePdfViewer() {
    if (!dialog.open) return;
    if (typeof dialog.close === 'function') dialog.close();
    else dialog.removeAttribute('open');
    dialogFrame?.remove();
    dialogFrame = null;
    if (returnFocus instanceof HTMLElement) returnFocus.focus({ preventScroll: true });
    window.scrollTo(0, returnScroll);
  }

  closeButton.addEventListener('click', closePdfViewer);
  dialog.addEventListener('click', event => {
    if (event.target === dialog) closePdfViewer();
  });
  dialog.addEventListener('cancel', event => {
    event.preventDefault();
    closePdfViewer();
  });

  function unloadPreview(details) {
    previewObserver?.unobserve(details);
    details.querySelector('iframe')?.remove();
  }

  const previewObserver = 'IntersectionObserver' in window
    ? new IntersectionObserver(entries => {
        entries.forEach(entry => {
          const details = entry.target;
          if (document.hidden || entry.isIntersecting || !details.open) return;
          details.open = false;
          unloadPreview(details);
        });
      }, { rootMargin: '0px', threshold: 0 })
    : null;

  function updatePreview(details) {
    if (!details.open) {
      unloadPreview(details);
      return;
    }
    if (details.querySelector('iframe')) return;
    const previewTemplate = details.querySelector('.pdf-frame-template');
    const viewer = details.querySelector('.pdf-viewer');
    if (!previewTemplate || !viewer) return;
    const frame = previewTemplate.content.querySelector('iframe').cloneNode(true);
    frame.src = viewerSource(frame.dataset.pdfSrc, details.closest('article'), details.classList.contains('mark-scheme'));
    viewer.prepend(frame);
    previewObserver?.observe(details);
  }

  // Reveal the accordion toggle even before the user interacts, like the ICT page.
  document.addEventListener('toggle', event => {
    if (event.target.matches('.inline-pdf-toggle')) updatePreview(event.target);
  }, true);

  // Build the same per-card accordions the ICT page uses from each card's PDF links.
  // Cards are initialized near the viewport to keep large pages responsive.
  function buildCardPreviews(card) {
    if (card.querySelector('.inline-pdf-toggle')) return;
    const reference = card.querySelector('h3')?.textContent.trim() || 'Cambridge PDF';
    card.querySelectorAll('a.pdf').forEach(link => {
      const isMarkScheme = link.classList.contains('mark-scheme');
      const kind = isMarkScheme ? 'mark scheme' : 'question paper';
      const href = link.getAttribute('href');
      if (!href) return;
      const pageMatch = /#page=(\d+)/.exec(href);
      const details = document.createElement('details');
      details.className = `inline-pdf-toggle ${isMarkScheme ? 'mark-scheme' : 'question-paper'}`;
      const summary = document.createElement('summary');
      summary.textContent = `Show full ${kind}${pageMatch ? ` · PDF page ${pageMatch[1]}` : ''}`;
      const viewer = document.createElement('div');
      viewer.className = 'pdf-viewer';
      const frameTemplate = document.createElement('template');
      frameTemplate.className = 'pdf-frame-template';
      const frame = document.createElement('iframe');
      frame.title = `${reference} ${kind}`;
      frame.loading = 'lazy';
      frame.dataset.pdfSrc = href;
      frameTemplate.content.append(frame);
      const openLink = document.createElement('a');
      openLink.className = 'pdf-viewer-open';
      openLink.target = '_blank';
      openLink.rel = 'noopener';
      openLink.href = href;
      openLink.textContent = `Open ${kind} in current tab ↗`;
      viewer.append(frameTemplate, openLink);
      details.append(summary, viewer);
      card.append(details);
    });
  }

  const cardObserver = 'IntersectionObserver' in window
    ? new IntersectionObserver(entries => {
        entries.forEach(entry => {
          if (!entry.isIntersecting) return;
          cardObserver.unobserve(entry.target);
          buildCardPreviews(entry.target);
        });
      }, { rootMargin: '700px 0px', threshold: 0 })
    : null;

  document.querySelectorAll('article[data-year]').forEach(card => {
    if (cardObserver) cardObserver.observe(card);
    else buildCardPreviews(card);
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
})();
