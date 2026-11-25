// 3060-recipes deep dive, under the shared dossier header (site.js): the full bench table, then how, findings, limits.
const CSS = `
.cs-3060{max-width:1000px;margin:0 auto;padding:0 0 64px;color:var(--ink);font:400 16px/24px var(--font-sans)}
.cs-3060 *{box-sizing:border-box}
.cs-3060 h2{margin:48px 0 8px;font:500 12px/16px var(--font-mono);letter-spacing:.8px;text-transform:uppercase;color:var(--ink-muted);display:flex;gap:12px;align-items:baseline}
.cs-3060 h2 .n{font:400 16px/16px var(--font-pixel);color:var(--accent)}
.cs-3060 h2:first-child{margin-top:0}
.cs-3060 p{margin:0 0 16px;max-width:70ch}
.cs-3060 figure{margin:16px 0 0;border:1px solid var(--rule);background:var(--sheet);padding:12px}
.cs-3060 figure img{display:block;max-width:100%;height:auto;margin:0 auto}
.cs-3060 figcaption,.cs-3060 .tcap{font:italic 400 14px/20px var(--font-serif);color:var(--ink-muted);margin-top:8px}
.cs-3060 .pair{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px;align-items:start}
.cs-3060 .pair figure{margin:0}
.cs-3060 .hero{margin:16px 0 0}
.cs-3060 .tw{overflow-x:auto;margin-top:8px}
.cs-3060 table{border-collapse:collapse;width:100%;min-width:640px;font:400 13px/20px var(--font-sans);font-variant-numeric:tabular-nums}
.cs-3060 th{font:500 12px/16px var(--font-mono);letter-spacing:.8px;text-transform:uppercase;color:var(--ink-muted);text-align:left;padding:8px 12px 8px 0;border-bottom:2px solid var(--ink);border-top:1px solid var(--ink)}
.cs-3060 td{padding:8px 12px 8px 0;border-bottom:1px solid var(--rule);vertical-align:top}
.cs-3060 td.v{font:400 16px/20px var(--font-pixel);white-space:nowrap;-webkit-font-smoothing:none}
.cs-3060 td.s{font:400 12px/16px var(--font-mono);color:var(--ink-muted)}
.cs-3060 td.g{color:var(--accent);font:500 12px/20px var(--font-mono)}
`;
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const nf = v => v == null ? '' : v >= 1000 ? Math.round(v).toLocaleString('en-US') : String(v);
export default async function renderCase(root, { project: p, base, opened }) {
  const style = document.createElement('style'); style.textContent = CSS; document.head.appendChild(style);
  const el = document.createElement('div'); el.className = 'cs-3060'; root.appendChild(el);
  const m = p.media, b = p.body;
  const fig = i => `<figure><img src="${base + m[i].src}" alt="${esc(m[i].alt)}" loading="lazy"><figcaption>${esc(m[i].caption)}</figcaption></figure>`;
  let D = { rows: [] };
  try { D = await (await fetch(base + 'content/recipes.json')).json(); } catch (e) {}
  const x = (a, s) => s ? (a / s).toFixed(2) + '×' : '';
  el.innerHTML = `<h2><span class="n">1</span>What it is</h2>
    <p>${esc(b[0])}</p>
    <div class="hero"><div class="pv"></div></div>
    <h2><span class="n">2</span>The bench</h2>
    <div class="tw"><table><thead><tr><th>model</th><th>weights</th><th>context</th><th>stock</th><th>decode</th><th></th><th>prefill</th><th>how</th></tr></thead><tbody>
    ${D.rows.map(r => `<tr><td>${esc(r.name)} ${esc(r.params)}<br><span class="s">${esc(r.quant)}</span></td><td class="v">${r.gb ? r.gb + ' GB' : ''}</td><td class="v">${esc(r.ctx)}</td><td class="v">${nf(r.stock)}</td><td class="v">${nf(r.decode)}</td><td class="g">${x(r.decode, r.stock)}</td><td class="v">${nf(r.prefill)}</td><td class="s">${esc(r.how)}</td></tr>`).join('')}</tbody></table></div>
    <div class="tcap">Decode and prefill in tokens a second, from the README table. Stock is the same model with stock flags. For Kintsugi it is the same build with the drafter off, and for the 3D coder it is the Q8_0 file.</div>
    <h2><span class="n">3</span>Where the speed comes from</h2>
    <p>${esc(b[1])}</p>
    <div class="pair">${fig(3)}${fig(4)}</div>
    <h2><span class="n">4</span>Findings</h2>
    <p>${esc(b[2])}</p>
    <h2><span class="n">5</span>For people and agents</h2>
    <p>${esc(b[3])}</p>
    <div class="pair">${fig(1)}${fig(2)}</div>
    <h2><span class="n">6</span>Limits</h2>
    <p>${esc(b[4])}</p>
    <h2><span class="n">7</span>Numbers and sources</h2>
    <div class="tw"><table><thead><tr><th>measure</th><th>value</th><th>source</th></tr></thead><tbody>
    ${p.spec.map(s => `<tr><td>${esc(s.label)}</td><td class="v">${esc(s.value)}</td><td class="s">${esc(s.source)}</td></tr>`).join('')}</tbody></table></div>`;
  const hero = el.querySelector('.pv'); let un = () => {};
  if (opened) hero.closest('.hero').remove(); else try { const mod = await import('./preview.js'); un = mod.default(hero, { mode: 'hero', base }) || un; } catch (e) { console.warn(e); }
  return () => { un(); el.remove(); style.remove(); };
}
