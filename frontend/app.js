/* ── Config ──────────────────────────────────────────────────────────────── */
const API = 'http://localhost:8000/api/v1';

/* ── State ───────────────────────────────────────────────────────────────── */
let habits       = [];   // summary list from /habits/summary
let activeId     = null; // currently selected habit id
let deleteTarget = null; // {id, name} pending deletion

/* ── Helpers ─────────────────────────────────────────────────────────────── */
const $ = id => document.getElementById(id);

function todayISO() {
  return new Date().toLocaleDateString('en-CA'); // YYYY-MM-DD in local time
}

function fmtDate(iso) {
  // "2026-08-19" -> "19 Aug 2026"
  const [y, m, d] = iso.split('-');
  const months = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
  return `${parseInt(d)} ${months[parseInt(m) - 1]} ${y}`;
}

function freqLabel(f) {
  return { daily: 'daily', weekly: 'weekly', monthly: 'monthly' }[f] ?? f;
}

// Circumference of the progress ring (r=48 in detail, r=11 in mini)
const CIRC_DETAIL = 2 * Math.PI * 48;  // ≈ 301.6
const CIRC_MINI   = 2 * Math.PI * 11;  // ≈ 69.1

function setRingDetail(pct) {
  const fill = $('ringFill');
  const arc  = Math.min(pct, 1) * CIRC_DETAIL;
  fill.setAttribute('stroke-dasharray', `${arc} ${CIRC_DETAIL}`);
  $('ringCenter').textContent = Math.round(Math.min(pct, 1) * 100) + '%';
}

function setMiniRing(svgEl, pct) {
  const prog = svgEl.querySelector('.ring-prog');
  if (!prog) return;
  const arc = Math.min(pct, 1) * CIRC_MINI;
  prog.setAttribute('stroke-dasharray', `${arc} ${CIRC_MINI}`);
  // colour: done = accent, in-progress = muted green, empty = surface
  if (pct >= 1)       prog.style.stroke = 'var(--accent)';
  else if (pct > 0)   prog.style.stroke = 'var(--accent-light)';
  else                prog.style.stroke = 'var(--border)';
}

function toast(msg, duration = 2200) {
  const el = document.createElement('div');
  el.className = 'toast-msg';
  el.textContent = msg;
  $('toastContainer').appendChild(el);
  requestAnimationFrame(() => {
    requestAnimationFrame(() => el.classList.add('show'));
  });
  setTimeout(() => {
    el.classList.remove('show');
    setTimeout(() => el.remove(), 250);
  }, duration);
}

/* ── API calls ───────────────────────────────────────────────────────────── */
async function apiFetch(path, opts = {}) {
  const res = await fetch(API + path, {
    headers: { 'Content-Type': 'application/json' },
    ...opts,
  });
  if (!res.ok) {
    let detail = `${res.status}`;
    try { detail = (await res.json()).detail ?? detail; } catch {}
    throw new Error(detail);
  }
  if (res.status === 204) return null;
  return res.json();
}

const apiGet    = path          => apiFetch(path);
const apiPost   = (path, body)  => apiFetch(path, { method: 'POST',   body: JSON.stringify(body) });
const apiPatch  = (path, body)  => apiFetch(path, { method: 'PATCH',  body: JSON.stringify(body) });
const apiDelete = path          => apiFetch(path, { method: 'DELETE' });

/* ── Sidebar rendering ───────────────────────────────────────────────────── */
function renderSidebar() {
  const list  = $('habitList');
  const empty = $('listEmpty');
  // Remove existing items (but keep the empty placeholder node)
  list.querySelectorAll('.habit-item').forEach(n => n.remove());

  if (habits.length === 0) {
    empty.style.display = '';
    return;
  }
  empty.style.display = 'none';

  habits.forEach(h => {
    const item = document.createElement('div');
    item.className = 'habit-item' + (h.id === activeId ? ' active' : '') + (h.today_done ? ' done' : '');
    item.dataset.id = h.id;

    // Mini SVG ring (r=11, cx/cy=13)
    const miniSvg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    miniSvg.setAttribute('viewBox', '0 0 26 26');
    miniSvg.setAttribute('width', '26');
    miniSvg.setAttribute('height', '26');
    miniSvg.classList.add('item-ring');

    const bgCirc = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
    bgCirc.setAttribute('cx', '13'); bgCirc.setAttribute('cy', '13'); bgCirc.setAttribute('r', '11');
    bgCirc.classList.add('ring-bg');

    const progCirc = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
    progCirc.setAttribute('cx', '13'); progCirc.setAttribute('cy', '13'); progCirc.setAttribute('r', '11');
    progCirc.setAttribute('transform', 'rotate(-90 13 13)');
    progCirc.setAttribute('stroke-dasharray', `0 ${CIRC_MINI}`);
    progCirc.classList.add('ring-prog');

    miniSvg.appendChild(bgCirc);
    miniSvg.appendChild(progCirc);

    setMiniRing(miniSvg, h.ring_pct);

    const name = document.createElement('span');
    name.className = 'item-name';
    name.textContent = h.name;

    const freq = document.createElement('span');
    freq.className = 'item-freq';
    freq.textContent = h.frequency[0]; // d / w / m

    item.appendChild(miniSvg);
    item.appendChild(name);
    item.appendChild(freq);

    item.addEventListener('click', () => selectHabit(h.id));
    list.appendChild(item);
  });
}

/* ── Load full data and refresh UI ──────────────────────────────────────── */
async function loadHabits() {
  try {
    habits = await apiGet('/habits/summary');
    renderSidebar();
    if (activeId) {
      // Re-render detail if one is selected (data may have changed)
      const still = habits.find(h => h.id === activeId);
      if (still) await loadDetail(activeId);
      else       showEmptyState();
    }
  } catch (err) {
    toast('Could not reach the API. Is the server running?');
    console.error(err);
  }
}

/* ── Habit selection ─────────────────────────────────────────────────────── */
async function selectHabit(id) {
  activeId = id;
  // Highlight sidebar
  document.querySelectorAll('.habit-item').forEach(el => {
    el.classList.toggle('active', el.dataset.id === id);
  });
  await loadDetail(id);
}

async function loadDetail(id) {
  const [habit, progress, completions] = await Promise.all([
    apiGet(`/habits/${id}`),
    apiGet(`/habits/${id}/progress`),
    apiGet(`/habits/${id}/completions`),
  ]);

  showDetailView();
  renderDetail(habit, progress, completions);
}

/* ── Detail rendering ────────────────────────────────────────────────────── */
function renderDetail(habit, progress, completions) {
  // Header
  $('detailTitle').textContent = habit.name;
  $('detailMeta').textContent  =
    `${freqLabel(habit.frequency)}  ·  target ${habit.target_count}x per period`;

  // Edit / delete wiring
  $('detailEditBtn').onclick   = () => openEditModal(habit);
  $('detailDeleteBtn').onclick = () => openDeleteModal(habit);

  // Progress ring
  setRingDetail(progress.ring_pct);
  // Ring label changes based on frequency
  $('ringLabel').textContent = habit.frequency === 'daily'   ? 'Today'
                             : habit.frequency === 'weekly'  ? 'This week'
                             : 'This month';

  // Stats
  $('statStreak').textContent  = progress.current_streak;
  $('statLongest').textContent = progress.longest_streak;
  $('statRate').textContent    = Math.round(progress.completion_rate * 100) + '%';
  $('statTotal').textContent   = completions.length;

  // Today's controls
  const today = todayISO();
  $('todaySmall').textContent = fmtDate(today);
  renderTodayControls(habit, completions, today);

  // Log
  renderLog(habit, completions, today);
}

function renderTodayControls(habit, completions, today) {
  const container = $('todayControls');
  container.innerHTML = '';

  const todayComp = completions.find(c => c.completion_date === today);
  const todayCount = todayComp?.count ?? 0;
  const done = todayCount >= habit.target_count;

  const btn = document.createElement('button');
  btn.className = 'btn-mark' + (done ? ' done' : '');
  btn.textContent = done ? 'Marked done' : 'Mark as done';

  btn.addEventListener('click', async () => {
    try {
      if (done) {
        // Unmark
        await apiDelete(`/habits/${habit.id}/complete?date=${today}`);
        toast('Unmarked');
      } else {
        // Mark
        await apiPost(`/habits/${habit.id}/complete`, { date: today, count: habit.target_count });
        toast('Logged');
      }
      await loadHabits();
    } catch (err) {
      toast(err.message);
    }
  });

  container.appendChild(btn);

  if (todayCount > 0) {
    const note = document.createElement('span');
    note.className = 'today-count-display';
    note.textContent = `${todayCount} of ${habit.target_count} logged today`;
    container.appendChild(note);
  }
}

function renderLog(habit, completions, today) {
  const tbody   = $('logBody');
  const logEmpty = $('logEmpty');
  const logTable = $('logTable');
  tbody.innerHTML = '';

  if (completions.length === 0) {
    logTable.style.display = 'none';
    logEmpty.style.display = '';
    return;
  }

  logTable.style.display = '';
  logEmpty.style.display = 'none';

  // Completions are already sorted desc by API
  completions.forEach(c => {
    const tr = document.createElement('tr');

    const tdDate = document.createElement('td');
    tdDate.textContent = fmtDate(c.completion_date);

    const tdCount = document.createElement('td');
    tdCount.textContent = `${c.count}x`;

    const tdAction = document.createElement('td');
    const unmarkBtn = document.createElement('button');
    unmarkBtn.className = 'btn-unmark';
    unmarkBtn.textContent = 'Remove';
    unmarkBtn.addEventListener('click', async () => {
      try {
        await apiDelete(`/habits/${habit.id}/complete?date=${c.completion_date}`);
        toast('Removed');
        await loadHabits();
      } catch (err) {
        toast(err.message);
      }
    });

    tdAction.appendChild(unmarkBtn);
    tr.appendChild(tdDate);
    tr.appendChild(tdCount);
    tr.appendChild(tdAction);
    tbody.appendChild(tr);
  });
}

/* ── View helpers ────────────────────────────────────────────────────────── */
function showDetailView() {
  $('emptyState').style.display  = 'none';
  $('detailView').style.display  = '';
}

function showEmptyState() {
  activeId = null;
  $('emptyState').style.display  = '';
  $('detailView').style.display  = 'none';
  document.querySelectorAll('.habit-item').forEach(el => el.classList.remove('active'));
}

/* ── Add habit modal ─────────────────────────────────────────────────────── */
function clearAddModal() {
  $('habitName').value   = '';
  $('habitDesc').value   = '';
  $('habitFreq').value   = 'daily';
  $('habitTarget').value = '1';
  $('modalError').style.display = 'none';
}

$('saveHabitBtn').addEventListener('click', async () => {
  const name = $('habitName').value.trim();
  if (!name) {
    $('modalError').textContent     = 'Name is required.';
    $('modalError').style.display   = '';
    return;
  }
  try {
    const created = await apiPost('/habits', {
      name,
      description:  $('habitDesc').value.trim() || null,
      frequency:    $('habitFreq').value,
      target_count: parseInt($('habitTarget').value) || 1,
    });
    bootstrap.Modal.getInstance($('addHabitModal')).hide();
    clearAddModal();
    await loadHabits();
    selectHabit(created.id);
    toast('Habit added');
  } catch (err) {
    $('modalError').textContent   = err.message;
    $('modalError').style.display = '';
  }
});

$('addHabitModal').addEventListener('hidden.bs.modal', clearAddModal);

/* Allow Enter key to submit add modal */
$('addHabitModal').addEventListener('keydown', e => {
  if (e.key === 'Enter') $('saveHabitBtn').click();
});

/* ── Edit habit modal ────────────────────────────────────────────────────── */
function openEditModal(habit) {
  $('editHabitId').value     = habit.id;
  $('editHabitName').value   = habit.name;
  $('editHabitDesc').value   = habit.description ?? '';
  $('editHabitFreq').value   = habit.frequency;
  $('editHabitTarget').value = habit.target_count;
  $('editModalError').style.display = 'none';
  new bootstrap.Modal($('editHabitModal')).show();
}

$('updateHabitBtn').addEventListener('click', async () => {
  const id   = $('editHabitId').value;
  const name = $('editHabitName').value.trim();
  if (!name) {
    $('editModalError').textContent   = 'Name is required.';
    $('editModalError').style.display = '';
    return;
  }
  try {
    await apiPatch(`/habits/${id}`, {
      name,
      description:  $('editHabitDesc').value.trim() || null,
      frequency:    $('editHabitFreq').value,
      target_count: parseInt($('editHabitTarget').value) || 1,
    });
    bootstrap.Modal.getInstance($('editHabitModal')).hide();
    await loadHabits();
    toast('Habit updated');
  } catch (err) {
    $('editModalError').textContent   = err.message;
    $('editModalError').style.display = '';
  }
});

$('editHabitModal').addEventListener('keydown', e => {
  if (e.key === 'Enter') $('updateHabitBtn').click();
});

/* ── Delete modal ────────────────────────────────────────────────────────── */
function openDeleteModal(habit) {
  deleteTarget = habit;
  $('deleteHabitName').textContent = habit.name;
  new bootstrap.Modal($('deleteModal')).show();
}

$('confirmDeleteBtn').addEventListener('click', async () => {
  if (!deleteTarget) return;
  try {
    await apiDelete(`/habits/${deleteTarget.id}`);
    bootstrap.Modal.getInstance($('deleteModal')).hide();
    const wasActive = activeId === deleteTarget.id;
    deleteTarget = null;
    await loadHabits();
    if (wasActive) showEmptyState();
    toast('Habit removed');
  } catch (err) {
    toast(err.message);
  }
});

/* ── Date label ──────────────────────────────────────────────────────────── */
function renderDateLabel() {
  $('todayDate').textContent = fmtDate(todayISO());
}

/* ── Boot ────────────────────────────────────────────────────────────────── */
renderDateLabel();
loadHabits();
