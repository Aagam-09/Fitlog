/* FitLog — workout.js */

let workoutId = null;
  document.getElementById('workout-date').textContent = new Date().toLocaleDateString('en-US',{weekday:'long',year:'numeric',month:'long',day:'numeric'});

  async function loadWorkout() {
    document.getElementById('workout-loading').style.display='flex';
    document.getElementById('workout-content').style.display='none';
    try {
      const w = await api('GET','/api/workout/today');
      workoutId = w.id;
      renderWorkout(w);
    } catch(e) {
      showToast('Failed to load workout','error');
    }
    document.getElementById('workout-loading').style.display='none';
    document.getElementById('workout-content').style.display='block';
  }

  function renderWorkout(w) {
    const r = w.routine;
    document.getElementById('workout-name').textContent = r.name || "Today's Workout";
    document.getElementById('workout-notes').textContent = r.notes || '';

    const badge = document.getElementById('workout-badge');
    const doneBtn = document.getElementById('done-btn');
    const banner = document.getElementById('status-banner');
    if (w.completed) {
      badge.textContent='✓ Completed'; badge.className='badge badge-green';
      doneBtn.disabled=true; doneBtn.textContent='✓ Completed';
      banner.className='status-banner done';
      document.getElementById('status-icon').textContent='✅';
      document.getElementById('status-title').textContent='Workout completed!';
      document.getElementById('status-sub').textContent='Great work. You earned XP and kept your streak alive 🔥';
    } else {
      badge.textContent='Pending'; badge.className='badge badge-orange';
      doneBtn.disabled=false; doneBtn.textContent='✓ Mark as Done';
      banner.className='status-banner pending';
      document.getElementById('status-icon').textContent='⏳';
      document.getElementById('status-title').textContent='Workout pending';
      document.getElementById('status-sub').textContent='Complete this workout to earn XP and maintain your streak';
    }

    // Warm-up
    document.getElementById('warmup-list').innerHTML = (r.warmup||[]).map(e =>
      `<div class="wm-item"><span class="wm-dot" style="background:var(--accent);"></span><span>${escHtml(e.name)}</span><span class="text-muted text-xs" style="margin-left:auto;">${e.duration}</span></div>`
    ).join('') || '<div class="text-muted text-sm">No warm-up specified</div>';

    // Exercises
    document.getElementById('exercise-list').innerHTML = (r.exercises||[]).map(e => {
      const det = e.type==='cardio' ? `${e.duration||'—'} min` : `${e.sets} sets × ${e.reps}`;
      const typeCol = e.type==='cardio'?'badge-orange':'badge-blue';
      return `<div class="ex-item">
        <div class="ex-name">${escHtml(e.name)}</div>
        <div class="ex-meta">
          <span class="badge ${typeCol}" style="font-size:.68rem;">${e.type}</span>
          <span>${det}</span>
          <span>· ${escHtml(e.target_muscles)}</span>
          ${e.equipment&&e.equipment!=='none'?`<span>· 🏋 ${e.equipment.replace('_',' ')}</span>`:''}
        </div>
      </div>`;
    }).join('') || '<div class="text-muted text-sm">No exercises</div>';

    // Cool-down
    document.getElementById('cooldown-list').innerHTML = (r.cooldown||[]).map(e =>
      `<div class="wm-item"><span class="wm-dot" style="background:var(--accent3);"></span><span>${escHtml(e.name)}</span><span class="text-muted text-xs" style="margin-left:auto;">${e.duration}</span></div>`
    ).join('') || '<div class="text-muted text-sm">No cool-down specified</div>';
  }

  async function markDone() {
    const btn = document.getElementById('done-btn');
    btn.disabled=true; btn.textContent='…';
    try {
      const d = await api('POST',`/api/workout/${workoutId}/complete`);
      showToast('Workout complete! +50 XP 💪');
      if (d.new_badges?.length) handleNewBadges(d.new_badges);
      if (d.streak >= 3) showToast(`🔥 ${d.streak}-day workout streak!`,'info');
      await loadWorkout();
    } catch(e) {
      showToast(e.message,'error');
      btn.disabled=false; btn.textContent='✓ Mark as Done';
    }
  }

  async function regenerateWorkout() {
    const btn = document.getElementById('regen-btn');
    btn.disabled=true; btn.textContent='Generating…';
    document.getElementById('workout-loading').style.display='flex';
    document.getElementById('workout-content').style.display='none';
    try {
      const w = await api('POST',`/api/workout/${workoutId}/regenerate`);
      workoutId = w.id; renderWorkout(w);
      showToast('New workout generated!');
    } catch(e) { showToast(e.message,'error'); }
    document.getElementById('workout-loading').style.display='none';
    document.getElementById('workout-content').style.display='block';
    btn.disabled=false; btn.textContent='↻ Generate New Workout';
  }

  loadWorkout();
