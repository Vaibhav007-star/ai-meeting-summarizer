import { TurnsTrajectory3D } from '/static/js/turns3d.js';

let scene3d = null;
let samples = [];

function esc(s) {
  return String(s ?? '').replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
}

async function init() {
  scene3d = new TurnsTrajectory3D(
    document.getElementById('turns3d'),
    (msg) => { document.getElementById('hover3d').textContent = msg; }
  );

  const [m, samp] = await Promise.all([
    fetch('/api/metrics').then((r) => r.json()),
    fetch('/api/samples').then((r) => r.json()),
  ]);

  samples = samp;
  document.getElementById('kpiTrain').textContent = m.train_dialogues.toLocaleString();
  document.getElementById('kpiTest').textContent = m.test_dialogues.toLocaleString();
  document.getElementById('kpiTurns').textContent = `${m.avg_turns_per_meeting} avg turns/meeting`;
  document.getElementById('kpiR1').textContent = m.rouge1_f1.toFixed(4);
  document.getElementById('kpiR2').textContent = m.rouge2_f1.toFixed(4);

  const list = document.getElementById('sampleList');
  list.innerHTML = samples.slice(0, 60).map((s, i) => `
    <button type="button" class="sample-btn" data-idx="${i}">
      <div style="font-family:var(--font-mono);font-size:11px;color:var(--cyan)">${s.speakers.join(', ')}</div>
      <div style="font-size:12.5px;margin-top:3px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${esc(s.ground_truth)}</div>
    </button>
  `).join('');

  list.querySelectorAll('.sample-btn').forEach((b) => {
    b.addEventListener('click', () => loadSample(Number(b.dataset.idx), b));
  });

  document.getElementById('sumBtn').addEventListener('click', runCustom);
  document.getElementById('themeBtn').addEventListener('click', () => {
    const cur = document.documentElement.getAttribute('data-theme');
    document.documentElement.setAttribute('data-theme', cur === 'dark' ? 'light' : 'dark');
  });

  if (samples.length) loadSample(0, list.querySelector('.sample-btn'));
}

function loadSample(idx, btn) {
  document.querySelectorAll('.sample-btn').forEach((b) => b.classList.remove('active'));
  btn?.classList.add('active');
  const s = samples[idx];
  document.getElementById('dialogueBox').value = s.dialogue;
  document.getElementById('predBox').innerHTML = `<strong>Extractive Summary:</strong> ${esc(s.predicted)}`;
  const gt = document.getElementById('gtBox');
  gt.style.display = 'block';
  gt.innerHTML = `<strong>Reference Summary (ROUGE-1 ${s.rouge1}):</strong> ${esc(s.ground_truth)}`;
  renderActions(s.action_items);
  scene3d.renderTurns(s.turns);
}

async function runCustom() {
  const dialogue = document.getElementById('dialogueBox').value;
  const res = await fetch('/api/summarize', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ dialogue, top_n: 3 }),
  }).then((r) => r.json());

  document.getElementById('gtBox').style.display = 'none';
  document.getElementById('predBox').innerHTML = `<strong>Extractive Summary:</strong> ${esc(res.summary)}`;
  renderActions(res.action_items);
  scene3d.renderTurns(res.turns);
}

function renderActions(items) {
  document.getElementById('actionList').innerHTML = (items || []).map((a) => `
    <div class="action-item"><strong>${esc(a.speaker)}:</strong> ${esc(a.item)}</div>
  `).join('') || '<div style="font-size:12px;color:var(--text-faint)">No explicit action commitments detected.</div>';
}

init();
