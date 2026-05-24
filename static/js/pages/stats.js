/* FitLog — stats.js */

let calChart, workoutChart, goalChart;

function getChartColors() {
  const t = document.documentElement.getAttribute('data-theme');
  return {
    grid: t==='light' ? 'rgba(0,0,0,0.06)' : 'rgba(255,255,255,0.05)',
    text: t==='light' ? '#718096' : '#6b7585',
    accent: t==='light' ? '#00a86b' : '#00e5a0',
    accent3: t==='light' ? '#2563eb' : '#4d9fff',
    warn: t==='light' ? '#dd6b20' : '#ffa94d',
    danger: t==='light' ? '#e53e3e' : '#ff4757',
  };
}

Chart.defaults.font.family = 'DM Sans, sans-serif';

async function loadStats() {
  try {
    const [calHist, wkHist, goalProg, profile] = await Promise.all([
      api('GET','/api/stats/calorie_history'),
      api('GET','/api/stats/workout_history'),
      api('GET','/api/stats/goal_progress'),
      api('GET','/api/profile'),
    ]);

    const c = getChartColors();

    // Summary
    const totalCals = calHist.reduce((a,r)=>a+r.total_calories,0);
    const activeDays = calHist.filter(r=>r.total_calories>0).length;
    document.getElementById('s-avg-cal').textContent = activeDays ? Math.round(totalCals/activeDays).toLocaleString() : '0';
    const totalWorkouts = wkHist.reduce((a,r)=>a+r.count,0);
    document.getElementById('s-workouts').textContent = totalWorkouts;
    document.getElementById('s-meal-streak').textContent = profile.max_streak_meal || 0;
    document.getElementById('s-workout-streak').textContent = profile.max_streak_workout || 0;

    // Calorie line chart
    if (calChart) calChart.destroy();
    calChart = new Chart(document.getElementById('calChart'), {
      type: 'line',
      data: {
        labels: calHist.map(r => { const d=new Date(r.date+'T00:00:00'); return d.toLocaleDateString('en-US',{month:'short',day:'numeric'}); }),
        datasets: [
          { label:'Calories Consumed', data:calHist.map(r=>r.total_calories),
            borderColor:c.accent, backgroundColor:c.accent+'18', fill:true,
            tension:0.4, pointRadius:3, pointHoverRadius:6, borderWidth:2.5 },
          { label:'Target', data:calHist.map(r=>r.target),
            borderColor:c.text, borderDash:[5,5], fill:false,
            tension:0, pointRadius:0, borderWidth:1.5 },
        ]
      },
      options: {
        responsive:true, maintainAspectRatio:false,
        plugins:{ legend:{ labels:{ color:c.text, usePointStyle:true } } },
        scales: {
          x:{ grid:{ color:c.grid }, ticks:{ color:c.text, maxTicksLimit:8, maxRotation:0 } },
          y:{ grid:{ color:c.grid }, ticks:{ color:c.text }, min:0 }
        }
      }
    });

    // Workout bar chart
    if (workoutChart) workoutChart.destroy();
    workoutChart = new Chart(document.getElementById('workoutChart'), {
      type: 'bar',
      data: {
        labels: wkHist.map(r => { const d=new Date(r.week_start+'T00:00:00'); return 'W '+d.toLocaleDateString('en-US',{month:'short',day:'numeric'}); }),
        datasets: [{
          label:'Workouts Completed',
          data: wkHist.map(r=>r.count),
          backgroundColor: c.accent3+'88',
          borderColor: c.accent3,
          borderWidth:2, borderRadius:6,
        }]
      },
      options: {
        responsive:true, maintainAspectRatio:false,
        plugins:{ legend:{ labels:{ color:c.text } } },
        scales: {
          x:{ grid:{ display:false }, ticks:{ color:c.text } },
          y:{ grid:{ color:c.grid }, ticks:{ color:c.text, stepSize:1 }, min:0 }
        }
      }
    });

    // Goal progress
    const goalEl = document.getElementById('goal-content');
    if (!goalProg.has_goal) {
      goalEl.innerHTML = `<div class="empty-state"><div class="icon">🎯</div><div>Set a target weight in your profile to track progress.</div><a href="/profile-page" class="btn btn-secondary btn-sm mt-2">Update Profile</a></div>`;
    } else {
      const pct = Math.min(goalProg.percent, 100);
      goalEl.innerHTML = `
        <div class="goal-ring">
          <div class="ring-wrap">
            <canvas id="ringChart" width="150" height="150"></canvas>
            <div class="ring-center"><div class="ring-pct">${pct.toFixed(0)}%</div><div class="ring-label">complete</div></div>
          </div>
          <div class="mt-3 text-center">
            <div class="text-sm font-syne fw-700">${goalProg.goal==='loss'?'Weight Loss':'Muscle Gain'} Goal</div>
            <div class="text-xs text-muted mt-1">
              Current: <strong>${goalProg.current_weight} kg</strong> →
              Target: <strong>${goalProg.target_weight} kg</strong>
            </div>
          </div>
        </div>`;
      if (goalChart) goalChart.destroy();
      goalChart = new Chart(document.getElementById('ringChart'), {
        type: 'doughnut',
        data: { datasets: [{ data:[pct,100-pct], backgroundColor:[c.accent, c.grid+'88'], borderWidth:0, cutout:'80%' }] },
        options: { responsive:false, plugins:{ legend:{ display:false }, tooltip:{ enabled:false } } }
      });
    }

    // Re-render on theme change
    document.getElementById('theme-btn')?.addEventListener('click', () => setTimeout(loadStats, 100));
  } catch(e) { console.error(e); }
}

loadStats();
