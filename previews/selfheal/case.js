// selfheal deep dive, under the shared dossier header: the question, what is solved, what stays open, the check.
// Bar values are from selfheal share/claims.json (multi_* keys and agent_*), named in each caption.
const CSS = `
.cs-selfheal{max-width:1000px;margin:0 auto;padding:0 0 64px;color:var(--ink);font:400 16px/24px var(--font-sans)}
.cs-selfheal *{box-sizing:border-box}
.cs-selfheal h2{margin:48px 0 8px;font:500 12px/16px var(--font-mono);letter-spacing:.8px;text-transform:uppercase;color:var(--ink-muted);display:flex;gap:12px;align-items:baseline}
.cs-selfheal h2 .n{font:400 16px/16px var(--font-pixel);color:var(--accent)}
.cs-selfheal h2 .vd{margin-left:auto;font:500 12px/16px var(--font-mono);color:var(--paper);background:var(--ink);padding:0 8px}
.cs-selfheal h2:first-child{margin-top:0}
.cs-selfheal p{margin:0 0 16px;max-width:70ch}
.cs-selfheal .hero{margin:16px 0 0}
.cs-selfheal figure{margin:16px 0 0;border:1px solid var(--rule);background:var(--sheet);padding:12px;max-width:640px}
.cs-selfheal figure img{display:block;max-width:100%;height:auto;margin:0 auto}
.cs-selfheal figcaption,.cs-selfheal .tcap{font:italic 400 14px/20px var(--font-serif);color:var(--ink-muted);margin-top:8px}
.cs-selfheal .bars{display:grid;gap:4px;margin:0}
.cs-selfheal .bars div{display:grid;grid-template-columns:minmax(0,220px) minmax(0,1fr) 88px;gap:12px;align-items:center;min-height:24px;font:500 12px/16px var(--font-mono);color:var(--ink-muted)}
.cs-selfheal .bars .tr{display:block;height:12px;background:var(--paper);border:1px solid var(--rule);min-width:0}
.cs-selfheal .bars .fl{display:block;height:100%;background:var(--accent)}
.cs-selfheal .bars .mute .fl{background:var(--ink-muted)}

.cs-selfheal .bars b{white-space:nowrap;font:400 16px/20px var(--font-pixel);color:var(--ink);text-align:right;-webkit-font-smoothing:none}
.cs-selfheal .tw{overflow-x:auto;margin-top:8px}
.cs-selfheal table{border-collapse:collapse;width:100%;min-width:560px;font:400 13px/20px var(--font-sans)}
.cs-selfheal th{font:500 12px/16px var(--font-mono);letter-spacing:.8px;text-transform:uppercase;color:var(--ink-muted);text-align:left;padding:8px 12px 8px 0;border-bottom:2px solid var(--ink);border-top:1px solid var(--ink)}
.cs-selfheal td{padding:8px 12px 8px 0;border-bottom:1px solid var(--rule);vertical-align:top}
.cs-selfheal td.v{font:400 16px/20px var(--font-pixel);-webkit-font-smoothing:none}
.cs-selfheal td.s{font:400 12px/16px var(--font-mono);color:var(--ink-muted)}
@media(max-width:560px){.cs-selfheal .bars div{grid-template-columns:minmax(0,1fr) 72px}.cs-selfheal .bars div>span:first-child{grid-column:1/-1}}
`;
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const bars = (rows, label) => `<figure><div class="bars" role="img" aria-label="${esc(label + ': ' + rows.map(r => r[0] + ' ' + r[2]).join(', '))}">${rows.map(r => `<div${r[3] ? ' class="mute"' : ''}><span>${esc(r[0])}</span><span class="tr"><span class="fl" style="width:${(r[1] * 100).toFixed(1)}%"></span></span><b>${esc(r[2])}</b></div>`).join('')}</div><figcaption>${esc(label)}</figcaption></figure>`;
export default async function renderCase(root, { project: p, base, opened }) {
  const style = document.createElement('style'); style.textContent = CSS; document.head.appendChild(style);
  const el = document.createElement('div'); el.className = 'cs-selfheal'; root.appendChild(el);
  const b = p.body;
  el.innerHTML = `<h2><span class="n">1</span>The question</h2>
    <p>${esc(b[0])}</p>
    <div class="hero"><div class="pv"></div></div>
    <h2><span class="n">2</span>Snapping a stray value<span class="vd">mostly solved</span></h2>
    <p>${esc(b[1])}</p>
    ${bars([['already a token’s value', 695 / 798, '695 / 798'], ['off the scale, nearest token right', 84 / 103, '84 / 103']], 'Drift fixes in 10 design systems. Of 798 fixes, 695 typed a value that was already a token’s value. Of the 103 off the scale, the nearest token was right for 84.')}
    <h2><span class="n">3</span>Slip or future token<span class="vd">open</span></h2>
    <p>${esc(b[2])}</p>
    ${bars([['coin flip', .5, '0.50', 1], ['on the 4px grid', .573, '0.57'], ['git history alone', .578, '0.58'], ['how common the value is', .712, '0.71'], ['both together', .747, '0.75']], 'Ranking future tokens above faded values on a held-out design system, as AUC. History adds 4 points to the snapshot, which is within the noise.')}
    <h2><span class="n">4</span>Coding agents on the whole task</h2>
    <p>${esc(b[3])}</p>
    ${bars([['Opus 5.5', .969, '96.9%'], ['Codex', .914, '91.4%'], ['my model', .897, '89.7%', 1], ['Sonnet 5.5', .844, '84.4%']], 'Share of right actions on five generated repos. Synthetic, and written by the same person as the model.')}
    <h2><span class="n">5</span>Checking the numbers</h2>
    <p>${esc(b[4])}</p>
    <h2><span class="n">6</span>Numbers and sources</h2>
    <div class="tw"><table><thead><tr><th>measure</th><th>value</th><th>source</th></tr></thead><tbody>
    ${p.spec.map(s => `<tr><td>${esc(s.label)}</td><td class="v">${esc(s.value)}</td><td class="s">${esc(s.source)}</td></tr>`).join('')}</tbody></table></div>`;
  const hero = el.querySelector('.pv'); let un = () => {};
  if (opened) hero.closest('.hero').remove(); else try { const mod = await import('./preview.js'); un = mod.default(hero, { mode: 'hero', base }) || un; } catch (e) { console.warn(e); }
  return () => { un(); el.remove(); style.remove(); };
}
