/* The owner's editor. Type "edit" on the page or open it with #edit.
   Changes save in this browser as you go. "Download changes" gives a zip with content.js and any new pictures or songs;
   unzip it over the site's folder and they are live. */
(() => {
const A = window.A, $ = A.$;
const BASE = JSON.stringify(window.CONTENT);
const blobs = {};                                                  // path -> Blob, for files added here

/* ---------- storage ---------- */
const db = () => new Promise((ok, no) => { let r; try { r = indexedDB.open('aiden-site', 1); } catch (e) { return no(e); } r.onupgradeneeded = () => r.result.createObjectStore('kv'); r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error); });
const kv = async (mode, fn) => { const d = await db(); return new Promise((ok, no) => { const t = d.transaction('kv', mode), q = fn(t.objectStore('kv')); t.oncomplete = () => { d.close(); ok(q && q.result); }; t.onerror = t.onabort = () => { d.close(); no(t.error); }; }); };
const used = () => { const s = JSON.stringify(A.C); return Object.keys(blobs).filter(p => s.includes(JSON.stringify(p))); };
let saveT;
const save = () => { clearTimeout(saveT); saveT = setTimeout(() => {
  const now = JSON.stringify(A.C), files = Object.fromEntries(used().map(p => [p, blobs[p]]));
  kv('readwrite', s => now === BASE ? s.delete('edits') : s.put({ base: BASE, content: now, files }, 'edits')).then(() => status(now === BASE ? 'Nothing changed yet' : 'Saved in this browser'), () => status("This browser can't save. Download your changes before you close the page."));
}, 350); };
const status = t => { const e = $('#ed-status'); if (e) e.textContent = t; };
A.editorRestore = async () => {
  const e = await Promise.race([kv('readonly', s => s.get('edits')), new Promise(r => setTimeout(r, 900))]);
  if (!e || e.content === BASE) return;                            // nothing saved, or the saved version is already live
  if (e.base !== BASE) { kv('readwrite', s => { s.put(e, 'edits-old'); return s.delete('edits'); }); setTimeout(() => A.toast('The site was updated since your last edits here. Showing the live version.', 5000), 1500); return; }
  for (const p in e.files) { blobs[p] = e.files[p]; A.files[p] = URL.createObjectURL(e.files[p]); }
  A.C = JSON.parse(e.content);
};
const addFile = (path, blob) => { blobs[path] = blob; A.files[path] = URL.createObjectURL(blob); return path; };
const stamp = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 5);

/* ---------- pictures ---------- */
const encode = (c, q) => new Promise(ok => c.toBlob(b => b && b.type === 'image/webp' ? ok(b) : c.toBlob(ok, 'image/jpeg', q), 'image/webp', q));
const picture = async (file, dir, max, thumb) => {
  const u = URL.createObjectURL(file);
  try {
    const im = await A.img(u), draw = async (m, q) => { const k = Math.min(1, m / Math.max(im.naturalWidth, im.naturalHeight)), c = document.createElement('canvas'); c.width = Math.round(im.naturalWidth * k); c.height = Math.round(im.naturalHeight * k); c.getContext('2d').drawImage(im, 0, 0, c.width, c.height); return [await encode(c, q), c.width, c.height]; };
    const id = stamp(), ext = b => b.type === 'image/webp' ? 'webp' : 'jpg', [b, w, h] = await draw(max, .88), o = { src: addFile(`media/${dir}${id}.${ext(b)}`, b), w, h };
    if (thumb) { const [t] = await draw(240, .78); o.thumb = addFile(`media/${dir}${id}-s.${ext(t)}`, t); }
    return o;
  } finally { URL.revokeObjectURL(u); }
};

/* ---------- songs: loudness for the icicles, voice/bass/air for the tiger ---------- */
const analyse = async file => {
  const AC = window.OfflineAudioContext || window.webkitOfflineAudioContext, sr = 32000;
  const buf = await new AC(1, 1, sr).decodeAudioData(await file.arrayBuffer());
  const off = new AC(3, Math.ceil(buf.duration * sr), sr), src = off.createBufferSource(), mono = off.createGain(), merge = off.createChannelMerger(3);
  src.buffer = buf; mono.channelCount = 1; mono.channelCountMode = 'explicit'; src.connect(mono);
  [[280, 3400], [35, 140], [5000, 14000]].forEach(([lo, hi], k) => { let n = mono; for (const [t, f] of [['highpass', lo], ['highpass', lo], ['lowpass', hi], ['lowpass', hi]]) { const b = off.createBiquadFilter(); b.type = t; b.frequency.value = f; n.connect(b); n = b; } n.connect(merge, 0, k); });
  merge.connect(off.destination); src.start();
  const out = await off.startRendering(), fps = 50, hop = sr / fps, n = Math.floor(out.length / hop), env = new Uint8Array(n * 3);
  for (let c = 0; c < 3; c++) {
    const d = out.getChannelData(c), e = new Float32Array(n);
    for (let i = 0; i < n; i++) { let s = 0; for (let k = i * hop; k < (i + 1) * hop; k++) s += d[k] * d[k]; e[i] = Math.sqrt(s / hop); }
    const sorted = Float32Array.from(e).sort(), top = sorted[Math.floor(n * .985)] || 1, floor = c ? 0 : sorted[Math.floor(n * .3)] * .6;
    for (let i = 0; i < n; i++) env[i * 3 + c] = 255 * Math.pow(A.clamp((e[i] - floor) / (top - floor || 1)), c === 0 ? .8 : 1);
  }
  const ch = buf.getChannelData(0), seg = Math.floor(ch.length / 240), pk = Array.from({ length: 240 }, (_, i) => { let s = 0; for (let k = i * seg; k < (i + 1) * seg; k += 4) s += ch[k] * ch[k]; return Math.sqrt(s / seg * 4); }), mx = Math.max(...pk) || 1;
  let bin = ''; for (let i = 0; i < env.length; i += 8192) bin += String.fromCharCode(...env.subarray(i, i + 8192));
  return { dur: Math.round(buf.duration * 100) / 100, fps, env: btoa(bin), peaks: pk.map(v => Math.round(v / mx * 99)) };
};

/* ---------- Spotify link -> name and picture ---------- */
const spotify = async u => {
  if (!/^https:\/\/open\.spotify\.com\/(intl-[a-z-]+\/)?(artist|track|album|playlist)\//i.test(u || '')) return null;
  try { const r = await fetch('https://open.spotify.com/oembed?url=' + encodeURIComponent(u.split('?')[0])); const d = await r.json(); return { title: d.title, image: d.thumbnail_url }; } catch (_) { return null; }
};

/* ---------- zip, stored without compression ---------- */
const crcT = Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? n >>> 1 ^ 0xedb88320 : n >>> 1; return n >>> 0; });
const crc = b => { let c = ~0; for (let i = 0; i < b.length; i++) c = crcT[(c ^ b[i]) & 255] ^ c >>> 8; return ~c >>> 0; };
const zip = files => {
  const parts = [], dir = []; let at = 0; const d = new Date(), time = d.getHours() << 11 | d.getMinutes() << 5 | d.getSeconds() >> 1, date = d.getFullYear() - 1980 << 9 | d.getMonth() + 1 << 5 | d.getDate();
  for (const [name, data] of files) {
    const n = new TextEncoder().encode(name), c = crc(data), h = new DataView(new ArrayBuffer(30)), e = new DataView(new ArrayBuffer(46));
    h.setUint32(0, 0x04034b50, true); h.setUint16(4, 20, true); h.setUint16(6, 0x800, true); h.setUint16(10, time, true); h.setUint16(12, date, true); h.setUint32(14, c, true); h.setUint32(18, data.length, true); h.setUint32(22, data.length, true); h.setUint16(26, n.length, true);
    e.setUint32(0, 0x02014b50, true); e.setUint16(4, 20, true); e.setUint16(6, 20, true); e.setUint16(8, 0x800, true); e.setUint16(12, time, true); e.setUint16(14, date, true); e.setUint32(16, c, true); e.setUint32(20, data.length, true); e.setUint32(24, data.length, true); e.setUint16(28, n.length, true); e.setUint32(42, at, true);
    parts.push(h, n, data); dir.push(e, n); at += 30 + n.length + data.length;
  }
  const size = dir.reduce((s, x) => s + (x.byteLength ?? x.length), 0), z = new DataView(new ArrayBuffer(22));
  z.setUint32(0, 0x06054b50, true); z.setUint16(8, files.length, true); z.setUint16(10, files.length, true); z.setUint32(12, size, true); z.setUint32(16, at, true);
  return new Blob([...parts, ...dir, z], { type: 'application/zip' });
};
const contentJS = () => '/* Everything on the page comes from here. Easiest way to change it: open the page and type "edit". */\nwindow.CONTENT = ' + JSON.stringify(A.C, null, 1).replace(/"peaks": \[[^\]]*\]/g, m => m.replace(/\s+/g, '')).replace(/</g, '\\u003c') + ';\n';
A.exportZip = async () => {
  const files = [['content.js', new TextEncoder().encode(contentJS())]];
  for (const p of used()) files.push([p, new Uint8Array(await blobs[p].arrayBuffer())]);
  return zip(files);
};
const download = async () => {
  const u = URL.createObjectURL(await A.exportZip()), a = document.createElement('a'); a.href = u; a.download = 'aidensanghera-changes.zip'; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 4000);
  A.toast('Unzip it over the folder on your web space. Done.', 6000);
};

/* ---------- forms ---------- */
const TODAY = () => { const d = new Date(); return new Date(d - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 10); };
const F = {
  profile: [['name', 'Name'], ['handle', 'Handle'], ['headline', 'Headline'], ['location', 'Location'], ['bio', 'Intro line', 'area'], ['email', 'Email', 'email'], ['stats', 'Numbers', 'pairs', ['Number', 'Label']], ['portrait', 'Portrait', 'image', { max: 1200 }], ['cover', 'Backstage photo', 'image', { max: 1600 }]],
  music: [['title', 'Title'], ['sub', 'Description'], ['date', 'Date', 'date'], ['audio', 'Song file', 'audio'], ['link', 'Or a Spotify, SoundCloud or YouTube link', 'url'], ['cover', 'Cover', 'pic', { max: 900, dir: '' }]],
  photos: [['title', 'Caption'], ['alt', 'What the photo shows, for people who can\'t see it', 'area']],
  top8: [['link', 'Spotify link (fills in the rest)', 'url'], ['name', 'Artist'], ['image', 'Picture address', 'url']],
  blog: [['title', 'Title'], ['date', 'Date', 'date'], ['image', 'Picture', 'pic', { max: 1600, dir: 'blog-' }], ['text', 'Post', 'paras']],
  listen: [['title', 'Heading'], ['sub', 'Line under it'], ['links', 'Links', 'pairs', ['Platform', 'https://…']]],
  subscribe: [['title', 'Heading'], ['sub', 'Line under it'], ['label', 'Word after the number'], ['url', 'Google Sheet web app address (ends in /exec)', 'url']],
};
const el = (tag, props = {}, ...kids) => { const e = document.createElement(tag); for (const k in props) k.startsWith('on') ? e.addEventListener(k.slice(2), props[k]) : k in e && k !== 'list' ? e[k] = props[k] : e.setAttribute(k, props[k]); e.append(...kids.filter(k => k != null)); return e; };
let renderT;
const changed = what => { clearTimeout(renderT); renderT = setTimeout(() => { const y = scrollY; A.render(); if (what === 'photos') A.flash.reset(); scrollTo({ top: y, behavior: 'instant' }); }, 260); save(); };
const pick = (accept, multiple, cb) => { const i = el('input', { type: 'file', accept, multiple }); i.addEventListener('change', () => i.files.length && cb([...i.files])); i.click(); };

const field = (o, [k, label, type = 'text', opt], what, redo) => {
  if (type === 'pairs') {
    const box = el('div', { className: 'pairs' }), rows = o[k] = o[k] || [];
    const draw = () => { box.replaceChildren(...rows.map((r, i) => el('div', { className: 'pair' }, ...[0, 1].map(c => el('input', { value: r[c] || '', placeholder: opt[c], ariaLabel: opt[c], oninput: e => { r[c] = e.target.value.trim(); changed(what); } })), el('button', { type: 'button', textContent: 'Remove', onclick: () => { rows.splice(i, 1); draw(); changed(what); } }))), el('button', { type: 'button', textContent: 'Add a row', onclick: () => { rows.push(['', '']); draw(); } })); };
    draw(); return el('fieldset', {}, el('legend', { textContent: label }), box);
  }
  if (type === 'image' || type === 'pic') {
    const get = () => type === 'image' ? o[k]?.src : o[k], im = el('img', { alt: '', src: A.mediaURL(get()) || '' }); im.hidden = !get();
    const set = v => { if (type === 'image') o[k] = v ? { ...o[k], src: v } : null; else o[k] = v; im.src = v ? A.mediaURL(v) : ''; im.hidden = !v; changed(what); };
    return el('div', { className: 'filebox' }, el('b', { textContent: label }), im, el('button', { type: 'button', textContent: 'Choose picture', onclick: () => pick('image/*', false, async ([f]) => { try { set((await picture(f, opt.dir ?? '', opt.max)).src); } catch (_) { A.toast("That file isn't a picture this browser can read."); } }) }), type === 'pic' ? el('button', { type: 'button', textContent: 'Remove', onclick: () => set('') }) : null);
  }
  if (type === 'audio') {
    const s = el('span', { textContent: o[k] ? `${o[k].split('/').pop()}${o.dur ? ', ' + A.fmtTime(o.dur) : ''}` : 'No file yet' });
    return el('div', { className: 'filebox' }, el('b', { textContent: label }), s, el('button', { type: 'button', textContent: 'Choose song', onclick: () => pick('audio/*', false, async ([f]) => {
      s.textContent = 'Listening to it once…';
      try { const a = await analyse(f), ext = (f.name.match(/\.(\w{2,4})$/) || [, 'mp3'])[1].toLowerCase(); Object.assign(o, a, { audio: addFile(`media/song-${stamp()}.${ext}`, f) }); if (/^New song$/.test(o.title)) o.title = f.name.replace(/\.\w+$/, ''); if (f.size > 15e6) A.toast('That file is over 15 MB. An MP3 or M4A loads much faster.', 5000); redo?.(); changed(what); }
      catch (_) { s.textContent = "This browser can't read that file. Try an MP3 or M4A."; }
    }) }), o[k] ? el('button', { type: 'button', textContent: 'Remove', onclick: () => { ['audio', 'env', 'peaks', 'dur', 'fps'].forEach(x => delete o[x]); o.audio = ''; redo?.(); changed(what); } }) : null);
  }
  const area = type === 'area' || type === 'paras', v = type === 'paras' ? (o[k] || []).join('\n\n') : o[k] ?? '';
  const inp = el(area ? 'textarea' : 'input', { value: v, ...(area ? { rows: type === 'paras' ? 8 : 2 } : { type }) });
  inp.addEventListener('input', () => { o[k] = type === 'paras' ? inp.value.split(/\n\s*\n/).map(x => x.trim()).filter(Boolean) : inp.value.trim(); changed(what); });
  if (k === 'link') inp.addEventListener('change', async () => { const s = await spotify(inp.value); if (!s) return; if (what === 'top8') { o.name = s.title || o.name; o.image = s.image || o.image; } else { if (!o.cover && s.image) o.cover = s.image; if (/^New song$/.test(o.title) && s.title) o.title = s.title; } redo?.(); changed(what); });
  return el('label', {}, el('b', { textContent: label }), inp, type === 'paras' ? el('small', { textContent: 'Leave an empty line between paragraphs.' }) : null);
};

const list = (what, fresh, name, max = 999) => {
  const box = el('div'), arr = () => A.C[what]; let open = -1;
  const draw = () => {
    box.replaceChildren(
      arr().length < max ? el('button', { type: 'button', className: 'add', textContent: { music: 'Add a song', photos: 'Add photos', top8: 'Add an artist', blog: 'Write a post' }[what], onclick: () => {
        if (what === 'photos') return pick('image/*', true, async fs => { let n = 0; for (const f of fs.reverse()) { try { status(`Adding ${++n} of ${fs.length}…`); arr().unshift({ ...await picture(f, 'photos/', 1600, true), title: '', alt: '' }); } catch (_) {} } draw(); changed(what); });
        what === 'top8' ? arr().push(fresh()) : arr().unshift(fresh()); open = what === 'top8' ? arr().length - 1 : 0; draw(); changed(what);
      } }) : '',
      ...arr().map((o, i) => {
        const mv = d => () => { const a = arr(), j = i + d; if (j < 0 || j >= a.length) return; [a[i], a[j]] = [a[j], a[i]]; open = j; draw(); changed(what); };
        return el('details', { open: i === open, ontoggle: e => { if (e.target.open) open = i; } },
          el('summary', {}, o.thumb ? el('img', { src: A.mediaURL(o.thumb), alt: '' }) : '', el('span', { textContent: name(o, i) })),
          ...F[what].map(f => field(o, f, what, draw)),
          el('p', { className: 'row' }, el('button', { type: 'button', textContent: 'Move up', disabled: !i, onclick: mv(-1) }), el('button', { type: 'button', textContent: 'Move down', disabled: i === arr().length - 1, onclick: mv(1) }), el('button', { type: 'button', className: 'del', textContent: 'Delete', onclick: () => { if (confirm(`Delete "${name(o, i)}"?`)) { arr().splice(i, 1); open = -1; draw(); changed(what); } } })));
      }));
  };
  draw(); return box;
};
const form = (what, o = A.C[what]) => el('div', {}, ...F[what].map(f => field(o, f, what)));

/* ---------- password: keeps visitors out of the editor. It protects nothing on the server. ---------- */
const sha = async s => [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(s)))].map(b => b.toString(16).padStart(2, '0')).join('');
let pass = false;
const lockForm = () => {
  const a = el('input', { type: 'password', autocomplete: 'new-password' }), b = el('input', { type: 'password', autocomplete: 'new-password' });
  return el('div', {}, el('label', {}, el('b', { textContent: 'New password' }), a), el('label', {}, el('b', { textContent: 'Again' }), b), el('button', { type: 'button', textContent: 'Set password', onclick: async () => {
    if (a.value !== b.value) return A.toast("The two passwords don't match.");
    if (!a.value) { A.C.editLock = null; save(); return A.toast('Password removed'); }
    if (!window.crypto?.subtle) return A.toast('This only works on the https address of the site.');
    const salt = [...crypto.getRandomValues(new Uint8Array(16))].map(x => x.toString(16).padStart(2, '0')).join(''); A.C.editLock = { salt, hash: await sha(salt + a.value) }; pass = true; a.value = b.value = ''; save(); A.toast('Password set. It applies once you upload the changes.', 4500);
  } }), el('small', { textContent: 'Asked for before the editor opens. Leave both empty to remove it.' }));
};
const askPassword = () => new Promise(ok => {
  const i = el('input', { type: 'password', autocomplete: 'current-password', required: true }), d = el('dialog', { id: 'pw' }, el('form', { method: 'dialog', onsubmit: async e => { e.preventDefault(); const k = A.C.editLock; if (await sha(k.salt + i.value) === k.hash) { pass = true; d.close(); ok(true); } else { i.value = ''; d.querySelector('b').textContent = 'Wrong password, try again'; i.focus(); } } }, el('label', {}, el('b', { textContent: 'Password' }), i), el('button', { className: 'btn', textContent: 'Open editor' })));
  d.addEventListener('close', () => { d.remove(); ok(pass); }); document.body.append(d); d.showModal();
});

/* ---------- panel ---------- */
const close = () => { $('#editor')?.remove(); document.body.classList.remove('editing'); A.fit(); };
const openEditor = async () => {
  if ($('#editor')) return;
  if (A.C.editLock && !pass && !await askPassword()) return;
  const C = A.C; C.legal = C.legal || [];
  const sec = (t, body) => el('details', { className: 'sec', name: 'ed' }, el('summary', { textContent: t }), body);
  const p = el('aside', { id: 'editor', ariaLabel: 'Edit the page' },
    el('header', {}, el('h2', { textContent: 'Edit' }), el('p', { id: 'ed-status', role: 'status', textContent: JSON.stringify(C) === BASE ? 'Nothing changed yet' : 'Saved in this browser' }), el('button', { type: 'button', textContent: 'Close', onclick: close })),
    el('div', { className: 'body' },
      sec('Profile', form('profile', C)),
      sec('Music', list('music', () => ({ id: 'm' + stamp(), title: 'New song', sub: '', date: TODAY(), cover: '', audio: '', link: '' }), o => o.title || 'Untitled')),
      sec('Photos', list('photos', null, (o, i) => o.title || `Photo ${i + 1}`)),
      sec('Top 8', el('div', {}, field(C, ['top8Title', 'Heading'], 'top8t'), list('top8', () => ({ name: 'New artist', link: '', image: '' }), (o, i) => `${i + 1}. ${o.name}`, 8))),
      sec('Blog', list('blog', () => ({ title: 'New post', date: TODAY(), image: '', text: [] }), o => o.title || 'Untitled')),
      sec('Streaming links', form('listen')), sec('Subscribers', form('subscribe')),
      sec('Impressum', field(C, ['legal', 'Impressum and privacy text', 'paras'], 'legal')), sec('Password', lockForm())),
    el('footer', {}, el('button', { type: 'button', className: 'btn', textContent: 'Download changes', onclick: download }), el('button', { type: 'button', textContent: 'Start over', onclick: async () => { if (!confirm('Throw away all your changes and go back to the live version?')) return; A.C = JSON.parse(BASE); try { await kv('readwrite', s => s.delete('edits')); } catch (_) {} A.render(); A.flash.reset(); close(); openEditor(); } })));
  document.body.append(p); document.body.classList.add('editing'); A.fit(); p.querySelector('summary').focus();
};
let typed = '';
addEventListener('keydown', e => {
  if (e.ctrlKey || e.metaKey || e.altKey || e.target.closest?.('input,textarea,select,dialog')) return;
  typed = (typed + (e.key.length === 1 ? e.key.toLowerCase() : ' ')).slice(-4); if (typed === 'edit') { typed = ''; openEditor(); }
});
const byHash = () => { if (location.hash === '#edit') { try { history.replaceState(null, '', location.pathname); } catch (_) {} openEditor(); } };
addEventListener('hashchange', byHash); A.openEditor = openEditor; setTimeout(byHash, 600);
})();
