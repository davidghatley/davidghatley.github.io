// 3060-recipes: pick a recipe, see how far past the card its weights go and what the recipe gained over stock.
// Every row is read from content/recipes.json (the 3060-recipes README table and each recipe's own files).
const CSS = `
.pv-3060{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.1fr);gap:24px;align-items:start;color:var(--ink);font:400 13px/20px var(--font-sans)}
.pv-3060 *{box-sizing:border-box}
.pv-3060.is-narrow{grid-template-columns:1fr;gap:16px}
.pv-3060 .k{margin:0 0 8px;font:500 12px/16px var(--font-mono);letter-spacing:.8px;text-transform:uppercase;color:var(--ink-muted)}
.pv-3060 .list{display:grid;border-bottom:1px solid var(--ink)}
.pv-3060 button{display:grid;grid-template-columns:minmax(0,1fr) 72px 48px;gap:8px;align-items:center;height:28px;padding:0 8px;margin:0;border:0;border-top:1px solid var(--rule);border-left:2px solid transparent;background:transparent;color:var(--ink-muted);font:500 12px/16px var(--font-mono);text-align:left;cursor:pointer;border-radius:0}
.pv-3060 button:hover{color:var(--ink);background:var(--sheet)}
.pv-3060 button[aria-pressed=true]{color:var(--ink);background:var(--sheet);border-left-color:var(--accent)}
.pv-3060 button:focus-visible{outline:2px solid var(--focus);outline-offset:-2px}
.pv-3060 button span{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pv-3060 button b{font:400 16px/20px var(--font-pixel);text-align:right;color:var(--ink);-webkit-font-smoothing:none}
.pv-3060 .card{border:1px solid var(--ink);background:var(--sheet);padding:16px;display:grid;gap:12px}
.pv-3060 h3{margin:0;font:400 32px/40px var(--font-pixel);letter-spacing:0;text-transform:none;-webkit-font-smoothing:none;overflow-wrap:anywhere}
.pv-3060.is-narrow h3{font-size:16px;line-height:20px}
.pv-3060 .sub{margin:-8px 0 0;font:500 12px/16px var(--font-mono);color:var(--ink-muted)}
.pv-3060 .m{display:grid;gap:4px}
.pv-3060 .m p{margin:0;display:flex;justify-content:space-between;gap:12px;font:500 12px/16px var(--font-mono);color:var(--ink-muted)}
.pv-3060 .m p b{font-weight:500;color:var(--ink)}
.pv-3060 .bar{position:relative;height:16px;background:var(--paper);border:1px solid var(--rule)}
.pv-3060 .bar i{position:absolute;top:0;bottom:0;left:0;transition:width .5s steps(8)}
.pv-3060 .bar .s{background:var(--ink)}
.pv-3060 .bar .t{background:var(--accent)}
.pv-3060 .bar .card12{left:auto;width:2px;background:var(--vermilion);top:-4px;bottom:-4px;transition:left .5s steps(8)}
.pv-3060 .how{margin:0;font:400 13px/20px var(--font-sans);color:var(--ink);min-height:40px}
.pv-3060 .src{margin:0;font:500 12px/16px var(--font-mono);color:var(--ink-muted)}
@media (prefers-reduced-motion:reduce){.pv-3060 .bar i{transition:none}}
`;
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const nf = v => v >= 1000 ? Math.round(v).toLocaleString('en-US') : String(v);
export default function mount(root, { mode, base }) {
  const st = document.createElement('style'); st.textContent = CSS; document.head.appendChild(st);
  const el = document.createElement('div'); el.className = 'pv-3060'; root.appendChild(el);
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const fit = () => el.classList.toggle('is-narrow', el.getBoundingClientRect().width < 620);
  const ro = new ResizeObserver(fit); ro.observe(el); fit();
  let timer = 0, alive = true;
  fetch(base + 'content/recipes.json').then(r => r.json()).then(D => {
    if (!alive) return;
    const rows = D.rows, mxP = Math.max(...rows.map(r => Math.max(r.prefill || 0, r.prefill_stock || 0)));
    el.innerHTML = `<div><p class="k">${rows.length} recipes, largest first</p><div class="list">${rows.map((r, i) =>
      `<button type="button" data-i="${i}" aria-pressed="false"><span>${esc(r.name)}</span><span>${esc(r.params)}</span><b>${r.decode}</b></button>`).join('')}</div></div>
      <div class="card" aria-live="polite"><h3></h3><p class="sub"></p>
      <div class="m"><p><span>weights against the 12 GB card</span><b class="w"></b></p><div class="bar"><i class="t wt"></i><i class="card12"></i></div></div>
      <div class="m"><p><span>decode, tok/s</span><b class="d"></b></p><div class="bar"><i class="t dt"></i><i class="s ds"></i></div></div>
      <div class="m"><p><span>prefill, tok/s</span><b class="p"></b></p><div class="bar"><i class="t pt"></i><i class="s ps"></i></div></div>
      <p class="how"></p><p class="src">Black is stock, colour is the recipe. The red line is 12 GB.</p></div>`;
    const $ = s => el.querySelector(s), btns = [...el.querySelectorAll('button')];
    let k = Math.max(0, rows.findIndex(r => r.id === 'flint'));
    function show(i) {
      k = i; const r = rows[i];
      btns.forEach((b, j) => b.setAttribute('aria-pressed', j === i ? 'true' : 'false'));
      $('h3').textContent = r.name + ' ' + r.params;
      $('.sub').textContent = r.quant + ' · ' + r.ctx + ' context' + (r.page ? '' : ' · page not on the site yet');
      // weights: a log-free scale that still shows 257 GB; the card line moves instead of the bar clipping
      const span = Math.max(24, r.gb || 0), w = r.gb ? r.gb / span * 100 : 0;
      $('.wt').style.width = w + '%'; $('.card12').style.left = (12 / span * 100) + '%';
      $('.w').textContent = r.gb ? r.gb + ' GB' : 'size not recorded';
      $('.dt').style.width = (r.decode / D.max * 100) + '%'; $('.ds').style.width = ((r.stock || 0) / D.max * 100) + '%';
      $('.d').textContent = (r.stock ? 'stock ' + r.stock + ' → ' : '') + r.decode;
      $('.pt').style.width = ((r.prefill || 0) / mxP * 100) + '%'; $('.ps').style.width = ((r.prefill_stock || 0) / mxP * 100) + '%';
      $('.p').textContent = (r.prefill_stock ? 'stock ' + nf(r.prefill_stock) + ' → ' : '') + nf(r.prefill);
      $('.how').textContent = r.how;
    }
    const stop = () => { clearInterval(timer); timer = 0; };
    btns.forEach(b => b.addEventListener('click', () => { stop(); show(+b.dataset.i); }));
    show(k);
    if (!reduce) timer = setInterval(() => show((k + 1) % rows.length), 2600);
  }).catch(() => { el.textContent = ''; });
  return () => { alive = false; clearInterval(timer); ro.disconnect(); el.remove(); st.remove(); };
}
