(() => {
  const nodes = [...document.querySelectorAll('[data-copy]')];
  const nodeMap = new Map(nodes.map(node => [node.dataset.copy, node]));
  const panel = document.getElementById('editor-panel');
  const toggle = document.getElementById('edit-text');
  const area = document.getElementById('draft-text');
  const status = document.getElementById('editor-status');
  const storageKey = 'contrails-article-draft-v2';
  const markdownNode = node => {
    if (node.nodeType === 3) return node.textContent;
    if (node.nodeType !== 1) return '';
    const text = [...node.childNodes].map(markdownNode).join('');
    if (node.tagName === 'BR') return '\n';
    if (node.tagName === 'STRONG' || node.tagName === 'B') return '**' + text + '**';
    if (node.tagName === 'EM' || node.tagName === 'I') return '*' + text + '*';
    if (node.tagName === 'CODE') return '`' + text + '`';
    if (node.tagName === 'A') return '[' + text + '](' + node.getAttribute('href') + ')';
    return text;
  };
  const makeDraft = () => '<!-- Editable article. Keep each text marker; it anchors that passage around the images and charts. -->\n\n' + nodes.map(node => {
    const heading = /^H[1-3]$/.test(node.tagName) ? '#'.repeat(Number(node.tagName[1])) + ' ' : '';
    return '<!-- text: ' + node.dataset.copy + ' -->\n' + heading + [...node.childNodes].map(markdownNode).join('').trim();
  }).join('\n\n') + '\n';
  const baseline = makeDraft();
  let currentDraft = baseline;
  const escapeHTML = text => text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  function inlineMarkdown(text) {
    const pattern = /\[([^\]]+)\]\(([^\s)]+)\)|\*\*([^*]+)\*\*|\*([^*\n]+)\*|`([^`]+)`/g;
    let result = '', last = 0, match;
    while ((match = pattern.exec(text))) {
      result += escapeHTML(text.slice(last, match.index)).replace(/\n/g, '<br>');
      if (match[1] !== undefined) {
        const url = match[2];
        result += /^(https?:\/\/|#)/i.test(url) ? '<a href="' + escapeHTML(url) + '">' + inlineMarkdown(match[1]) + '</a>' : escapeHTML(match[0]);
      } else if (match[3] !== undefined) result += '<strong>' + escapeHTML(match[3]) + '</strong>';
      else if (match[4] !== undefined) result += '<em>' + escapeHTML(match[4]) + '</em>';
      else result += '<code>' + escapeHTML(match[5]) + '</code>';
      last = pattern.lastIndex;
    }
    return result + escapeHTML(text.slice(last)).replace(/\n/g, '<br>');
  }
  function parseDraft(text) {
    const expression = /<!--\s*text:\s*([^\s]+)\s*-->\s*([\s\S]*?)(?=<!--\s*text:|$)/g;
    const parsed = new Map(); let match;
    while ((match = expression.exec(text))) {
      if (!nodeMap.has(match[1])) throw new Error('Unknown text marker: ' + match[1]);
      if (parsed.has(match[1])) throw new Error('Repeated text marker: ' + match[1]);
      const node = nodeMap.get(match[1]);
      let value = match[2].trim();
      if (/^H[1-3]$/.test(node.tagName)) value = value.replace(/^#{1,3}\s+/, '');
      parsed.set(match[1], inlineMarkdown(value));
    }
    const missing = [...nodeMap.keys()].filter(key => !parsed.has(key));
    if (missing.length) throw new Error('Keep every text marker. Missing ' + missing[0] + (missing.length > 1 ? ' and ' + (missing.length - 1) + ' more.' : '.'));
    return parsed;
  }
  function message(text, error = false) {status.textContent = text; status.classList.toggle('error', error);}
  function applyDraft(text, persist = true) {
    try {
      const parsed = parseDraft(text);
      parsed.forEach((html, key) => {nodeMap.get(key).innerHTML = html;});
      currentDraft = text;
      document.title = document.querySelector('h1').textContent;
      const words = [...document.querySelectorAll('#article [data-copy]:not(.source-note [data-copy])')].map(p => p.textContent).join(' ').trim().split(/\s+/).length;
      document.getElementById('read-time').textContent = Math.max(1, Math.ceil(words / 210)) + ' min read';
      if (persist) {
        try {localStorage.setItem(storageKey, JSON.stringify({baseline, draft:text})); message('Preview updated · saved in this browser. Download HTML to keep a portable copy.');}
        catch {message('Preview updated. Download HTML to keep your changes; browser autosave is unavailable.');}
      }
      return true;
    } catch (error) {message(error.message + ' The last valid preview is still shown.', true); return false;}
  }
  function setEditor(open) {panel.hidden = !open; document.body.classList.toggle('editing', open); toggle.setAttribute('aria-expanded', String(open)); if (open) area.focus();}
  area.value = baseline;
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey) || 'null');
    if (saved && saved.baseline === baseline && saved.draft !== baseline && applyDraft(saved.draft, false)) {
      area.value = saved.draft; message('Restored your draft from this browser. Download HTML to keep a portable copy.');
    }
  } catch {}
  toggle.addEventListener('click', () => setEditor(panel.hidden));
  document.getElementById('close-editor').addEventListener('click', () => {setEditor(false); toggle.focus();});
  let timer;
  area.addEventListener('input', () => {clearTimeout(timer); timer = setTimeout(() => applyDraft(area.value), 180);});
  function download(name, text, mime) {
    const url = URL.createObjectURL(new Blob([text], {type:mime}));
    const a = document.createElement('a'); a.href = url; a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(url), 1500);
  }
  document.getElementById('save-text').addEventListener('click', () => {
    if (applyDraft(area.value)) download('Contrails_Article.md', currentDraft, 'text/markdown;charset=utf-8');
  });
  document.getElementById('save-html').addEventListener('click', () => {
    if (!applyDraft(area.value)) return;
    const clone = document.documentElement.cloneNode(true);
    clone.querySelector('body').classList.remove('editing');
    clone.querySelector('#editor-panel').hidden = true;
    clone.querySelector('#edit-text').setAttribute('aria-expanded', 'false');
    clone.querySelector('#draft-text').textContent = '';
    clone.querySelector('#editor-status').textContent = 'Edits update this preview. Download HTML to keep a portable copy.';
    clone.querySelector('#frame').classList.remove('phone');
    clone.querySelector('#desktop').setAttribute('aria-pressed', 'true');
    clone.querySelector('#phone').setAttribute('aria-pressed', 'false');
    clone.querySelector('#lightbox').removeAttribute('open');
    clone.querySelector('#full-photo').removeAttribute('src');
    clone.querySelector('#full-photo').alt = '';
    clone.querySelector('#photo-description').textContent = '';
    download('Contrails_Substack_Edited.html', '<!doctype html>\n' + clone.outerHTML, 'text/html;charset=utf-8');
    message('Downloaded HTML includes your edits and all images. It has not been published.');
  });
  const fileInput = document.getElementById('text-file');
  document.getElementById('load-text').addEventListener('click', () => fileInput.click());
  fileInput.addEventListener('change', async () => {
    const file = fileInput.files[0]; if (!file) return;
    try {
      const text = await file.text();
      if (applyDraft(text)) {area.value = text; message('Imported text and updated the preview. Download HTML to keep the revised page.');}
    } catch {message('The text file could not be read. Your current preview is unchanged.', true);}
    fileInput.value = '';
  });
  // Delegate this click because the caption itself can be edited.
  document.addEventListener('click', event => {if (event.target.closest('a[href="#image-notes"]')) document.getElementById('image-notes').open = true;});
})();
