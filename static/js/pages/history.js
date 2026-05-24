/* FitLog — history.js */

let historyData = [];

  async function loadHistory() {
    const data = await api('GET', '/api/history');
    historyData = data;
    document.getElementById('history-loading').style.display = 'none';
    const list = document.getElementById('history-list');
    if (!data.length) {
      list.innerHTML = '<div class="empty-state"><div class="icon">📅</div><div>No history yet</div><div class="text-xs mt-1">Start logging meals to see your history here.</div></div>';
      return;
    }
    list.innerHTML = data.map(d => {
      const dateObj = new Date(d.date + 'T00:00:00');
      const dateStr = dateObj.toLocaleDateString('en-US', {weekday:'short', month:'short', day:'numeric'});
      const workoutStatus = d.workout_name
        ? `${d.workout_completed ? '✓' : '○'} ${d.workout_name.split('—')[0].trim()}`
        : 'No workout';
      return `
        <div class="day-card" id="card-${d.date}" onclick="loadDetail('${d.date}')">
          <div class="flex-between">
            <div class="day-date">${dateStr}</div>
            <span class="badge ${d.workout_completed ? 'badge-green' : 'badge-orange'}" style="font-size:0.7rem;">
              ${d.workout_completed ? '✓ Done' : d.workout_name ? 'Pending' : 'No workout'}
            </span>
          </div>
          <div class="day-meta">
            🍽 ${d.meal_count} meal${d.meal_count !== 1 ? 's' : ''} &nbsp;·&nbsp;
            🔥 ${d.total_calories.toLocaleString()} kcal
            ${d.workout_name ? ' &nbsp;·&nbsp; 💪 ' + d.workout_name.split('—')[0].trim() : ''}
          </div>
        </div>`;
    }).join('');
  }

  async function loadDetail(dateStr) {
    // Highlight selected
    document.querySelectorAll('.day-card').forEach(c => c.classList.remove('active'));
    document.getElementById('card-' + dateStr)?.classList.add('active');

    const panel = document.getElementById('detail-panel');
    panel.style.display = 'block';
    document.getElementById('detail-content').innerHTML = '<div class="loading-state"><div class="spinner"></div> Loading…</div>';

    const d = await api('GET', `/api/history/${dateStr}`);
    const dateObj = new Date(dateStr + 'T00:00:00');
    document.getElementById('detail-date').textContent = dateObj.toLocaleDateString('en-US', {weekday:'long', month:'long', day:'numeric', year:'numeric'});

    let html = '';

    // Meals
    html += `<div class="text-xs text-muted" style="text-transform:uppercase;letter-spacing:.1em;margin-bottom:.5rem;">Meals</div>`;
    if (d.meals.length) {
      html += d.meals.map(m => `
        <div class="detail-meal">
          <span>${m.description}</span>
          <span class="detail-cal">${m.calories > 0 ? m.calories + ' kcal' : '?'}</span>
        </div>`).join('');
      html += `<div class="flex-between mt-2" style="font-size:.88rem;">
        <span class="text-muted">Total</span>
        <span class="font-syne fw-700">${d.total_calories.toLocaleString()} / ${d.target_calories.toLocaleString()} kcal</span>
      </div>`;
      const pct = Math.min(d.total_calories / d.target_calories * 100, 200);
      html += `<div class="progress-wrap mt-1 mb-3"><div class="progress-bar ${pct > 115 ? 'over' : pct > 90 ? 'warn' : ''}" style="width:${Math.min(pct,100)}%"></div></div>`;
    } else {
      html += '<p class="text-muted text-sm mb-3">No meals logged.</p>';
    }

    // Workout
    html += `<div class="text-xs text-muted" style="text-transform:uppercase;letter-spacing:.1em;margin-bottom:.5rem;">Workout</div>`;
    if (d.workout) {
      const r = d.workout.routine;
      html += `<div class="font-syne fw-700 mb-1" style="font-size:.95rem;">${r.name || 'Workout'}</div>`;
      html += `<div class="text-sm text-muted mb-2" style="font-style:italic;">${r.notes || ''}</div>`;
      if (r.exercises?.length) {
        html += r.exercises.map(e => `
          <div class="ex-item">
            <strong>${e.name}</strong>
            <span class="text-muted"> — ${e.type === 'cardio' ? (e.duration||'') + ' min' : e.sets + ' × ' + e.reps}</span>
          </div>`).join('');
      }
      html += `<div class="mt-2"><span class="badge ${d.workout.completed ? 'badge-green' : 'badge-orange'}">${d.workout.completed ? '✓ Completed' : 'Not completed'}</span></div>`;
    } else {
      html += '<p class="text-muted text-sm">No workout recorded.</p>';
    }

    document.getElementById('detail-content').innerHTML = html;
  }

  function closeDetail() {
    document.getElementById('detail-panel').style.display = 'none';
    document.querySelectorAll('.day-card').forEach(c => c.classList.remove('active'));
  }

  loadHistory();
