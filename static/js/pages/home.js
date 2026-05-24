/* FitLog — home.js */

async function loadHome() {
  try {
    const [profile, summary, badges, friends, level] = await Promise.all([
      api('GET','/api/profile'),
      api('GET','/api/daily_summary'),
      api('GET','/api/user/badges'),
      api('GET','/api/friends'),
      api('GET','/api/user/level'),
    ]);

    // Hero
    const h = new Date().getHours();
    const greeting = h < 12 ? 'Good morning' : h < 18 ? 'Good afternoon' : 'Good evening';
    document.getElementById('hero-title').innerHTML = `${greeting}, <span style="color:var(--accent)">${escHtml(profile.name || 'there')}</span>!`;
    document.getElementById('hero-date').textContent = '📅 ' + new Date().toLocaleDateString('en-US',{weekday:'long',month:'long',day:'numeric'});
    document.getElementById('hero-streak').textContent = `🔥 ${profile.current_streak_meal || 0}-day meal streak`;

    // Level bar
    document.getElementById('level-circle').textContent = level.level;
    document.getElementById('level-num').textContent = level.level;
    document.getElementById('level-xp').textContent = level.xp.toLocaleString();
    document.getElementById('level-bar').style.width = level.level_pct + '%';
    const xpToNext = level.next_level_xp - level.xp;
    document.getElementById('level-next-xp').textContent = xpToNext.toLocaleString();

    // Quick stats
    document.getElementById('qs-cals').textContent = summary.total_calories.toLocaleString();
    document.getElementById('qs-cals-sub').textContent = `of ${summary.target_calories.toLocaleString()} target`;
    document.getElementById('qs-meal-streak').textContent = profile.current_streak_meal || 0;
    document.getElementById('qs-workout-streak').textContent = profile.current_streak_workout || 0;
    document.getElementById('qs-badges').textContent = badges.earned.length;

    // Feature badges
    const pct = summary.percentage;
    const calBadge = document.getElementById('feat-cal-badge');
    if (pct > 115) { calBadge.textContent = 'Over target'; calBadge.className = 'badge badge-red'; }
    else if (pct > 85) { calBadge.textContent = '✓ On track'; calBadge.className = 'badge badge-green'; }
    else { calBadge.textContent = `${pct}% of target`; calBadge.className = 'badge badge-blue'; }

    const pending = friends.filter(f=>f.status==='pending').length;
    if (pending > 0) {
      document.getElementById('feat-friends-badge').innerHTML = `<span class="badge badge-orange">${pending} pending request${pending>1?'s':''}</span>`;
    }

    // Unread messages
    const unread = document.getElementById('msg-count');
    if (unread && parseInt(unread.textContent) > 0) {
      document.getElementById('feat-msg-badge').innerHTML = `<span class="badge badge-red">${unread.textContent} unread</span>`;
    }
  } catch(e) { console.error(e); }
}
loadHome();
