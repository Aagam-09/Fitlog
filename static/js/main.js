/* ============================================================
   FitLog – main.js  |  Global JavaScript (shared across all pages)
   ============================================================ */

// ── Theme ──────────────────────────────────────────────────
const THEME_KEY = 'fitlog_theme';

function applyTheme(t) {
  document.documentElement.setAttribute('data-theme', t);
  localStorage.setItem(THEME_KEY, t);
  const icon = t === 'dark' ? '🌙' : '☀️';
  document.querySelectorAll('#theme-btn, #theme-btn-footer').forEach(el => {
    if (el) el.textContent = el.id === 'theme-btn-footer' ? `${icon} Toggle theme` : icon;
  });
}

function toggleTheme() {
  const cur = document.documentElement.getAttribute('data-theme') || 'dark';
  const next = cur === 'dark' ? 'light' : 'dark';
  applyTheme(next);
  // Persist to server if logged in
  api('PUT', '/api/profile', { theme: next }).catch(() => {});
}

// Apply saved theme immediately (before DOMContentLoaded to avoid flash)
(function () {
  const saved = localStorage.getItem(THEME_KEY) || 'dark';
  applyTheme(saved);
})();

// ── Active nav (authenticated pages) ──────────────────────
document.addEventListener('DOMContentLoaded', () => {
  const _path = window.location.pathname;
  document.querySelectorAll('[data-nav]').forEach(a => {
    const nav = a.dataset.nav;
    if (_path.includes(nav) || (_path === '/' && nav === 'home') || (_path === '/home' && nav === 'home')) {
      a.classList.add('active');
    }
  });
});

// ── Toast ──────────────────────────────────────────────────
function showToast(msg, type = 'success') {
  const t = document.getElementById('toast');
  if (!t) return;
  t.textContent = msg;
  t.className = `show ${type}`;
  clearTimeout(t._timer);
  t._timer = setTimeout(() => { t.className = ''; }, 3500);
}

// ── Badge popup ────────────────────────────────────────────
function showBadgePopup(badge) {
  const p = document.getElementById('badge-popup');
  if (!p) return;
  document.getElementById('bp-icon').textContent = badge.icon || '🏆';
  document.getElementById('bp-title').textContent = badge.name || 'Badge Earned!';
  document.getElementById('bp-sub').textContent = `You unlocked: ${badge.name}`;
  p.classList.add('show');
  setTimeout(() => p.classList.remove('show'), 4000);
}

function handleNewBadges(badges) {
  if (badges && badges.length) {
    badges.forEach((b, i) => setTimeout(() => showBadgePopup(b), i * 4200));
  }
}

// ── API helper ─────────────────────────────────────────────
async function api(method, url, body) {
  const opts = { method, headers: { 'Content-Type': 'application/json' } };
  if (body) opts.body = JSON.stringify(body);
  const r = await fetch(url, opts);
  const data = await r.json();
  if (!r.ok) throw new Error(data.error || 'Request failed');
  return data;
}

// ── Unread messages count (authenticated pages only) ───────
async function refreshUnread() {
  try {
    const d = await api('GET', '/api/messages/unread_count');
    const badge = document.getElementById('msg-count');
    if (!badge) return;
    if (d.count > 0) { badge.textContent = d.count; badge.style.display = ''; }
    else badge.style.display = 'none';
  } catch (e) {}
}

// Only run unread check if we're in the authenticated app (nav badge exists)
document.addEventListener('DOMContentLoaded', () => {
  if (document.getElementById('msg-count')) {
    refreshUnread();
    setInterval(refreshUnread, 15000);
  }
});

// ── Helpers ────────────────────────────────────────────────
function escHtml(s) {
  return String(s)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function fmtDate(d) {
  return new Date(d + (d.length === 10 ? 'T00:00:00' : '')).toLocaleDateString('en-US', {
    weekday: 'short', month: 'short', day: 'numeric'
  });
}

function timeAgo(iso) {
  const diff = (Date.now() - new Date(iso).getTime()) / 1000;
  if (diff < 60) return 'just now';
  if (diff < 3600) return Math.floor(diff / 60) + 'm ago';
  if (diff < 86400) return Math.floor(diff / 3600) + 'h ago';
  return Math.floor(diff / 86400) + 'd ago';
}

function initials(name, email) {
  const n = name || email || '?';
  return n.split(' ').map(w => w[0]).join('').toUpperCase().slice(0, 2);
}
