const $ = id => document.getElementById(id);

const terminal = $('terminal');
const tbody = $('tbody');
let results = [];

function buildMatrixRain(){
  const box = $('matrix');
  const chars = '01<>/{}[]() const async await fetch parser email social route proxy python js css html urllib request regex json API';
  const count = Math.floor(window.innerWidth / 18);
  for (let i = 0; i < count; i++) {
    const s = document.createElement('span');
    s.style.left = (i * 18 + Math.random() * 10) + 'px';
    s.style.animationDuration = (6 + Math.random() * 8) + 's';
    s.style.animationDelay = (-Math.random() * 9) + 's';
    let t = '';
    for (let j = 0; j < 34; j++) t += chars[Math.floor(Math.random() * chars.length)] + '\n';
    s.textContent = t;
    box.appendChild(s);
  }
}

function animateCodeDock(){
  const py = [
    'def fetch_public_page(url):',
    'html = urllib.request.urlopen(url)',
    'links = discover_contact_routes(html)',
    'return parse_email_social(html)',
    'emails = regex.findall(buffer)',
    'facebook = social_trace(buffer)'
  ];
  const jsLines = [
    'const res = await fetch(api)',
    'renderLiveTrace(packet)',
    'mergeUnique(results)',
    'downloadCSV(rows)',
    'queue.push(contactRoute)',
    'worker.sync(table)'
  ];
  const cssLines = [
    'filter: drop-shadow(0 0 12px)',
    'background: radial-gradient(...)',
    'animation: neonSweep 4s infinite',
    'border: 1px solid var(--cyan)',
    'backdrop-filter: blur(12px)',
    'text-shadow: 0 0 14px'
  ];
  setInterval(() => {
    $('pyCode').textContent = py.sort(() => Math.random() - .5).slice(0, 4).join('\n');
    $('jsCode').textContent = jsLines.sort(() => Math.random() - .5).slice(0, 4).join('\n');
    $('cssCode').textContent = cssLines.sort(() => Math.random() - .5).slice(0, 4).join('\n');
  }, 1400);
}

function log(msg, type = '') {
  const div = document.createElement('div');
  div.className = 'log ' + type;
  div.innerHTML = msg;
  terminal.appendChild(div);
  while (terminal.children.length > 90) terminal.removeChild(terminal.firstChild);
  terminal.scrollTop = terminal.scrollHeight;
}

function normLines() {
  return $('urls').value.split(/\n+/).map(x => x.trim()).filter(Boolean);
}

function escapeHtml(s) {
  return String(s || '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
}

function link(v) {
  if (!v || !v.length) return '<span style="color:#69776f">Not found</span>';
  return v.map(first => {
    const href = /^https?:\/\//i.test(first) ? first : 'https://' + first;
    return '<a target="_blank" rel="noopener" href="' + escapeHtml(href) + '">' + escapeHtml(first) + '</a>';
  }).join('<br>');
}

function render() {
  tbody.innerHTML = results.map(r => `<tr>
    <td>${escapeHtml(r.sourceUrl || r.url)}</td>
    <td>${(r.emails && r.emails.length) ? r.emails.map(e => `<a href="mailto:${escapeHtml(e)}">${escapeHtml(e)}</a>`).join('<br>') : '<span style="color:#69776f">Not found</span>'}</td>
    <td>${link(r.facebook)}</td>
    <td>${link(r.instagram)}</td>
    <td><span class="pill ${r.ok ? 'ok' : 'fail'}">${r.ok ? 'done' : 'limited'}</span><br><small style="color:#7f9288">${escapeHtml(r.method || r.error || '')}</small></td>
  </tr>`).join('');
  $('mTargets').textContent = results.length;
  $('mEmails').textContent = results.reduce((a, r) => a + (r.emails ? r.emails.length : 0), 0);
  $('mSocial').textContent = results.reduce((a, r) => a + (r.facebook ? r.facebook.length : 0) + (r.instagram ? r.instagram.length : 0), 0);
}

function downloadCSV() {
  const rows = [['source_url','emails','facebook','instagram','status','method']];
  results.forEach(r => rows.push([
    r.sourceUrl || r.url || '',
    (r.emails || []).join(' | '),
    (r.facebook || []).join(' | '),
    (r.instagram || []).join(' | '),
    r.ok ? 'done' : 'limited',
    r.method || r.error || ''
  ]));
  const csv = rows.map(row => row.map(v => `"${String(v).replace(/"/g, '""')}"`).join(',')).join('\n');
  const blob = new Blob([csv], {type:'text/csv'});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'ezuvex-haking-mode-results.csv';
  a.click();
  URL.revokeObjectURL(a.href);
}

async function runHakingMode() {
  const urls = normLines();
  if (!urls.length) {
    log('no targets supplied', 'warn');
    return;
  }

  results = [];
  render();
  $('run').disabled = true;
  $('phase').textContent = 'running';

  log('haking mode page activated inside <code>EZUVEX CONTACT EXTRACTOR</code>', 'ok');
  log('python serverless extraction core opened <code>/api/haking_extract</code>', 'ok');
  log('javascript worker prepared visual result pipeline', 'ok');
  urls.forEach(u => log('queued target <code>' + escapeHtml(u) + '</code>', 'scan'));

  try {
    const res = await fetch('/api/haking_extract', {
      method: 'POST',
      headers: {'Content-Type':'application/json'},
      body: JSON.stringify({
        urls,
        deepScan: $('deepScan').checked,
        serverMode: $('serverMode').checked
      })
    });

    const data = await res.json();
    if (!res.ok) throw new Error(data.error || 'API failed');

    results = data.results || [];
    results.forEach(r => {
      const type = r.ok ? 'ok' : 'warn';
      log('completed <code>' + escapeHtml(r.sourceUrl || r.url) + '</code> via ' + escapeHtml(r.method || 'python parser'), type);
    });
    render();
    $('phase').textContent = 'complete';
  } catch (e) {
    log('operation failed: ' + escapeHtml(e.message || e), 'bad');
    $('phase').textContent = 'error';
  } finally {
    $('run').disabled = false;
  }
}

function clearAll() {
  results = [];
  tbody.innerHTML = '';
  terminal.innerHTML = '';
  render();
  $('phase').textContent = 'standby';
  log('same-site Haking Mode reset', 'ok');
}

buildMatrixRain();
animateCodeDock();
$('run').addEventListener('click', runHakingMode);
$('csv').addEventListener('click', downloadCSV);
$('clear').addEventListener('click', clearAll);

log('same-site Haking Mode initialized', 'ok');
log('python + javascript + css matrix ready', 'ok');
log('enter public website targets and initiate extraction', '');
