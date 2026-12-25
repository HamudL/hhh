/* Packs the whole site into one HTML file, for sending around or opening without a server.
   node tools/single.mjs [output.html]                                                      */
import { readFileSync as read, writeFileSync as write, readdirSync, statSync } from 'node:fs';
import { dirname, join, extname, relative } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..'), out = process.argv[2] || join(root, 'aiden-sanghera.html');
const TYPE = { '.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.m4a': 'audio/mp4', '.mp3': 'audio/mpeg', '.wav': 'audio/wav', '.ogg': 'audio/ogg' };
const uri = p => `data:${TYPE[extname(p).toLowerCase()] || 'application/octet-stream'};base64,${read(join(root, p)).toString('base64')}`;
const walk = d => readdirSync(join(root, d)).flatMap(f => statSync(join(root, d, f)).isDirectory() ? walk(join(d, f)) : [relative(root, join(root, d, f)).replaceAll('\\', '/')]);
const script = s => s.replace(/<\/(script)/gi, '<\\/$1').replace(/<!--/g, '<\\!--');

let html = read(join(root, 'index.html'), 'utf8');
const css = read(join(root, 'css/site.css'), 'utf8').replace(/url\((["']?)\.\.\/([^)"']+)\1\)/g, (_, q, p) => `url(${uri(p)})`);
const skip = new Set(['media/share.jpg', 'media/icon.png', 'media/icon.svg', 'media/paper.webp']);
const files = Object.fromEntries(walk('media').filter(p => !skip.has(p)).map(p => [p, uri(p)]));

html = html
  .replace(/\s*<link rel="(preload|apple-touch-icon|canonical)"[^>]*>/g, '')
  .replace(/href="media\/icon\.svg"/, () => `href="${uri('media/icon.svg')}"`)
  .replace(/<link rel="stylesheet"[^>]*>/, () => `<style>${css}</style>`)
  .replace(/href="media\/([^"]+)"/g, (m, f) => files['media/' + f] ? 'href="#music"' : m)
  // Songs become blobs: browsers seek in those more reliably than in data: addresses.
  .replace('<script src="content.js"></script>', () => `<script>window.INLINE=${JSON.stringify(files)};
for(const k in INLINE)if(/^data:audio/.test(INLINE[k])){const m=INLINE[k].match(/^data:([^;]+);base64,/),b=atob(INLINE[k].slice(m[0].length)),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);INLINE[k]=URL.createObjectURL(new Blob([u],{type:m[1]}))}</script>
<script src="content.js"></script>`)
  .replace(/<script src="([^"]+)"><\/script>/g, (_, p) => `<script>${script(read(join(root, p), 'utf8'))}</script>`);

write(out, html);
console.log(`${out}  ${(html.length / 1048576).toFixed(1)} MB`);
