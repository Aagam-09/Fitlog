/* FitLog — plan.js */

let planData = null;

async function loadPlan() {
  try {
    const d = await api('GET','/api/plan/current');
    document.getElementById('plan-loading').style.display='none';
    if (!d.has_plan) { document.getElementById('no-plan').style.display='block'; return; }
    planData = d;
    document.getElementById('plan-content').style.display='block';
    document.getElementById('plan-subtitle').textContent = `${d.plan.name} · ${d.plan.weeks}-week plan`;
    renderPlan(d);
  } catch(e) { document.getElementById('plan-loading').style.display='none'; document.getElementById('no-plan').style.display='block'; }
}

function renderPlan(d) {
  const workouts = d.workouts;
  const total = workouts.length;
  const done = workouts.filter(w=>w.completed).length;
  const pct = total?Math.round(done/total*100):0;

  document.getElementById('plan-stats').innerHTML = `
    <div class="plan-stat"><div class="plan-stat-val">${d.plan.weeks}</div><div class="text-xs text-muted text-uppercase">Weeks</div></div>
    <div class="plan-stat"><div class="plan-stat-val">${total}</div><div class="text-xs text-muted text-uppercase">Sessions</div></div>
    <div class="plan-stat"><div class="plan-stat-val">${done}</div><div class="text-xs text-muted text-uppercase">Completed</div></div>
    <div class="plan-stat"><div class="plan-stat-val text-accent">${pct}%</div><div class="text-xs text-muted text-uppercase">Progress</div></div>`;

  // Group by week
  const weeks = {};
  workouts.forEach(w=>{ if(!weeks[w.week]) weeks[w.week]=[]; weeks[w.week].push(w); });
  const weekLabels = {1:'Foundation',2:'Build',3:'Intensify',4:'Peak',5:'Deload'};

  document.getElementById('plan-weeks').innerHTML = Object.entries(weeks).map(([week,days])=>{
    const wDone = days.filter(d=>d.completed).length;
    return `<div class="plan-week">
      <div class="week-header">
        <span>Week ${week}</span>
        <span class="week-label">${weekLabels[week]||'Week '+week}</span>
        <span class="text-xs text-muted">${wDone}/${days.length} done</span>
      </div>
      <div class="week-grid">
        ${days.map(day=>{
          const exCount = day.routine?.exercises?.length||0;
          const exNames = (day.routine?.exercises||[]).slice(0,2).map(e=>e.name).join(', ');
          return `<div class="day-card ${day.completed?'completed':''}" onclick="showDayDetail(${day.id})">
            <div class="day-label">${escHtml(day.day_label)} ${day.completed?'✓':''}</div>
            <div class="day-name">${escHtml(day.routine?.name||'Workout')}</div>
            <div class="day-ex">${exCount} exercises${exNames?' · '+escHtml(exNames):''}</div>
            ${!day.completed?'<div class="text-xs text-accent mt-2">Tap to view →</div>':'<div class="text-xs text-muted mt-2">Completed ✓</div>'}
          </div>`;
        }).join('')}
      </div>
    </div>`;
  }).join('');
}

function showDayDetail(wid) {
  const w = planData.workouts.find(x=>x.id===wid);
  if(!w) return;
  document.getElementById('detail-title').textContent = w.routine?.name||'Workout';
  document.getElementById('detail-content').innerHTML = `
    <div class="text-xs text-muted mb-2" style="text-transform:uppercase;letter-spacing:.1em;">Exercises</div>
    ${(w.routine?.exercises||[]).map(e=>`
      <div class="ex-modal-item">
        <div class="ex-modal-name">${escHtml(e.name)}</div>
        <div class="ex-modal-meta">
          <span class="badge ${e.type==='cardio'?'badge-orange':'badge-blue'}" style="font-size:.68rem;">${e.type}</span>
          ${e.type==='cardio'?`${e.duration||''} min`:` ${e.sets} sets × ${e.reps}`}
          · ${escHtml(e.target_muscles)}
        </div>
      </div>`).join('')}`;
  document.getElementById('detail-actions').innerHTML = w.completed
    ? '<span class="badge badge-green">✓ Completed</span>'
    : `<button class="btn btn-primary" onclick="completePlanWorkout(${planData.plan.id},${wid})">✓ Mark as Done (+40 XP)</button>`;
  document.getElementById('detail-modal').classList.add('show');
}

async function completePlanWorkout(pid, wid) {
  await api('PUT',`/api/plan/${pid}/workout/${wid}/complete`);
  showToast('Workout done! +40 XP 💪');
  document.getElementById('detail-modal').classList.remove('show');
  const d = await api('GET','/api/plan/current');
  planData = d;
  renderPlan(d);
}

function showGenerateModal() { document.getElementById('gen-modal').classList.add('show'); }
function closeGenModal() { document.getElementById('gen-modal').classList.remove('show'); }

async function generatePlan() {
  const name = document.getElementById('p-name').value.trim() || `${document.getElementById('p-weeks').value}-Week Plan`;
  try {
    await api('POST','/api/plan/generate',{
      name, weeks:parseInt(document.getElementById('p-weeks').value),
      goal:document.getElementById('p-goal').value,
    });
    closeGenModal(); showToast('Plan generated! +30 XP 📅');
    document.getElementById('plan-content').style.display='none';
    document.getElementById('plan-loading').style.display='flex';
    await loadPlan();
  } catch(e){ showToast(e.message,'error'); }
}

document.querySelectorAll('.modal-overlay').forEach(m=>m.addEventListener('click',e=>{ if(e.target===m)m.classList.remove('show'); }));
loadPlan();
