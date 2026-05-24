/* FitLog — profile.js */

async function loadProfile() {
  const p = await api('GET','/api/profile');
  document.getElementById('name').value = p.name||'';
  document.getElementById('email').value = p.email||'';
  document.getElementById('age').value = p.age||'';
  document.getElementById('gender').value = p.gender||'';
  document.getElementById('weight').value = p.weight||'';
  document.getElementById('height').value = p.height||'';
  document.getElementById('activity_level').value = p.activity_level||'moderately_active';
  document.getElementById('goal').value = p.goal||'maintain';
  document.getElementById('target_weight').value = p.target_weight||'';
  document.getElementById('theme_pref').value = p.theme||'dark';
  const prefs = p.preferences||{};
  document.getElementById('location').value = prefs.location||'home';
  document.getElementById('duration').value = prefs.duration||30;
  const equip = prefs.equipment||['none'];
  document.querySelectorAll('#equip-checks input[type=checkbox]').forEach(cb=>{ cb.checked=equip.includes(cb.value); });
  const rem = p.reminder_settings||{};
  document.getElementById('rem-meal').value = rem.meal_time||'';
  document.getElementById('rem-workout').value = rem.workout_time||'';
  document.getElementById('rem-daily').checked = !!rem.daily_summary;

  // Level display
  document.getElementById('p-level').textContent = p.level;
  document.getElementById('p-xp-text').textContent = `${(p.xp||0).toLocaleString()} XP`;
  document.getElementById('p-xp-bar').style.width = p.level_pct+'%';
  document.getElementById('p-xp-next').textContent = `${(p.next_level_xp-p.xp).toLocaleString()} XP to next level`;
  document.getElementById('p-meal-streak').textContent = p.current_streak_meal||0;
  document.getElementById('p-meal-max').textContent = p.max_streak_meal||0;
  document.getElementById('p-workout-streak').textContent = p.current_streak_workout||0;
  document.getElementById('p-workout-max').textContent = p.max_streak_workout||0;
}

async function loadBadges() {
  const d = await api('GET','/api/user/badges');
  document.getElementById('p-badge-count').textContent = `${d.earned.length} earned`;
  const grid = document.getElementById('badge-grid');
  grid.innerHTML = d.all_badges.map(b => {
    const isEarned = d.earned_ids.includes(b.id);
    const ea = d.earned.find(e=>e.id===b.id);
    return `<div class="badge-item ${isEarned?'earned':'locked'}" title="${b.description}">
      <div class="bi">${b.icon}</div>
      <div class="bn">${escHtml(b.name)}</div>
      ${isEarned ? `<div class="text-xs text-muted mt-1">${timeAgo(ea.earned_at)}</div>` : '<div class="text-xs text-muted mt-1">Locked</div>'}
    </div>`;
  }).join('');
}

async function saveProfile() {
  const equipment = Array.from(document.querySelectorAll('#equip-checks input:checked')).map(i=>i.value);
  const theme = document.getElementById('theme_pref').value;
  try {
    const r = await api('PUT','/api/profile',{
      name:document.getElementById('name').value,
      age:document.getElementById('age').value,
      gender:document.getElementById('gender').value,
      weight:document.getElementById('weight').value,
      height:document.getElementById('height').value,
      activity_level:document.getElementById('activity_level').value,
      goal:document.getElementById('goal').value,
      target_weight:document.getElementById('target_weight').value||null,
      theme,
      preferences:{
        location:document.getElementById('location').value,
        equipment:equipment.length?equipment:['none'],
        duration:parseInt(document.getElementById('duration').value),
      }
    });
    applyTheme(theme);
    const b = document.getElementById('save-banner');
    b.style.display='block'; setTimeout(()=>b.style.display='none',3000);
    showToast('Profile saved!');
  } catch(e){ showToast(e.message,'error'); }
}

async function saveReminders() {
  try {
    await api('PUT','/api/profile/reminders',{
      meal_time:document.getElementById('rem-meal').value,
      workout_time:document.getElementById('rem-workout').value,
      daily_summary:document.getElementById('rem-daily').checked,
    });
    showToast('Reminder settings saved!');
  } catch(e){ showToast(e.message,'error'); }
}

loadProfile();
loadBadges();
