/* FitLog — dashboard.js */

let workoutId = null, recognition = null;

  document.getElementById('date-label').textContent = new Date().toLocaleDateString('en-US',{weekday:'long',year:'numeric',month:'long',day:'numeric'});

  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    document.getElementById('mic-support-msg').textContent = '(Voice not supported in this browser)';
    document.getElementById('mic-btn').style.opacity = '0.3';
    document.getElementById('mic-btn').style.cursor = 'not-allowed';
  }

  function toggleVoice() {
    if (!SpeechRecognition) return showToast('Voice input not supported', 'error');
    const btn = document.getElementById('mic-btn'), status = document.getElementById('mic-status');
    if (recognition) { recognition.stop(); recognition = null; btn.classList.remove('active'); status.style.display='none'; return; }
    recognition = new SpeechRecognition();
    recognition.continuous = false; recognition.interimResults = false; recognition.lang = 'en-US';
    recognition.onresult = e => { document.getElementById('meal-input').value = e.results[0][0].transcript; showToast('Voice captured!','info'); };
    recognition.onerror = () => showToast('Voice error','error');
    recognition.onend = () => { recognition=null; btn.classList.remove('active'); status.style.display='none'; };
    recognition.start(); btn.classList.add('active'); status.style.display='block';
  }

  async function handleImageUpload(e) {
    const file = e.target.files[0]; if (!file) return;
    const preview = document.getElementById('img-preview');
    preview.src = URL.createObjectURL(file); preview.style.display='block';
    document.getElementById('img-analyzing').style.display='block';
    try {
      const fd = new FormData(); fd.append('image', file);
      const r = await fetch('/api/meals/estimate_from_image',{method:'POST',body:fd});
      const d = await r.json();
      document.getElementById('meal-input').value = d.description || '';
      showToast(d.note || 'Image analyzed!', d.note ? 'info' : 'success');
    } catch { showToast('Image recognition failed','error'); }
    document.getElementById('img-analyzing').style.display='none';
  }

  function applySummary(s) {
    document.getElementById('cal-consumed').textContent = s.total_calories.toLocaleString();
    document.getElementById('cal-target-sm').textContent = s.target_calories.toLocaleString();
    const pct = Math.min(s.percentage, 200);
    const bar = document.getElementById('progress-bar');
    bar.style.width = Math.min(pct,100)+'%';
    bar.className = 'progress-bar'+(pct>115?' over':pct>90?' warn':'');
    document.getElementById('pct-text').textContent = s.percentage+'%';
    const badge = document.getElementById('cal-badge'), rem = s.remaining;
    if (rem > 0) { document.getElementById('remaining-text').textContent = rem.toLocaleString()+' kcal remaining'; badge.textContent='Under target'; badge.className='badge badge-blue'; }
    else if (rem < -200) { document.getElementById('remaining-text').textContent = Math.abs(rem).toLocaleString()+' kcal over'; badge.textContent='Over target'; badge.className='badge badge-red'; }
    else { document.getElementById('remaining-text').textContent = 'Right on target 🎯'; badge.textContent='On target'; badge.className='badge badge-green'; }
  }

  async function init() {
    try { const p = await api('GET','/api/profile'); document.getElementById('cal-target').textContent = (p.calorie_target||2000).toLocaleString(); } catch {}
    await Promise.all([loadMeals(), loadSummary(), loadWorkoutSummary()]);
  }

  async function loadMeals() {
    const meals = await api('GET','/api/meals'); renderMeals(meals);
  }

  function renderMeals(meals) {
    const el = document.getElementById('meals-list');
    document.getElementById('meal-count').textContent = meals.length+' entr'+(meals.length===1?'y':'ies');
    if (!meals.length) { el.innerHTML='<div class="empty-state"><div class="icon">🍽</div>No meals yet.<div class="text-xs mt-1">Log your first meal above!</div></div>'; return; }
    el.innerHTML = meals.map(m=>`
      <div class="meal-item" id="meal-${m.id}">
        <span class="meal-desc">${escHtml(m.description)}</span>
        <span class="meal-cal ${m.calories===0?'zero':''}">${m.calories>0?m.calories+' kcal':'? kcal'}</span>
        <button class="btn btn-ghost btn-sm btn-icon" onclick="deleteMeal(${m.id})" title="Delete">✕</button>
      </div>`).join('');
  }

  async function loadSummary() { const s = await api('GET','/api/daily_summary'); applySummary(s); }

  async function logMeal() {
    const input = document.getElementById('meal-input'), desc = input.value.trim(); if (!desc) return;
    const btn = document.getElementById('log-btn'); btn.disabled=true; btn.textContent='…';
    try {
      const d = await api('POST','/api/meals',{description:desc});
      input.value=''; document.getElementById('img-preview').style.display='none';
      await loadMeals();
      // Apply summary directly from response – no extra request needed
      if (d.summary) applySummary(d.summary); else await loadSummary();
      showToast('Meal logged! +10 XP 🎉');
      if (d.new_badges?.length) handleNewBadges(d.new_badges);
      if (d.streak > 0 && d.streak%3===0) showToast(`🔥 ${d.streak}-day meal streak!`,'info');
    } catch(e) { showToast(e.message,'error'); }
    btn.disabled=false; btn.textContent='Log';
  }

  async function deleteMeal(id) {
    const d = await api('DELETE',`/api/meals/${id}`);
    await loadMeals();
    if (d.summary) applySummary(d.summary); else await loadSummary();
    showToast('Meal deleted.');
  }

  async function loadWorkoutSummary() {
    document.getElementById('workout-summary-loading').style.display='flex';
    document.getElementById('workout-summary').style.display='none';
    try {
      const w = await api('GET','/api/workout/today'); workoutId = w.id;
      const r = w.routine, exCount = (r.exercises||[]).length;
      document.getElementById('wsc-name').textContent = r.name || "Today's Workout";
      document.getElementById('wsc-meta').textContent = `${exCount} exercise${exCount!==1?'s':''} · ${r.notes||'Ready to go!'}`;
      const sb = document.getElementById('workout-status-badge'), doneBtn = document.getElementById('quick-done-btn');
      if (w.completed) { sb.textContent='✓ Done'; sb.className='badge badge-green'; doneBtn.disabled=true; doneBtn.textContent='✓ Done'; }
      else { sb.textContent='Pending'; sb.className='badge badge-orange'; doneBtn.disabled=false; doneBtn.textContent='✓ Done'; }
    } catch(e) { document.getElementById('wsc-name').textContent = 'Could not load workout'; }
    document.getElementById('workout-summary-loading').style.display='none';
    document.getElementById('workout-summary').style.display='block';
  }

  async function quickMarkDone() {
    if (!workoutId) return;
    const btn = document.getElementById('quick-done-btn'); btn.disabled=true; btn.textContent='…';
    try {
      const d = await api('POST',`/api/workout/${workoutId}/complete`);
      showToast('Workout complete! +50 XP 💪');
      if (d.new_badges?.length) handleNewBadges(d.new_badges);
      await loadWorkoutSummary();
    } catch(e) { showToast(e.message,'error'); btn.disabled=false; btn.textContent='✓ Done'; }
  }

  document.getElementById('meal-input').addEventListener('keydown', e => { if(e.key==='Enter') logMeal(); });
  init();
