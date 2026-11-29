// Build an in-chat design preview from the actual React components and stylesheet.
// No API calls, microphone access, or payment actions run inside this preview.
import fs from 'node:fs/promises';
import path from 'node:path';
import { createRequire } from 'node:module';
import { pathToFileURL, fileURLToPath } from 'node:url';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const require = createRequire(path.join(root, 'web/package.json'));
const { createServer } = await import(pathToFileURL(require.resolve('vite')));
const React = require('react');
const { renderToStaticMarkup } = require('react-dom/server');
const postcss = require('postcss');
const server = await createServer({ root: path.join(root, 'web'), server: { middlewareMode: true, hmr: false, ws: false }, appType: 'custom' });
try {
  const { ElderPage } = await server.ssrLoadModule('/src/pages/ElderPage.tsx');
  const { FamilyPage } = await server.ssrLoadModule('/src/pages/FamilyPage.tsx');
  const iconMarkup = markup => markup.replace(/<svg\b[^>]*>[\s\S]*?<\/svg>/g, svg => svg.includes('width="40"') ? '<i data-lucide="mic" aria-hidden="true"></i>' : '<i data-lucide="shield-check" aria-hidden="true"></i>');
  const elder = iconMarkup(renderToStaticMarkup(React.createElement(ElderPage)));
  const family = iconMarkup(renderToStaticMarkup(React.createElement(FamilyPage)));
  const css = postcss.parse(await fs.readFile(path.join(root, 'web/src/styles.css'), 'utf8'));
  css.walkRules(rule => {
    if (rule.parent.type === 'atrule' && /keyframes$/.test(rule.parent.name)) return;
    rule.selectors = rule.selectors.map(selector => {
      if (selector.startsWith(':root')) return selector.replace(':root', '#bolo-preview');
      if (selector.startsWith('body')) return selector.replace(/^body/, '#bolo-preview');
      return '#bolo-preview ' + selector;
    });
  });
  css.walkDecls('min-height', decl => { if (decl.value === '100vh') decl.value = '0'; });
  css.walkDecls('cursor', decl => { if (decl.value === 'pointer') decl.value = 'var(--cursor-interaction, pointer)'; });
  const fragment = `<style>\n${css.toString()}\n#bolo-preview{position:relative;isolation:isolate;overflow:hidden}\n#bolo-preview [data-screen][hidden]{display:none}\n#bolo-preview .preview-bar{display:flex;gap:10px;justify-content:center;padding:15px;flex-wrap:wrap;border-bottom:1px solid var(--border)}\n#bolo-preview .preview-bar span{font-size:12px;color:var(--muted);align-self:center;margin-right:14px}\n#bolo-preview .preview-bar button{background:transparent;border:1px solid var(--border);color:var(--primary);padding:7px 13px;border-radius:8px;font-size:13px}\n#bolo-preview .preview-bar button[aria-pressed=true]{background:var(--primary);color:var(--card)}\n#bolo-preview .debug-section{display:none}\n</style>\n<div id="bolo-preview">\n<div class="preview-bar"><span>DESIGN PREVIEW · NO LIVE PAYMENTS</span><button type="button" data-view="elder" aria-pressed="true">Voice companion</button><button type="button" data-view="family" aria-pressed="false">Family circle</button></div>\n<div data-screen="elder">${elder}</div>\n<div data-screen="family" hidden>${family}</div>\n</div>\n<script>\n(()=>{\nconst root=document.getElementById('bolo-preview');\nfunction show(view){root.querySelectorAll('[data-screen]').forEach(el=>el.hidden=el.dataset.screen!==view);root.querySelectorAll('[data-view]').forEach(el=>el.setAttribute('aria-pressed',String(el.dataset.view===view)));}\nroot.addEventListener('click',event=>{const el=event.target.closest('a,button');if(!el)return;if(el.dataset.view){show(el.dataset.view);return;}if(el.tagName==='A'){event.preventDefault();show(el.getAttribute('href')==='/family'?'family':'elder');return;}if(el.classList.contains('mic-btn')){root.querySelector('.voice-status').textContent='Open the running app to use your microphone.';return;}if(el.classList.contains('demo-btn')){root.querySelector('.voice-status').textContent='Example selected. The running app handles this conversation.';root.querySelectorAll('.demo-btn').forEach(b=>b.removeAttribute('aria-pressed'));el.setAttribute('aria-pressed','true');}});\nroot.addEventListener('submit',event=>{event.preventDefault();});\nroot.querySelector('.lang-select').addEventListener('change',()=>{root.querySelector('.voice-status').textContent='Language selected. Hindi, Marathi and English are supported in the app.';});\n})();\n</script>\n`;
  const output = path.join(root, 'output/ui/bolo-pay-classic-preview.html');
  await fs.mkdir(path.dirname(output), { recursive: true });
  await fs.writeFile(output, fragment);
  const actual=await fs.readFile(output,'utf8');
  if(actual.includes('\\"')||actual.includes('\\n'))throw new Error('Escaped fragment markup');
  if(/<svg\b/.test(actual)) throw new Error('Preview icons must use host icons');
  console.log(output);
} finally { await server.close(); }
