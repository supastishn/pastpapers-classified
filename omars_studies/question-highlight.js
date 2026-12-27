// Match printed labels in display coordinates, including rotated answer tables.
window.highlightQuestion = async function (page, canvas, reference, scheme) {
  const target = /\bQ(\d+)(?:\(([a-z]+)\))?(?:\(([ivx]+)\))?$/i.exec(reference.trim());
  if (!target) return;
  const [, number, part, sub] = target;
  const view = page.getViewport({scale: 1});
  const rows = [];
  for (const item of (await page.getTextContent()).items) {
    if (!item.str?.trim()) continue;
    const [x,y] = view.convertToViewportPoint(...item.transform.slice(4));
    if (y < 25 || y > view.height - 25) continue;
    let row = rows.find(r => Math.abs(r.y - y) < 2.5);
    if (!row) rows.push(row = {y, words: []});
    row.words.push({x, text:item.str.trim(), width:item.width, height:item.height || 11});
  }
  const hits = [];
  let question, letter;
  const mc = scheme && /^0620\/0?[12]\d?\//.test(reference);
  for (const {y, words} of rows.sort((a,b) => a.y-b.y)) {
    words.sort((a,b) => a.x-b.x);
    const starts = mc ? words.filter(w => w.text === number) : [words[0]];
    for (const first of starts) {
      const x = first.x;
      if (!mc && x > view.width * .26) continue;
      // PDF.js may split even a single "(ii)" across several text runs.
      let line = '', edge = x;
      const ends = [];
      for (const w of words.slice(words.indexOf(first))) {
        if (w.x-edge > (mc ? 180 : 44)) break;
        if (w.x-edge > 2) { line += ' '; ends.push(edge); }
        for (let i=0; i<w.text.length; i++) {
          line += w.text[i];
          ends.push(w.x + w.width*(i+1)/w.text.length);
        }
        edge = w.x+w.width;
        if (line.length > 65) break;
      }
      const m = /^(?:Q(?:uestion)?\s*)?(\d{1,2})?(?:\s*\.?\s*\(\s*([a-z](?:\s*[ivx])*)\s*\))?(?:\s*\(\s*([ivx](?:\s*[ivx])*)\s*\))?(?=\s|$|[A-Z])/.exec(line);
      if (!m || (!m[1] && !m[2])) continue;
      const [, n, raw, nested] = m;
      let a = raw?.replace(/\s/g,''), b = nested?.replace(/\s/g,'');
      if (mc && !/^\d+\s+[A-D]\b/.test(line)) continue;
      if (n && !a && !mc && (x > view.width*.16 || !line.slice(m[0].length).trim())) continue;
      if (n && n !== question) { question = n; letter = null; }
      if (a && !b && /^[ivx]+$/.test(a) && (sub || a.length > 1 || a !== part)) {
        b = a;
        a = null;
      }
      if (a) letter = a;
      if (question && question !== number) continue;
      if (!part && n !== number) continue;
      if (part && !sub && a !== part && !(b === part && !letter)) continue;
      if (sub && (b !== sub || (letter && letter !== part))) continue;
      hits.push({x,y,width:ends[m[0].length-1]-x,height:first.height,
        rank:(n ? 4 : 0) + (a ? 2 : 0) + (letter === part ? 1 : 0)});
    }
  }
  hits.sort((a,b) => b.rank-a.rank);
  if (!hits.length || hits[0].rank === hits[1]?.rank) return;
  const {x,y,width,height} = hits[0];
  const ctx = canvas.getContext('2d');
  ctx.save();
  ctx.scale(canvas.width/view.width,canvas.height/view.height);
  ctx.beginPath();
  ctx.roundRect(x-5,y-height-3,width+10,height+8,4);
  ctx.fillStyle = 'rgba(255,213,0,.45)';
  ctx.fill();
  ctx.strokeStyle = '#df6600';
  ctx.lineWidth = 1.6;
  ctx.stroke();
  ctx.restore();
  canvas.dataset.highlight = target[0];
  return y/view.height;
};
