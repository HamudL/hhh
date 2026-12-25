/* Puts the content on the page and wires everything up. */
(() => {
const A = window.A, { $, $$, esc } = A;
A.files = {};                                       // pictures and songs added in the editor, not uploaded yet
A.mediaURL = p => A.files[p] || A.asset(p || '');

const PLAY = '<svg class="a" viewBox="0 0 16 16" aria-hidden="true"><path d="M3 1l12 7-12 7z"/></svg><svg class="b" viewBox="0 0 16 16" aria-hidden="true"><path d="M2 1h4v14H2zM10 1h4v14h-4z"/></svg>';
const safe = u => /^(https?:|mailto:)/i.test(u || '') ? u : '';
const embed = u => {
  u = safe(u); let m;
  if ((m = u.match(/open\.spotify\.com\/(?:intl-[a-z-]+\/)?(track|album|playlist|episode|artist)\/([A-Za-z0-9]+)/i))) return ['Spotify', `https://open.spotify.com/embed/${m[1].toLowerCase()}/${m[2]}`, /track|episode/i.test(m[1]) ? 152 : 352];
  if (/^https?:\/\/(www\.|m\.)?soundcloud\.com\//i.test(u)) return ['SoundCloud', 'https://w.soundcloud.com/player/?url=' + encodeURIComponent(u), 166];
  if ((m = u.match(/(?:youtube\.com\/(?:watch\?(?:.*&)?v=|shorts\/|embed\/)|youtu\.be\/)([\w-]{11})/))) return ['YouTube', 'https://www.youtube-nocookie.com/embed/' + m[1], 400];
  return null;
};

A.render = () => {
  const C = A.C;
  document.title = C.name;
  /* name: one line on wide screens, two on phones */
  const small = innerWidth < 760, words = C.name.trim().split(/\s+/), lines = small && words.length > 1 ? [words[0], words.slice(1).join(' ')] : [C.name];
  $('#name').innerHTML = lines.map(() => '<span class="line"></span>').join('\n'); $('#name').setAttribute('aria-label', C.name);
  $$('#name .line').forEach((l, i) => A.melt.set(l, lines[i]));
  A.melt.set($('#headline'), C.headline); $('#headline').hidden = !C.headline;
  $('#handle').textContent = C.handle || ''; $('#place').textContent = C.location || '';
  $$('[data-mail]').forEach(a => { a.href = 'mailto:' + C.email; }); $('#mail').textContent = C.email;

  /* music */
  const first = A.player.list()[0] || C.music[0], hero = $('[data-hero]');
  $('.side.right').hidden = !first; hero.hidden = !A.player.list().length;
  if (first) { A.melt.set($('#h-title'), first.title); $('#h-sub').textContent = [first.sub, first.dur && A.fmtTime(first.dur)].filter(Boolean).join(', '); }
  $('#tracks').innerHTML = C.music.map(m => {
    const e = embed(m.link), link = safe(m.link);
    return `<article class="track" data-id="${esc(m.id)}">
      <${m.audio ? 'button type="button"' : 'h3'} class="word"></${m.audio ? 'button' : 'h3'}>
      <div class="meta">${m.cover ? `<img src="${esc(A.mediaURL(m.cover))}" alt="" width="132" height="132" loading="lazy">` : ''}
        <p>${m.sub ? `<b>${esc(m.sub)}</b><br>` : ''}${esc(A.fmtDate(m.date))}${m.dur ? `<br><span class="num">${A.fmtTime(m.dur)}</span>` : ''}</p>
        ${m.audio ? `<button type="button" class="round" data-toggle="${esc(m.id)}" data-title="${esc(m.title)}">${PLAY}</button><p class="tip">Press a letter to start from there.</p>` : ''}
        ${e ? `<button type="button" class="btn load" data-src="${esc(e[1])}" data-h="${e[2]}">Load ${e[0]} player</button>` : link ? `<a class="btn" href="${esc(link)}" target="_blank" rel="noopener">Listen</a>` : ''}
      </div></article>`;
  }).join('') || '<p class="none">No music here yet.</p>';
  $$('.track').forEach((el, k) => {
    const m = C.music[k], w = el.querySelector('.word');
    // The title is its own progress bar: letters freeze solid from left to right while the song plays.
    A.melt.set(w, m.title, { year: (i, n, rest) => {
      if (A.player.cur()?.id !== m.id || !A.progress) return Math.max(rest, 2030);
      return A.lerp(2040, A.SOLID, A.clamp(A.progress * n - i));
    } });
    if (m.audio) w.setAttribute('aria-label', `${m.title}, play from here`);
  });
  const L = C.listen || { links: [] }, links = (L.links || []).filter(l => safe(l[1]));
  $('#listen').hidden = !links.length;
  $('#listen').innerHTML = `<div><h3>${esc(L.title)}</h3><p>${esc(L.sub)}</p></div><ul>${links.map(([n, u]) => `<li><a href="${esc(u)}" target="_blank" rel="noopener" data-n="${esc(n)}"></a></li>`).join('')}</ul>`;
  $$('#listen a').forEach(a => { A.melt.set(a, a.dataset.n); a.setAttribute('aria-label', a.dataset.n + ' (opens in a new tab)'); });

  /* profile and top 8 */
  $('#bio').textContent = C.bio || '';
  const stats = (C.stats || []).map(([n, l]) => /since|seit/i.test(l) ? `${l} ${n}` : A.plural(n, l).replace(/^(\d+) /, (_, d) => d + ' '));
  $('#facts').innerHTML = [C.location, ...stats].filter(Boolean).map(s => `<span>${esc(s)}</span>`).join('') + '<span data-subs hidden></span>';
  $('#top8-title').textContent = C.top8Title || 'Top 8';
  $('#eight').innerHTML = C.top8.slice(0, 8).map((a, i) => `<li><${safe(a.link) ? `a href="${esc(a.link)}" target="_blank" rel="noopener"` : 'span'} data-k="${i}"></${safe(a.link) ? 'a' : 'span'}></li>`).join('');
  $$('#eight [data-k]').forEach((el, i) => { const a = C.top8[i]; A.melt.set(el, a.name, { year: (k, n, rest) => A.clamp(rest - 26, A.SOLID, 2012) }); if (safe(a.link)) el.setAttribute('aria-label', `${a.name} on Spotify (opens in a new tab)`.replace(/ on Spotify/, /spotify/.test(a.link) ? ' on Spotify' : '')); });
  who(-1);

  /* blog */
  $('#blog').classList.toggle('none', !C.blog.length);
  $('#blog').innerHTML = '<h2 id="blog-h"></h2>' + (C.blog.map(p => `<article class="post"><header><h3>${esc(p.title)}</h3>${p.date ? `<time datetime="${esc(p.date)}">${esc(A.fmtDate(p.date))}</time>` : ''}</header><div>${p.image ? `<img src="${esc(A.mediaURL(p.image))}" alt="" loading="lazy">` : ''}${(p.text || []).map(t => `<p>${esc(t)}</p>`).join('')}</div></article>`).join('') || '<p>No posts yet.</p>');
  // An empty blog has melted away; with posts in it the word is solid.
  A.melt.set($('#blog-h'), 'Blog', { year: () => C.blog.length ? A.SOLID : 2046 });

  /* photos, subscribe, footer */
  $('#cover').hidden = !C.cover?.src; if (C.cover?.src) { $('#cover-img').src = A.mediaURL(C.cover.src); $('#cover-img').alt = C.cover.alt || ''; }
  const S = C.subscribe || {}; $('#subscribe').hidden = !S.url; A.melt.set($('#sub-title'), S.title || 'Subscribe', { year: () => 2004 }); $('#sub-sub').textContent = S.sub || '';
  $('#foot').textContent = `© ${new Date().getFullYear()} ${C.name}`;
  const legal = C.legal || []; $('#legal-btn').hidden = !legal.length; $('#legal-text').innerHTML = legal.map(t => `<p>${esc(t)}</p>`).join('');
  A.melt.clean(); fit(); A.player.paint();
};

/* The picture next to the Top 8 is Aiden until you point at someone. */
let whoK = null;
const who = k => {
  if (k === whoK && k >= 0) return; whoK = k;
  const C = A.C, a = C.top8[k], im = $('#who-img'), src = a ? a.image : C.portrait?.src; $('#who').classList.toggle('guest', !!a);
  if (!src) { im.removeAttribute('src'); im.alt = ''; } else { im.src = a ? src : A.mediaURL(src); im.alt = a ? a.name : C.portrait.alt || C.name; }
  $('#who-cap').textContent = a ? a.name : C.handle || C.name;
};
im0(); function im0() { $('#who-img').addEventListener('error', () => { if (whoK >= 0) who(-1); }); }
$('#eight').addEventListener('pointerover', e => { const l = e.target.closest('[data-k]'); if (l && e.pointerType === 'mouse') who(+l.dataset.k); });
$('#eight').addEventListener('pointerleave', () => who(-1));
$('#eight').addEventListener('focusin', e => { const l = e.target.closest('[data-k]'); if (l && l.matches(':focus-visible')) who(+l.dataset.k); });

/* sizes */
const fit = () => {
  $$('#name .line').forEach(l => A.melt.fit(l, 620));
  $('#home').style.setProperty('--nh', $('#name').offsetHeight + 'px');
  $$('.track .word').forEach(w => A.melt.fit(w, innerHeight * .74));
  $$('#eight [data-k]').forEach(w => A.melt.fit(w, innerWidth < 760 ? 150 : 210));
  $$('#listen a').forEach(w => A.melt.fit(w, 104));
  A.melt.fit($('#blog-h'), innerHeight * .5);
  A.melt.fit($('#sub-title'), 132);
  A.melt.fit($('#mail'), 92);
};
A.fit = fit;
let fw = innerWidth, wasSmall = innerWidth < 760;
addEventListener('resize', () => { if (innerWidth === fw) return; fw = innerWidth; if (wasSmall !== (innerWidth < 760)) { wasSmall = !wasSmall; A.render(); } else fit(); });

/* clicks */
document.addEventListener('click', e => {
  const t = e.target, tg = t.closest('[data-toggle]');
  if (tg) { const id = tg.dataset.toggle, c = A.player.cur(); if (id && c && c.id !== id) { A.player.go(id); A.sound.wake(); A.player.play(); } else A.player.toggle(); return; }
  const sk = t.closest('[data-skip]'); if (sk) { A.player.skip(+sk.dataset.skip); return; }
  const w = t.closest('button.word');
  if (w) { const r = w.getBoundingClientRect(), id = w.closest('.track').dataset.id; A.sound.wake(); A.player.go(id, e.detail ? (e.clientX - r.left) / r.width : null); A.player.play(); return; }
  const ld = t.closest('.load'); if (ld) { ld.insertAdjacentHTML('afterend', `<iframe src="${esc(ld.dataset.src)}" height="${esc(ld.dataset.h)}" title="${esc(ld.textContent)}" allow="autoplay; encrypted-media; fullscreen; picture-in-picture" loading="lazy"></iframe>`); ld.remove(); return; }
  if (t.closest('#home') && !t.closest('button,a,.side') && A.tiger.over(e.clientX, e.clientY)) { A.tiger.roar = .62; A.player.toggle(); return; }
  if (t.closest('#end') && !t.closest('button,a')) { A.tiger.flash = 1; A.tiger.roar = .7; A.sound.flash(); }
});
$('#mute').addEventListener('click', e => { const on = !A.sound.muted; A.sound.mute(on); e.currentTarget.setAttribute('aria-pressed', on); e.currentTarget.setAttribute('aria-label', on ? 'Unmute' : 'Mute'); });
$('#copy').addEventListener('click', async () => { try { await navigator.clipboard.writeText(A.C.email); A.toast('Email copied'); } catch (_) { A.toast(A.C.email, 5000); } });
$('#legal-btn').addEventListener('click', () => $('#legal').showModal());
const menu = on => { document.body.classList.toggle('open', on); $('#menu').setAttribute('aria-expanded', on); $('#menu').textContent = on ? 'Close' : 'Menu'; };
$('#menu').addEventListener('click', () => menu(!document.body.classList.contains('open')));
$('#nav').addEventListener('click', () => menu(false));
addEventListener('keydown', e => { if (e.key === 'Escape') menu(false); if (e.key === ' ' && e.target === document.body) { e.preventDefault(); A.player.toggle(); } });

/* "I love monkeys": press it and one comes flying at the tiger, bouncing off the whiskers. */
const zoo = [];
$('#headline').addEventListener('click', () => {
  if (zoo.length > 11) return;
  const el = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); el.setAttribute('class', 'monkey'); el.setAttribute('aria-hidden', 'true'); el.innerHTML = '<use class="f" href="#i-monkey-fill"/><use href="#i-monkey"/>'; $('#home').append(el);
  const b = $('#headline').getBoundingClientRect(), h = $('#home').getBoundingClientRect(), k = Math.max(.42, innerWidth / 1440);
  zoo.push({ el, x: b.left + b.width * .5 - h.left, y: b.top - h.top - 10, vx: (470 + Math.random() * 330) * k, vy: -820 - Math.random() * 260, a: 0, va: 4 + Math.random() * 7, cool: 0 });
});
A.onTick(dt => {
  if (!zoo.length) { A.tiger.watch = null; return; }
  const h = $('#home').getBoundingClientRect(), T = A.tiger;
  for (const m of zoo) {
    m.vy += 1650 * dt; m.x += m.vx * dt; m.y += m.vy * dt; m.a += m.va * dt; m.cool -= dt;
    if (T.ok && T.host && m.vy > 0 && m.cool < 0) {
      const p = T.toLocal(m.x + h.left, m.y + 34 + h.top);
      for (const s of T.strings) { const dx = p[0] - s.a[0], dy = p[1] - s.a[1], q = (dx * s.tx + dy * s.ty) / s.l; if (q < .25 || q > 1.08) continue; const c = dx * s.nx + dy * s.ny; if (Math.abs(c) < 46) { T.pluck(s.i, 95 * Math.sign(s.ny)); m.vy = -760 - Math.random() * 260; m.va *= -1.2; m.cool = .25; break; } }
    }
    m.el.style.transform = `translate(${m.x - 44}px,${m.y - 44}px) rotate(${m.a}rad)`;
    if (m.y > h.height + 80 || m.x > h.width + 90) { m.el.remove(); m.dead = 1; }
  }
  for (let i = zoo.length; i--;) if (zoo[i].dead) zoo.splice(i, 1);
  const z = zoo[zoo.length - 1]; T.watch = z ? [z.x + h.left, z.y + h.top] : null;
});

/* which part of the page is behind the bar, and the lights going out over the backstage photo */
const nights = $$('[data-night]'), root = document.documentElement; let dim = -1;
A.onTick(() => {
  const n = nights.some(e => { const r = e.getBoundingClientRect(); return r.height && r.top < 40 && r.bottom > 40; });
  if (n !== A.night) { A.night = n; document.body.classList.toggle('night', n); }
  const c = $('#cover'); if (c.hidden || !A.visible(c)) return;
  const r = c.getBoundingClientRect();
  const lit = +A.ss(.12, .72, r.bottom / innerHeight).toFixed(3); if (lit !== dim) { dim = lit; c.style.setProperty('--lit', lit); }
});
document.body.addEventListener('pointermove', e => { const h = $('#home'); if (A.tiger.host === h) h.style.cursor = !e.target.closest('button,a') && A.tiger.over(e.clientX, e.clientY) ? 'pointer' : ''; }, { passive: true });

/* go */
const boot = async () => {
  try { await A.editorRestore?.(); } catch (_) {}
  A.render(); A.ice.init(); A.flash.init(); A.crowd.init(); A.start(); A.loadWeather();
  if (document.fonts?.ready) document.fonts.ready.then(fit);
  A.tiger.init(); A.frostGlass.init();
  if (location.hash.length > 1 && !/^#edit$/.test(location.hash)) document.getElementById(location.hash.slice(1))?.scrollIntoView();
};
document.readyState === 'loading' ? addEventListener('DOMContentLoaded', boot) : setTimeout(boot);
})();
