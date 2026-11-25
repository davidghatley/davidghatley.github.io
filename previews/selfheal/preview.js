// selfheal: two values that looked the same in 2016. One became a token, one faded. Which is which, before the team decides?
// Files and counts are from selfheal share/claims.json (48_files, 48_uses_before_token, v2_pair_48px, v2_pair_42px).
const FILES = ['_card.scss', '_data-table-v2-core.scss', '_modal.scss', '_pagination.scss', '_tabs.scss', '_tile.scss', '_toggle.scss', '_topnav.scss', 'demo.scss', 'interior-left-nav.scss'];
const CSS = `
.pv-selfheal{display:grid;gap:16px;color:var(--ink);font:400 13px/20px var(--font-sans)}
.pv-selfheal *{box-sizing:border-box}
.pv-selfheal .k{margin:0;font:500 12px/16px var(--font-mono);letter-spacing:.8px;text-transform:uppercase;color:var(--ink-muted)}
.pv-selfheal .tabs{display:flex;gap:8px;flex-wrap:wrap}
.pv-selfheal button{font:500 12px/16px var(--font-mono);color:var(--ink);background:transparent;border:1px solid var(--ink);padding:8px 12px;cursor:pointer;border-radius:0}
.pv-selfheal button[aria-pressed=true]{background:var(--ink);color:var(--paper)}
.pv-selfheal button:focus-visible{outline:2px solid var(--focus);outline-offset:2px}
.pv-selfheal .cols{display:grid;grid-template-columns:minmax(0,1.4fr) minmax(0,1fr);gap:16px;align-items:start}
.pv-selfheal.is-narrow .cols{grid-template-columns:1fr}
.pv-selfheal .card{border:1px solid var(--ink);background:var(--sheet);padding:12px;display:grid;gap:8px;align-content:start}
.pv-selfheal .card h3{margin:0;font:400 32px/40px var(--font-pixel);letter-spacing:0;text-transform:none;-webkit-font-smoothing:none}
.pv-selfheal .files{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 12px;font:500 12px/20px var(--font-mono)}
.pv-selfheal.is-narrow .files{grid-template-columns:1fr}
.pv-selfheal .files li{display:flex;justify-content:space-between;gap:8px;border-top:1px solid var(--rule);color:var(--ink-muted);white-space:nowrap;overflow:hidden}
.pv-selfheal .files li span{overflow:hidden;text-overflow:ellipsis}
.pv-selfheal .files code{font:inherit;color:var(--ink)}
.pv-selfheal .tok{margin:0;font:500 12px/20px var(--font-mono);border-left:2px solid var(--accent);padding-left:8px;min-height:40px}
.pv-selfheal .tok code{font:inherit;background:var(--paper);padding:2px 4px}
.pv-selfheal .card.fade{border-color:var(--rule)}
.pv-selfheal .card.fade h3{color:var(--ink-muted)}
.pv-selfheal .say{margin:0;max-width:60ch}
`;
export default function mount(root, { mode, base }) {
  const st = document.createElement('style'); st.textContent = CSS; document.head.appendChild(st);
  const el = document.createElement('div'); el.className = 'pv-selfheal'; root.appendChild(el);
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const fit = () => el.classList.toggle('is-narrow', el.getBoundingClientRect().width < 560);
  const ro = new ResizeObserver(fit); ro.observe(el); fit();
  el.innerHTML = `<p class="k">Two hand-typed values in Carbon</p>
    <div class="tabs"><button type="button" data-s="0">2016: both appear</button><button type="button" data-s="1">Jan 2018: before the token</button><button type="button" data-s="2">Feb 2018: after</button></div>
    <div class="cols"><div class="card a"><h3>48px</h3><p class="k l1"></p><ul class="files"></ul><p class="tok"></p></div>
    <div class="card b"><h3>42px</h3><p class="k l2"></p><p class="tok t2"></p></div></div>
    <p class="say" aria-live="polite"></p>`;
  const $ = s => el.querySelector(s), btns = [...el.querySelectorAll('button')];
  const S = [
    { l1: 'Mar 2016 · 4 uses · 3 files', n: 0, tok: 'No token has this value.', l2: 'Sep 2016 · 3 uses · 2 files', t2: 'No token has this value.', fade: false,
      say: 'Both values are typed by hand a few times. Nothing in the code says which one people need.' },
    { l1: 'Jan 1, 2018 · 14 uses · 10 files', n: 10, tok: 'Still no token.', l2: 'its share halves within two years', t2: 'Still no token.', fade: true,
      say: '48px keeps spreading. It is a desire path: people need a size the system does not have.' },
    { l1: 'the system caught up', n: 10, tok: '<code>$spacing-3xl</code> = 48px, added Jan 17, 2018 with the rest of the spacing scale.', l2: 'faded', t2: 'Faded. No token.', fade: true,
      say: 'The team added the token two years after the value first appeared. selfheal asks whether a tool could have known sooner.' },
  ];
  let k = 1, timer = 0;
  function show(i) {
    k = i; const s = S[i];
    btns.forEach((b, j) => b.setAttribute('aria-pressed', j === i ? 'true' : 'false'));
    $('.l1').textContent = s.l1; $('.l2').textContent = s.l2; $('.tok').innerHTML = s.tok; $('.t2').textContent = s.t2;
    $('.files').innerHTML = FILES.slice(0, s.n).map(f => `<li><span>${f}</span><code>48px</code></li>`).join('');
    $('.b').classList.toggle('fade', s.fade); $('.say').textContent = s.say;
  }
  btns.forEach(b => b.addEventListener('click', () => { clearInterval(timer); timer = 0; show(+b.dataset.s); }));
  show(1);
  if (!reduce) timer = setInterval(() => show((k + 1) % S.length), 3600);
  return () => { clearInterval(timer); ro.disconnect(); el.remove(); st.remove(); };
}
