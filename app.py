"""
FitLog v2 – Full-featured fitness companion
Flask + SQLite (no ORM) | All features integrated
"""
import sqlite3, json, re, random, os, hashlib, base64
from datetime import datetime, date, timedelta
from functools import wraps
from flask import Flask, render_template, request, jsonify, session, redirect, url_for, g

try:
    from werkzeug.security import generate_password_hash, check_password_hash
except ImportError:
    def generate_password_hash(p): return hashlib.sha256(p.encode()).hexdigest()
    def check_password_hash(h, p): return h == hashlib.sha256(p.encode()).hexdigest()

app = Flask(__name__,
            static_folder=os.path.join(os.path.dirname(__file__), "static"),
            template_folder=os.path.join(os.path.dirname(__file__), "templates"))
app.secret_key = os.environ.get('SECRET_KEY', 'fitlog-v2-secret-dev')
DB_PATH = os.path.join(os.path.dirname(__file__), 'fitlog.db')

# ── optional email (Flask-Mail) ──────────────────────────────────────────────
MAIL_ENABLED = False
try:
    from flask_mail import Mail, Message as MailMessage
    app.config.update(
        MAIL_SERVER=os.environ.get('MAIL_SERVER',''),
        MAIL_PORT=int(os.environ.get('MAIL_PORT','587')),
        MAIL_USE_TLS=True,
        MAIL_USERNAME=os.environ.get('MAIL_USERNAME',''),
        MAIL_PASSWORD=os.environ.get('MAIL_PASSWORD',''),
        MAIL_DEFAULT_SENDER=os.environ.get('MAIL_DEFAULT_SENDER','noreply@fitlog.app'),
    )
    if app.config['MAIL_SERVER']:
        mail = Mail(app); MAIL_ENABLED = True
except Exception:
    pass

# ─────────────────────────────────────────────────────────────────────────────
# DATABASE
# ─────────────────────────────────────────────────────────────────────────────
def get_db():
    if 'db' not in g:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        g.db = conn
    return g.db

@app.teardown_appcontext
def close_db(e=None):
    db = g.pop('db', None)
    if db: db.close()

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS user (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        name TEXT, age INTEGER, gender TEXT,
        weight REAL, height REAL,
        activity_level TEXT DEFAULT 'moderately_active',
        goal TEXT DEFAULT 'maintain',
        target_weight REAL, weekly_rate REAL,
        preferences TEXT,
        theme TEXT DEFAULT 'dark',
        reminder_settings TEXT DEFAULT '{}',
        xp INTEGER DEFAULT 0,
        level INTEGER DEFAULT 1,
        current_streak_meal INTEGER DEFAULT 0,
        max_streak_meal INTEGER DEFAULT 0,
        current_streak_workout INTEGER DEFAULT 0,
        max_streak_workout INTEGER DEFAULT 0,
        last_meal_date TEXT,
        last_workout_date TEXT,
        created_at TEXT DEFAULT (datetime('now'))
    );
    CREATE TABLE IF NOT EXISTS meal (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        description TEXT, calories INTEGER,
        logged_at TEXT DEFAULT (datetime('now'))
    );
    CREATE TABLE IF NOT EXISTS workout (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        date TEXT, routine TEXT,
        completed INTEGER DEFAULT 0,
        created_at TEXT DEFAULT (datetime('now'))
    );
    CREATE TABLE IF NOT EXISTS exercise (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT, type TEXT, target_muscles TEXT,
        equipment TEXT, difficulty TEXT,
        default_sets INTEGER, default_reps TEXT,
        default_duration INTEGER
    );
    CREATE TABLE IF NOT EXISTS badge (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT, description TEXT,
        icon TEXT, criteria_type TEXT, criteria_value INTEGER
    );
    CREATE TABLE IF NOT EXISTS user_badge (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        badge_id INTEGER NOT NULL,
        earned_at TEXT DEFAULT (datetime('now')),
        UNIQUE(user_id, badge_id)
    );
    CREATE TABLE IF NOT EXISTS friendship (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        friend_id INTEGER NOT NULL,
        status TEXT DEFAULT 'pending',
        created_at TEXT DEFAULT (datetime('now')),
        UNIQUE(user_id, friend_id)
    );
    CREATE TABLE IF NOT EXISTS challenge (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT, description TEXT,
        start_date TEXT, end_date TEXT,
        goal_type TEXT, goal_value INTEGER,
        created_by INTEGER,
        is_public INTEGER DEFAULT 1,
        created_at TEXT DEFAULT (datetime('now'))
    );
    CREATE TABLE IF NOT EXISTS challenge_participant (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        challenge_id INTEGER NOT NULL,
        joined_at TEXT DEFAULT (datetime('now')),
        progress INTEGER DEFAULT 0,
        UNIQUE(user_id, challenge_id)
    );
    CREATE TABLE IF NOT EXISTS activity_feed (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        activity_type TEXT,
        description TEXT,
        data TEXT DEFAULT '{}',
        created_at TEXT DEFAULT (datetime('now'))
    );
    CREATE TABLE IF NOT EXISTS message (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sender_id INTEGER NOT NULL,
        receiver_id INTEGER NOT NULL,
        content TEXT,
        timestamp TEXT DEFAULT (datetime('now')),
        read_status INTEGER DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS workout_plan (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        name TEXT,
        start_date TEXT, end_date TEXT,
        goal TEXT, weeks INTEGER DEFAULT 4,
        active INTEGER DEFAULT 1,
        created_at TEXT DEFAULT (datetime('now'))
    );
    CREATE TABLE IF NOT EXISTS plan_workout (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        plan_id INTEGER NOT NULL,
        week INTEGER, day_label TEXT,
        workout_routine TEXT,
        completed INTEGER DEFAULT 0,
        completed_at TEXT
    );
    CREATE TABLE IF NOT EXISTS competitive_event (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        friend_id INTEGER NOT NULL,
        event_type TEXT,
        value INTEGER DEFAULT 0,
        notified INTEGER DEFAULT 0,
        created_at TEXT DEFAULT (datetime('now'))
    );
    """)
    conn.commit()
    _seed_exercises(conn)
    _seed_badges(conn)
    conn.close()

EXERCISES = [
    ("Running in Place","cardio","Full Body","none","beginner",None,None,20),
    ("Jumping Jacks","cardio","Full Body","none","beginner",None,None,15),
    ("High Knees","cardio","Legs, Core","none","beginner",None,None,15),
    ("Burpees","cardio","Full Body","none","intermediate",None,None,10),
    ("Mountain Climbers","cardio","Core, Shoulders","none","intermediate",None,None,10),
    ("Jump Rope","cardio","Calves, Cardio","none","beginner",None,None,15),
    ("Box Jumps","cardio","Legs, Glutes","none","intermediate",None,None,12),
    ("Push-Ups","strength","Chest, Triceps, Shoulders","none","beginner",3,"10-15",None),
    ("Bodyweight Squats","strength","Quads, Glutes, Hamstrings","none","beginner",3,"15-20",None),
    ("Lunges","strength","Quads, Glutes","none","beginner",3,"12 each",None),
    ("Glute Bridges","strength","Glutes, Hamstrings","none","beginner",3,"15-20",None),
    ("Plank","strength","Core, Shoulders","none","beginner",3,"30-60s",None),
    ("Tricep Dips (chair)","strength","Triceps","none","beginner",3,"10-15",None),
    ("Superman Hold","strength","Lower Back, Glutes","none","beginner",3,"10-12",None),
    ("Wall Sit","strength","Quads, Glutes","none","beginner",3,"30-60s",None),
    ("Pike Push-Ups","strength","Shoulders, Triceps","none","intermediate",3,"8-12",None),
    ("Single-Leg Deadlift","strength","Hamstrings, Glutes, Core","none","intermediate",3,"8 each",None),
    ("Dumbbell Bench Press","strength","Chest, Triceps","dumbbells","intermediate",4,"8-12",None),
    ("Dumbbell Rows","strength","Back, Biceps","dumbbells","intermediate",4,"10-12",None),
    ("Dumbbell Shoulder Press","strength","Shoulders, Triceps","dumbbells","intermediate",3,"10-12",None),
    ("Dumbbell Bicep Curls","strength","Biceps","dumbbells","beginner",3,"12-15",None),
    ("Romanian Deadlift","strength","Hamstrings, Glutes, Back","dumbbells","intermediate",3,"10-12",None),
    ("Goblet Squat","strength","Quads, Glutes, Core","dumbbells","beginner",3,"12-15",None),
    ("Lateral Raises","strength","Shoulders","dumbbells","beginner",3,"12-15",None),
    ("Band Pull-Aparts","strength","Rear Delts, Upper Back","resistance_bands","beginner",3,"15-20",None),
    ("Band Squats","strength","Quads, Glutes","resistance_bands","beginner",3,"15-20",None),
    ("Band Rows","strength","Back, Biceps","resistance_bands","beginner",3,"12-15",None),
]

BADGES = [
    ("First Step","Log your very first meal","🍽","first_meal",1),
    ("Meal Logger","Log 10 meals total","📋","meal_count",10),
    ("Dedicated Logger","Log 50 meals total","🥗","meal_count",50),
    ("Meal Streak 3","Log meals 3 days in a row","🔥","meal_streak",3),
    ("Meal Streak 7","Log meals 7 days in a row","🔥","meal_streak",7),
    ("Meal Streak 30","Log meals 30 days in a row","🔥","meal_streak",30),
    ("First Workout","Complete your first workout","💪","first_workout",1),
    ("Fitness Fan","Complete 10 workouts","🏋️","workout_count",10),
    ("Workout Warrior","Complete 25 workouts","⚡","workout_count",25),
    ("Iron Will","Complete 50 workouts","🏆","workout_count",50),
    ("Workout Streak 3","Work out 3 days in a row","💥","workout_streak",3),
    ("Workout Streak 7","Work out 7 days in a row","💥","workout_streak",7),
    ("Social Butterfly","Add your first friend","👥","friend_count",1),
    ("Squad Goals","Add 5 friends","👥","friend_count",5),
    ("Challenge Accepted","Join your first challenge","🏅","challenge_count",1),
    ("Level 5","Reach level 5","⭐","level",5),
    ("Level 10","Reach level 10","⭐","level",10),
    ("Planner","Generate your first workout plan","📅","plan_count",1),
]

def _seed_exercises(conn):
    if conn.execute("SELECT COUNT(*) FROM exercise").fetchone()[0] == 0:
        conn.executemany(
            "INSERT INTO exercise (name,type,target_muscles,equipment,difficulty,default_sets,default_reps,default_duration) VALUES (?,?,?,?,?,?,?,?)",
            EXERCISES)
        conn.commit()

def _seed_badges(conn):
    if conn.execute("SELECT COUNT(*) FROM badge").fetchone()[0] == 0:
        conn.executemany(
            "INSERT INTO badge (name,description,icon,criteria_type,criteria_value) VALUES (?,?,?,?,?)",
            BADGES)
        conn.commit()

# ─────────────────────────────────────────────────────────────────────────────
# UTILITIES
# ─────────────────────────────────────────────────────────────────────────────
def parse_calories(text):
    """
    Extract calorie count from free-text meal description.
    Handles all common formats:
      "chicken rice 520 cal"   -> 520
      "biryani 550kcal"        -> 550
      "dal chawal 480"         -> 480  (bare number at/near end)
      "480 cal chicken"        -> 480
      "breakfast"              -> 0
    """
    # Priority 1: explicit keyword  e.g. "520 cal", "520 kcal", "520 calories"
    for p in [r'(\d+)\s*(?:kcal|calories|cal)\b',
              r'(?:kcal|calories|cal)[:\s]+(\d+)']:
        m = re.search(p, text, re.IGNORECASE)
        if m:
            return int(m.group(1))
    # Priority 2: number preceded by "~" or "-" (estimate notation)  e.g. "~450"
    m = re.search(r'[~\-](\d{2,4})\b', text)
    if m:
        return int(m.group(1))
    # Priority 3: standalone 2-4 digit number that looks like calories
    # Must be 50-9999, grab the LAST such number in the string
    # (avoids matching dates, percentages inside longer words, etc.)
    numbers = re.findall(r'(?<![\d./])(\d{2,4})(?![\d.%/])', text)
    cal_candidates = [int(n) for n in numbers if 50 <= int(n) <= 9999]
    if cal_candidates:
        return cal_candidates[-1]
    return 0

def calculate_bmr(u):
    if not all([u['weight'], u['height'], u['age'], u['gender']]): return 2000
    if str(u['gender']).lower() == 'male':
        return 10*u['weight'] + 6.25*u['height'] - 5*u['age'] + 5
    return 10*u['weight'] + 6.25*u['height'] - 5*u['age'] - 161

def daily_calorie_target(u):
    bmr = calculate_bmr(u)
    factors = {'sedentary':1.2,'lightly_active':1.375,'moderately_active':1.55,'very_active':1.725,'extra_active':1.9}
    tdee = bmr * factors.get(u['activity_level'] or 'moderately_active', 1.55)
    if u['goal'] == 'loss': return max(1200, tdee - float(u['weekly_rate'] or 0.5)*1000)
    if u['goal'] == 'gain': return tdee + 300
    return tdee

def get_xp_for_level(level):
    thresholds = [0,100,300,600,1000,1500,2100,2800,3600,4500,5500]
    if level <= len(thresholds)-1: return thresholds[level]
    return thresholds[-1] + (level - len(thresholds)+1) * 1200

def get_level_from_xp(xp):
    level = 1
    while get_xp_for_level(level+1) <= xp: level += 1
    return level

def award_xp(conn, user_id, amount, reason=""):
    conn.execute("UPDATE user SET xp = xp + ? WHERE id=?", (amount, user_id))
    u = conn.execute("SELECT xp, level FROM user WHERE id=?", (user_id,)).fetchone()
    new_level = get_level_from_xp(u['xp'])
    if new_level > u['level']:
        conn.execute("UPDATE user SET level=? WHERE id=?", (new_level, user_id))
        _add_feed(conn, user_id, 'level_up', f"Reached level {new_level}! 🎉")
        check_badges(conn, user_id, 'level', new_level)
    conn.commit()

def update_streak(conn, user_id, streak_type):
    """Returns new streak count"""
    col_cur = f'current_streak_{streak_type}'
    col_max = f'max_streak_{streak_type}'
    col_date = f'last_{streak_type}_date'
    u = conn.execute(f"SELECT {col_cur},{col_max},{col_date} FROM user WHERE id=?", (user_id,)).fetchone()
    today = date.today().isoformat()
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    last = u[col_date]
    cur = u[col_cur] or 0
    if last == today:
        return cur  # already counted today
    elif last == yesterday:
        cur += 1
    else:
        cur = 1
    new_max = max(u[col_max] or 0, cur)
    conn.execute(f"UPDATE user SET {col_cur}=?,{col_max}=?,{col_date}=? WHERE id=?",
                 (cur, new_max, today, user_id))
    return cur

def check_badges(conn, user_id, criteria_type, value):
    """Check and award any matching badges"""
    badges = conn.execute(
        "SELECT * FROM badge WHERE criteria_type=? AND criteria_value<=?",
        (criteria_type, value)).fetchall()
    earned = []
    for b in badges:
        try:
            conn.execute("INSERT INTO user_badge (user_id,badge_id) VALUES (?,?)", (user_id, b['id']))
            conn.commit()
            award_xp(conn, user_id, 100, f"Badge: {b['name']}")
            _add_feed(conn, user_id, 'badge', f"Earned badge: {b['icon']} {b['name']}")
            earned.append({'name': b['name'], 'icon': b['icon']})
        except Exception:
            pass  # already earned
    return earned

def _add_feed(conn, user_id, activity_type, description, data=None):
    conn.execute("INSERT INTO activity_feed (user_id,activity_type,description,data) VALUES (?,?,?,?)",
                 (user_id, activity_type, description, json.dumps(data or {})))

def check_competitive_events(conn, user_id):
    """After workout/streak update, check if user has surpassed any friends"""
    u = conn.execute("SELECT current_streak_workout, current_streak_meal FROM user WHERE id=?", (user_id,)).fetchone()
    total_w = conn.execute("SELECT COUNT(*) FROM workout WHERE user_id=? AND completed=1", (user_id,)).fetchone()[0]
    friends = conn.execute(
        "SELECT friend_id FROM friendship WHERE user_id=? AND status='accepted'", (user_id,)).fetchall()
    for f in friends:
        fid = f['friend_id']
        fu = conn.execute("SELECT current_streak_workout FROM user WHERE id=?", (fid,)).fetchone()
        fw = conn.execute("SELECT COUNT(*) FROM workout WHERE user_id=? AND completed=1", (fid,)).fetchone()[0]
        if total_w > fw and total_w > 0:
            exists = conn.execute("SELECT id FROM competitive_event WHERE user_id=? AND friend_id=? AND event_type='workout_count'",
                                  (user_id, fid)).fetchone()
            if not exists:
                conn.execute("INSERT INTO competitive_event (user_id,friend_id,event_type,value) VALUES (?,?,?,?)",
                             (user_id, fid, 'workout_count', total_w))
        if (u['current_streak_workout'] or 0) > (fu['current_streak_workout'] or 0) and (u['current_streak_workout'] or 0) > 0:
            exists = conn.execute("SELECT id FROM competitive_event WHERE user_id=? AND friend_id=? AND event_type='workout_streak'",
                                  (user_id, fid)).fetchone()
            if not exists:
                conn.execute("INSERT INTO competitive_event (user_id,friend_id,event_type,value) VALUES (?,?,?,?)",
                             (user_id, fid, 'workout_streak', u['current_streak_workout']))
    conn.commit()

def recommend_workout(u, today_cals, target, override_sets=None, override_reps=None):
    prefs = json.loads(u['preferences'] or '{}')
    equipment = prefs.get('equipment', ['none'])
    equip_set = set(equipment + ['none'])
    goal = u['goal'] or 'maintain'
    ratio = today_cals / target if target else 1.0
    status = 'deficit' if ratio < 0.85 else ('surplus' if ratio > 1.15 else 'on_track')

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    def get_ex(ex_type, count, diff=None, equip=None):
        rows = [dict(r) for r in c.execute("SELECT * FROM exercise WHERE type=?", (ex_type,)).fetchall()]
        if equip: rows = [r for r in rows if r['equipment'] in equip] or rows
        if diff:
            d = [r for r in rows if r['difficulty'] == diff]
            if d: rows = d
        random.shuffle(rows); return rows[:count]

    def fmt(ex, sets=None, reps=None, dur=None):
        return {'id':ex['id'],'name':ex['name'],'type':ex['type'],
                'target_muscles':ex['target_muscles'],'equipment':ex['equipment'],
                'difficulty':ex['difficulty'],'sets':sets or ex['default_sets'],
                'reps':reps or ex['default_reps'],'duration':dur or ex['default_duration']}

    warmup = [{"name":"Light Jog / March in Place","duration":"3 min"},
              {"name":"Arm Circles","duration":"1 min"},
              {"name":"Leg Swings","duration":"1 min"}]
    cooldown = [{"name":"Static Quad Stretch","duration":"1 min each side"},
                {"name":"Hamstring Stretch","duration":"1 min each side"},
                {"name":"Deep Breathing","duration":"2 min"}]
    exercises, name, notes = [], "", ""

    if goal == 'loss':
        if status == 'deficit':
            name = "Fat Burn — Moderate Cardio + Full Body"; notes = "Great deficit day! Moderate cardio with full-body strength."
            for e in get_ex('cardio',2,equip=equip_set): exercises.append(fmt(e,dur=override_sets or 20))
            for e in get_ex('strength',4,equip=equip_set): exercises.append(fmt(e,sets=override_sets or 3))
        elif status == 'surplus':
            name = "Calorie Burn — HIIT Circuit"; notes = "Over target today — HIIT mode activated!"
            for e in get_ex('cardio',3,equip=equip_set): exercises.append(fmt(e,dur=15))
            for e in get_ex('strength',4,equip=equip_set): exercises.append(fmt(e,sets=4))
        else:
            name = "Steady State — Cardio + Strength"; notes = "Right on target. Steady and consistent!"
            for e in get_ex('cardio',2,equip=equip_set)+get_ex('strength',4,equip=equip_set): exercises.append(fmt(e))
    elif goal == 'gain':
        if status == 'deficit':
            name = "Active Recovery"; notes = "⚠️ Calorie deficit — eat more! Light recovery today."
            for e in get_ex('strength',3,diff='beginner',equip=equip_set): exercises.append(fmt(e,sets=2))
        elif status == 'surplus':
            name = "Muscle Builder — Heavy Strength"; notes = "Perfect surplus! Time to build."
            for e in get_ex('strength',6,equip=equip_set): exercises.append(fmt(e,sets=override_sets or 4,reps=override_reps or '8-10'))
        else:
            name = "Hypertrophy — Push/Pull/Legs"; notes = "On-track nutrition. Classic hypertrophy."
            for e in get_ex('strength',5,equip=equip_set): exercises.append(fmt(e,sets=override_sets or 3,reps=override_reps or '10-12'))
    else:
        name = "Balanced Mix — Cardio + Strength"; notes = "Maintenance mode — keep it balanced."
        for e in get_ex('cardio',2,equip=equip_set)+get_ex('strength',3,equip=equip_set): exercises.append(fmt(e))

    if not exercises:
        for e in [dict(r) for r in c.execute("SELECT * FROM exercise LIMIT 5").fetchall()]: exercises.append(fmt(e))
        notes = "General workout for today."
    conn.close()
    return {'name':name,'warmup':warmup,'exercises':exercises,'cooldown':cooldown,'notes':notes,'goal':goal,'calorie_status':status}

def generate_plan(u, weeks=4, plan_goal=None):
    """Generate a periodized multi-week workout plan"""
    goal = plan_goal or u['goal'] or 'maintain'
    prefs = json.loads(u['preferences'] or '{}')
    equipment = prefs.get('equipment', ['none'])
    equip_set = set(equipment + ['none'])
    duration = prefs.get('duration', 30)

    _conn = sqlite3.connect(DB_PATH)
    _conn.row_factory = sqlite3.Row
    _c = _conn.cursor()
    _strength_all = [dict(r) for r in _c.execute("SELECT * FROM exercise WHERE type='strength'").fetchall()]
    _cardio_all = [dict(r) for r in _c.execute("SELECT * FROM exercise WHERE type='cardio'").fetchall()]
    _conn.close()

    def get_strength(count, equip):
        rows = [r for r in _strength_all if r['equipment'] in equip] or list(_strength_all)
        r2 = list(rows); random.shuffle(r2); return r2[:count]

    def get_cardio(count, equip):
        rows = [r for r in _cardio_all if r['equipment'] in equip] or list(_cardio_all)
        r2 = list(rows); random.shuffle(r2); return r2[:count]
    plan = []

    # Periodization: each week gets progressively harder
    # 3 training days per week + 1 active recovery (if room)
    days = ['Monday','Wednesday','Friday']
    if duration >= 45: days = ['Monday','Tuesday','Thursday','Friday']

    for week in range(1, weeks+1):
        for day in days:
            if goal in ('gain','strength'):
                # Progressive overload: sets increase, reps decrease over weeks
                if week == 1: sets, reps = 3, '12-15'
                elif week == 2: sets, reps = 3, '10-12'
                elif week == 3: sets, reps = 4, '8-10'
                else: sets, reps = 4, '6-8'
                exercises = []
                for ex in get_strength(5, equip_set):
                    exercises.append({'id':ex['id'],'name':ex['name'],'type':ex['type'],
                                      'target_muscles':ex['target_muscles'],'equipment':ex['equipment'],
                                      'sets':sets,'reps':reps,'duration':None})
            elif goal == 'loss':
                # Increase cardio duration weekly
                cardio_dur = 20 + (week-1)*5
                exercises = []
                for ex in get_cardio(2, equip_set):
                    exercises.append({'id':ex['id'],'name':ex['name'],'type':'cardio',
                                      'target_muscles':ex['target_muscles'],'equipment':ex['equipment'],
                                      'sets':None,'reps':None,'duration':cardio_dur})
                for ex in get_strength(3, equip_set):
                    exercises.append({'id':ex['id'],'name':ex['name'],'type':ex['type'],
                                      'target_muscles':ex['target_muscles'],'equipment':ex['equipment'],
                                      'sets':3,'reps':'12-15','duration':None})
            else:  # maintain
                exercises = []
                for ex in get_cardio(1, equip_set)+get_strength(4, equip_set):
                    exercises.append({'id':ex['id'],'name':ex['name'],'type':ex['type'],
                                      'target_muscles':ex['target_muscles'],'equipment':ex['equipment'],
                                      'sets':ex.get('default_sets',3),'reps':ex.get('default_reps','10-12'),
                                      'duration':ex.get('default_duration')})

            week_labels = {1:'Foundation',2:'Build',3:'Intensify',4:'Peak',5:'Deload'}
            week_name = week_labels.get(week, f'Week {week}')
            routine_name = f"Week {week} ({week_name}) – {day}"
            plan.append({'week':week,'day_label':day,'routine':{'name':routine_name,'exercises':exercises}})
    return plan

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            if request.is_json or request.path.startswith('/api/'): return jsonify({'error':'Unauthorized'}),401
            return redirect(url_for('login_page'))
        return f(*args, **kwargs)
    return decorated

def get_user(uid):
    db = get_db()
    u = db.execute("SELECT * FROM user WHERE id=?", (uid,)).fetchone()
    return dict(u) if u else None

# ─────────────────────────────────────────────────────────────────────────────
# PAGE ROUTES
# ─────────────────────────────────────────────────────────────────────────────
@app.route('/')
def index():
    # Authenticated users go to the app home; others see the landing page
    if 'user_id' in session:
        return redirect(url_for('home_page'))
    return render_template('index.html')

@app.route('/login')
def login_page():
    if 'user_id' in session: return redirect(url_for('home_page'))
    return render_template('login.html')

@app.route('/register')
def register_page():
    if 'user_id' in session: return redirect(url_for('home_page'))
    return render_template('register.html')

@app.route('/home')
@login_required
def home_page(): return render_template('home.html')

@app.route('/dashboard')
@login_required
def dashboard(): return render_template('dashboard.html')

@app.route('/profile-page')
@login_required
def profile_page(): return render_template('profile.html')

@app.route('/history-page')
@login_required
def history_page(): return render_template('history.html')

@app.route('/stats-page')
@login_required
def stats_page(): return render_template('stats.html')

@app.route('/friends-page')
@login_required
def friends_page(): return render_template('friends.html')

@app.route('/challenges-page')
@login_required
def challenges_page(): return render_template('challenges.html')

@app.route('/community-page')
@login_required
def community_page(): return render_template('community.html')

@app.route('/chat-page')
@login_required
def chat_page(): return render_template('chat.html')

@app.route('/plan-page')
@login_required
def plan_page(): return render_template('plan.html')

@app.route('/workout')
@login_required
def workout_page(): return render_template('workout.html')

# ─────────────────────────────────────────────────────────────────────────────
# FRIEND SUGGESTIONS API
# ─────────────────────────────────────────────────────────────────────────────
@app.route('/api/friends/suggestions', methods=['GET'])
@login_required
def api_friend_suggestions():
    db = get_db()
    uid = session['user_id']
    existing = {r[0] for r in db.execute(
        "SELECT friend_id FROM friendship WHERE user_id=?", (uid,)).fetchall()}
    existing.add(uid)
    placeholders = ','.join('?' for _ in existing)
    rows = db.execute(
        "SELECT id,name,email,level,xp,current_streak_meal,current_streak_workout "
        "FROM user WHERE id NOT IN (" + placeholders + ") ORDER BY xp DESC LIMIT 8",
        list(existing)).fetchall()
    return jsonify([dict(r) for r in rows])

# ─────────────────────────────────────────────────────────────────────────────
# DUMMY DATA SEEDER
# ─────────────────────────────────────────────────────────────────────────────
@app.route('/api/admin/seed_dummy_users', methods=['POST'])
def api_seed_dummy_users():
    secret = (request.get_json(silent=True) or {}).get('key', '')
    if secret != os.environ.get('SEED_SECRET', 'fitlog_seed_2025'):
        return jsonify({'error': 'Unauthorized'}), 403
    _seed_dummy_data()
    return jsonify({'success': True, 'message': 'Dummy users seeded'})

# ─────────────────────────────────────────────────────────────────────────────
# AUTH API
# ─────────────────────────────────────────────────────────────────────────────
@app.route('/api/register', methods=['POST'])
def api_register():
    data = request.get_json()
    if not data or not data.get('email') or not data.get('password'):
        return jsonify({'error':'Email and password required'}),400
    db = get_db()
    if db.execute("SELECT id FROM user WHERE email=?", (data['email'],)).fetchone():
        return jsonify({'error':'Email already registered'}),409
    prefs = json.dumps({'location':data.get('location','home'),'equipment':data.get('equipment',['none']),
                        'duration':int(data.get('duration',30)),'restrictions':data.get('restrictions','')})
    db.execute(
        "INSERT INTO user (email,password_hash,name,age,gender,weight,height,activity_level,goal,target_weight,weekly_rate,preferences,theme) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,'dark')",
        (data['email'],generate_password_hash(data['password']),data.get('name',''),
         data.get('age'),data.get('gender'),data.get('weight'),data.get('height'),
         data.get('activity_level','moderately_active'),data.get('goal','maintain'),
         data.get('target_weight'),data.get('weekly_rate',0.5),prefs))
    db.commit()
    uid = db.execute("SELECT last_insert_rowid()").fetchone()[0]
    session['user_id'] = uid
    _add_feed(db, uid, 'joined', 'Joined FitLog! Welcome 🎉')
    db.commit()
    return jsonify({'success':True,'redirect':'/home'})

@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.get_json()
    db = get_db()
    u = db.execute("SELECT * FROM user WHERE email=?", (data.get('email',''),)).fetchone()
    if not u or not check_password_hash(u['password_hash'], data.get('password','')):
        return jsonify({'error':'Invalid email or password'}),401
    session['user_id'] = u['id']
    return jsonify({'success':True,'redirect':'/home'})

@app.route('/api/logout')
def api_logout():
    session.clear(); return redirect(url_for('index'))

# ─────────────────────────────────────────────────────────────────────────────
# PROFILE API
# ─────────────────────────────────────────────────────────────────────────────
@app.route('/api/profile', methods=['GET'])
@login_required
def api_get_profile():
    u = get_user(session['user_id'])
    xp = u['xp'] or 0
    lvl = u['level'] or 1
    next_lvl_xp = get_xp_for_level(lvl+1)
    cur_lvl_xp = get_xp_for_level(lvl)
    pct = round((xp - cur_lvl_xp) / max(next_lvl_xp - cur_lvl_xp, 1) * 100, 1)
    return jsonify({**{k:u[k] for k in ['id','email','name','age','gender','weight','height',
                       'activity_level','goal','target_weight','weekly_rate','theme',
                       'current_streak_meal','max_streak_meal','current_streak_workout','max_streak_workout']},
                   'preferences':json.loads(u['preferences'] or '{}'),
                   'reminder_settings':json.loads(u['reminder_settings'] or '{}'),
                   'calorie_target':int(daily_calorie_target(u)),
                   'xp':xp,'level':lvl,'next_level_xp':next_lvl_xp,'level_pct':pct})

@app.route('/api/profile', methods=['PUT'])
@login_required
def api_update_profile():
    data = request.get_json()
    u = get_user(session['user_id'])
    prefs = json.loads(u['preferences'] or '{}')
    if 'preferences' in data: prefs.update(data['preferences'])
    db = get_db()
    db.execute("UPDATE user SET name=?,age=?,gender=?,weight=?,height=?,activity_level=?,goal=?,target_weight=?,weekly_rate=?,preferences=?,theme=? WHERE id=?",
               (data.get('name',u['name']),data.get('age',u['age']),data.get('gender',u['gender']),
                data.get('weight',u['weight']),data.get('height',u['height']),
                data.get('activity_level',u['activity_level']),data.get('goal',u['goal']),
                data.get('target_weight',u['target_weight']),data.get('weekly_rate',u['weekly_rate']),
                json.dumps(prefs),data.get('theme',u['theme'] or 'dark'),session['user_id']))
    db.commit()
    u = get_user(session['user_id'])
    return jsonify({'success':True,'calorie_target':int(daily_calorie_target(u))})

@app.route('/api/profile/reminders', methods=['PUT'])
@login_required
def api_update_reminders():
    data = request.get_json()
    db = get_db()
    db.execute("UPDATE user SET reminder_settings=? WHERE id=?",
               (json.dumps(data), session['user_id']))
    db.commit()
    return jsonify({'success':True})

# ─────────────────────────────────────────────────────────────────────────────
# MEALS API
# ─────────────────────────────────────────────────────────────────────────────
@app.route('/api/meals', methods=['POST'])
@login_required
def api_log_meal():
    data = request.get_json()
    desc = (data.get('description') or '').strip()
    if not desc: return jsonify({'error':'Description required'}),400
    cals = parse_calories(desc)
    now = datetime.utcnow().isoformat()
    db = get_db()
    db.execute("INSERT INTO meal (user_id,description,calories,logged_at) VALUES (?,?,?,?)",
               (session['user_id'], desc, cals, now))
    db.commit()
    mid = db.execute("SELECT last_insert_rowid()").fetchone()[0]
    uid = session['user_id']

    # Gamification
    meal_count = db.execute("SELECT COUNT(*) FROM meal WHERE user_id=?", (uid,)).fetchone()[0]
    streak = update_streak(db, uid, 'meal')
    db.commit()
    award_xp(db, uid, 10, "Logged meal")
    _add_feed(db, uid, 'meal', f"Logged: {desc[:50]}")
    db.commit()

    # Badges
    new_badges = check_badges(db, uid, 'first_meal', 1)
    new_badges += check_badges(db, uid, 'meal_count', meal_count)
    new_badges += check_badges(db, uid, 'meal_streak', streak)
    db.commit()

    # Challenge progress (meal challenges)
    _update_challenge_progress(db, uid, 'meal', 1)
    db.commit()

    # Return updated daily summary inline to save a round-trip
    u = get_user(uid)
    today = date.today().isoformat()
    rows = db.execute("SELECT calories FROM meal WHERE user_id=? AND date(logged_at)=?", (uid, today)).fetchall()
    total = sum(r['calories'] or 0 for r in rows)
    target = int(daily_calorie_target(u))
    summary = {'total_calories':total,'target_calories':target,
                'percentage':round(total/target*100,1) if target else 0,'remaining':target-total}
    return jsonify({'id':mid,'description':desc,'calories':cals,'logged_at':now,
                    'new_badges':new_badges,'streak':streak,'summary':summary})

@app.route('/api/meals', methods=['GET'])
@login_required
def api_get_meals():
    date_str = request.args.get('date', date.today().isoformat())
    db = get_db()
    rows = db.execute("SELECT * FROM meal WHERE user_id=? AND date(logged_at)=? ORDER BY logged_at",
                      (session['user_id'], date_str)).fetchall()
    return jsonify([dict(r) for r in rows])

@app.route('/api/meals/<int:mid>', methods=['DELETE'])
@login_required
def api_delete_meal(mid):
    db = get_db()
    if not db.execute("SELECT id FROM meal WHERE id=? AND user_id=?", (mid, session['user_id'])).fetchone():
        return jsonify({'error':'Not found'}),404
    db.execute("DELETE FROM meal WHERE id=?", (mid,))
    db.commit()
    # Return updated summary so frontend can refresh without a second request
    uid = session['user_id']
    u = get_user(uid)
    today = date.today().isoformat()
    rows = db.execute("SELECT calories FROM meal WHERE user_id=? AND date(logged_at)=?", (uid, today)).fetchall()
    total = sum(r['calories'] or 0 for r in rows)
    target = int(daily_calorie_target(u))
    summary = {'total_calories': total, 'target_calories': target,
                'percentage': round(total / target * 100, 1) if target else 0,
                'remaining': target - total}
    return jsonify({'success': True, 'summary': summary})

@app.route('/api/daily_summary', methods=['GET'])
@login_required
def api_daily_summary():
    u = get_user(session['user_id'])
    today = date.today().isoformat()
    db = get_db()
    rows = db.execute("SELECT calories FROM meal WHERE user_id=? AND date(logged_at)=?",
                      (session['user_id'], today)).fetchall()
    total = sum(r['calories'] or 0 for r in rows)
    target = int(daily_calorie_target(u))
    return jsonify({'total_calories':total,'target_calories':target,
                    'percentage':round(total/target*100,1) if target else 0,'remaining':target-total})

@app.route('/api/meals/estimate_from_image', methods=['POST'])
@login_required
def api_estimate_from_image():
    """Food image recognition — tries real API if key set, otherwise returns mock"""
    if 'image' not in request.files:
        return jsonify({'error':'No image uploaded'}),400
    file = request.files['image']
    img_data = file.read()

    # Try Clarifai if key set
    clarifai_key = os.environ.get('CLARIFAI_API_KEY','')
    if clarifai_key:
        try:
            import urllib.request
            b64 = base64.b64encode(img_data).decode()
            payload = json.dumps({"inputs":[{"data":{"image":{"base64":b64}}}]}).encode()
            req = urllib.request.Request(
                "https://api.clarifai.com/v2/models/food-item-recognition/versions/1d5fd481e0cf4826aa72ec3ff049e044/outputs",
                data=payload, headers={'Authorization':f'Key {clarifai_key}','Content-Type':'application/json'})
            with urllib.request.urlopen(req, timeout=10) as resp:
                result = json.loads(resp.read())
            concepts = result['outputs'][0]['data']['concepts'][:5]
            foods = [c['name'] for c in concepts if c['value']>0.5]
            desc = ', '.join(foods) if foods else 'mixed food'
            # rough calorie estimate
            est_cals = len(foods) * 120 + 80
            return jsonify({'description':f"{desc} ~{est_cals} cal",'calories':est_cals})
        except Exception as e:
            pass  # fall through to mock

    # Mock response
    mock_foods = [
        ("grilled chicken breast with rice and vegetables", 520),
        ("caesar salad with croutons", 350),
        ("pasta bolognese", 680),
        ("avocado toast with eggs", 420),
        ("protein smoothie bowl", 380),
        ("steak with sweet potato", 750),
        ("mixed vegetable stir fry", 290),
    ]
    desc, cals = random.choice(mock_foods)
    return jsonify({'description':f"{desc} ~{cals} cal",'calories':cals,
                    'note':'Image recognition is in demo mode. Configure CLARIFAI_API_KEY for real results.'})

# ─────────────────────────────────────────────────────────────────────────────
# WORKOUT API
# ─────────────────────────────────────────────────────────────────────────────
@app.route('/api/workout/today', methods=['GET'])
@login_required
def api_workout_today():
    u = get_user(session['user_id'])
    today = date.today().isoformat()
    db = get_db()
    w = db.execute("SELECT * FROM workout WHERE user_id=? AND date=? ORDER BY created_at DESC LIMIT 1",
                   (session['user_id'], today)).fetchone()
    if not w:
        rows = db.execute("SELECT calories FROM meal WHERE user_id=? AND date(logged_at)=?",
                          (session['user_id'], today)).fetchall()
        total = sum(r['calories'] or 0 for r in rows)
        routine = recommend_workout(u, total, daily_calorie_target(u))
        now = datetime.utcnow().isoformat()
        db.execute("INSERT INTO workout (user_id,date,routine,completed,created_at) VALUES (?,?,?,0,?)",
                   (session['user_id'], today, json.dumps(routine), now))
        db.commit()
        wid = db.execute("SELECT last_insert_rowid()").fetchone()[0]
        w = db.execute("SELECT * FROM workout WHERE id=?", (wid,)).fetchone()
    return jsonify({'id':w['id'],'routine':json.loads(w['routine']),'completed':bool(w['completed']),'date':w['date']})

@app.route('/api/workout/<int:wid>/regenerate', methods=['POST'])
@login_required
def api_regenerate_workout(wid):
    u = get_user(session['user_id'])
    db = get_db()
    if not db.execute("SELECT id FROM workout WHERE id=? AND user_id=?", (wid, session['user_id'])).fetchone():
        return jsonify({'error':'Not found'}),404
    today = date.today().isoformat()
    rows = db.execute("SELECT calories FROM meal WHERE user_id=? AND date(logged_at)=?",
                      (session['user_id'], today)).fetchall()
    total = sum(r['calories'] or 0 for r in rows)
    routine = recommend_workout(u, total, daily_calorie_target(u))
    db.execute("UPDATE workout SET routine=?,completed=0 WHERE id=?", (json.dumps(routine), wid))
    db.commit()
    return jsonify({'id':wid,'routine':routine,'completed':False})

@app.route('/api/workout/<int:wid>/complete', methods=['POST'])
@login_required
def api_complete_workout(wid):
    db = get_db()
    if not db.execute("SELECT id FROM workout WHERE id=? AND user_id=?", (wid, session['user_id'])).fetchone():
        return jsonify({'error':'Not found'}),404
    db.execute("UPDATE workout SET completed=1 WHERE id=?", (wid,))
    db.commit()
    uid = session['user_id']
    workout_count = db.execute("SELECT COUNT(*) FROM workout WHERE user_id=? AND completed=1", (uid,)).fetchone()[0]
    streak = update_streak(db, uid, 'workout')
    db.commit()
    award_xp(db, uid, 50, "Completed workout")
    _add_feed(db, uid, 'workout', f"Completed a workout 💪 (streak: {streak} days)")
    db.commit()
    new_badges = check_badges(db, uid, 'first_workout', 1)
    new_badges += check_badges(db, uid, 'workout_count', workout_count)
    new_badges += check_badges(db, uid, 'workout_streak', streak)
    db.commit()
    _update_challenge_progress(db, uid, 'workout', 1)
    check_competitive_events(db, uid)
    db.commit()
    return jsonify({'success':True,'new_badges':new_badges,'streak':streak,'xp_earned':50})

# ─────────────────────────────────────────────────────────────────────────────
# STATS API
# ─────────────────────────────────────────────────────────────────────────────
@app.route('/api/stats/calorie_history', methods=['GET'])
@login_required
def api_calorie_history():
    u = get_user(session['user_id'])
    target = int(daily_calorie_target(u))
    db = get_db()
    result = []
    for i in range(29, -1, -1):
        d = (date.today() - timedelta(days=i)).isoformat()
        rows = db.execute("SELECT calories FROM meal WHERE user_id=? AND date(logged_at)=?",
                          (session['user_id'], d)).fetchall()
        total = sum(r['calories'] or 0 for r in rows)
        result.append({'date':d,'total_calories':total,'target':target})
    return jsonify(result)

@app.route('/api/stats/workout_history', methods=['GET'])
@login_required
def api_workout_history():
    db = get_db()
    result = []
    for i in range(7, -1, -1):
        week_start = date.today() - timedelta(days=date.today().weekday() + 7*i)
        week_end = week_start + timedelta(days=6)
        count = db.execute("""SELECT COUNT(*) FROM workout WHERE user_id=? AND completed=1
                              AND date BETWEEN ? AND ?""",
                           (session['user_id'], week_start.isoformat(), week_end.isoformat())).fetchone()[0]
        result.append({'week_start':week_start.isoformat(),'count':count})
    return jsonify(result)

@app.route('/api/stats/goal_progress', methods=['GET'])
@login_required
def api_goal_progress():
    u = get_user(session['user_id'])
    if not u['target_weight'] or not u['weight']:
        return jsonify({'has_goal':False})
    initial = u['weight']
    current = u['weight']
    target = u['target_weight']
    if u['goal'] == 'loss':
        pct = max(0, min(100, (initial - current) / max(initial - target, 0.1) * 100))
    else:
        pct = max(0, min(100, (current - initial) / max(target - initial, 0.1) * 100))
    return jsonify({'has_goal':True,'current_weight':current,'target_weight':target,
                    'goal':u['goal'],'percent':round(pct,1)})

# ─────────────────────────────────────────────────────────────────────────────
# GAMIFICATION API
# ─────────────────────────────────────────────────────────────────────────────
@app.route('/api/user/badges', methods=['GET'])
@login_required
def api_user_badges():
    db = get_db()
    rows = db.execute("""SELECT b.*, ub.earned_at FROM badge b
                         JOIN user_badge ub ON b.id=ub.badge_id WHERE ub.user_id=?
                         ORDER BY ub.earned_at DESC""", (session['user_id'],)).fetchall()
    all_badges = db.execute("SELECT * FROM badge").fetchall()
    earned_ids = {r['id'] for r in rows}
    return jsonify({'earned':[dict(r) for r in rows],
                    'all_badges':[dict(b) for b in all_badges],
                    'earned_ids':list(earned_ids)})

@app.route('/api/user/level', methods=['GET'])
@login_required
def api_user_level():
    u = get_user(session['user_id'])
    xp = u['xp'] or 0; lvl = u['level'] or 1
    next_xp = get_xp_for_level(lvl+1); cur_xp = get_xp_for_level(lvl)
    pct = round((xp-cur_xp)/max(next_xp-cur_xp,1)*100,1)
    return jsonify({'xp':xp,'level':lvl,'next_level_xp':next_xp,'current_level_xp':cur_xp,'level_pct':pct})

# ─────────────────────────────────────────────────────────────────────────────
# SOCIAL API — Friends
# ─────────────────────────────────────────────────────────────────────────────
@app.route('/api/users/search', methods=['GET'])
@login_required
def api_search_users():
    q = request.args.get('q','').strip()
    if len(q) < 2: return jsonify([])
    db = get_db()
    rows = db.execute("""SELECT id, name, email, level, xp FROM user
                         WHERE id!=? AND (name LIKE ? OR email LIKE ?) LIMIT 10""",
                      (session['user_id'], f'%{q}%', f'%{q}%')).fetchall()
    result = []
    for r in rows:
        fs = db.execute("SELECT status FROM friendship WHERE user_id=? AND friend_id=?",
                        (session['user_id'], r['id'])).fetchone()
        result.append({**dict(r),'friendship_status':fs['status'] if fs else None})
    return jsonify(result)

@app.route('/api/friends/request', methods=['POST'])
@login_required
def api_friend_request():
    fid = request.get_json().get('friend_id')
    db = get_db()
    try:
        db.execute("INSERT INTO friendship (user_id,friend_id,status) VALUES (?,?,'pending')",
                   (session['user_id'], fid))
        db.commit()
        u = get_user(session['user_id'])
        _add_feed(db, fid, 'friend_request', f"{u['name'] or u['email']} sent you a friend request 👋")
        db.commit()
    except Exception:
        return jsonify({'error':'Request already exists'}),409
    return jsonify({'success':True})

@app.route('/api/friends/respond', methods=['PUT'])
@login_required
def api_friend_respond():
    data = request.get_json()
    rid, action = data.get('request_id'), data.get('action')
    db = get_db()
    req = db.execute("SELECT * FROM friendship WHERE id=? AND friend_id=?", (rid, session['user_id'])).fetchone()
    if not req: return jsonify({'error':'Not found'}),404
    if action == 'accept':
        db.execute("UPDATE friendship SET status='accepted' WHERE id=?", (rid,))
        # Create reverse friendship
        try:
            db.execute("INSERT INTO friendship (user_id,friend_id,status) VALUES (?,?,'accepted')",
                       (session['user_id'], req['user_id']))
        except Exception: pass
        db.commit()
        u = get_user(session['user_id'])
        _add_feed(db, req['user_id'], 'friend_accept', f"{u['name'] or u['email']} accepted your friend request 🤝")
        fc = db.execute("SELECT COUNT(*) FROM friendship WHERE user_id=? AND status='accepted'", (session['user_id'],)).fetchone()[0]
        check_badges(db, session['user_id'], 'friend_count', fc)
        db.commit()
    else:
        db.execute("DELETE FROM friendship WHERE id=?", (rid,))
        db.commit()
    return jsonify({'success':True})

@app.route('/api/friends', methods=['GET'])
@login_required
def api_get_friends():
    db = get_db()
    rows = db.execute("""SELECT u.id,u.name,u.email,u.level,u.xp,u.current_streak_workout,
                         u.current_streak_meal,f.status,f.id as request_id
                         FROM friendship f JOIN user u ON u.id=f.friend_id
                         WHERE f.user_id=? ORDER BY f.status, u.name""",
                      (session['user_id'],)).fetchall()
    return jsonify([dict(r) for r in rows])

# ─────────────────────────────────────────────────────────────────────────────
# SOCIAL API — Activity Feed
# ─────────────────────────────────────────────────────────────────────────────
@app.route('/api/feed', methods=['GET'])
@login_required
def api_feed():
    db = get_db()
    friend_ids = [r['friend_id'] for r in db.execute(
        "SELECT friend_id FROM friendship WHERE user_id=? AND status='accepted'", (session['user_id'],)).fetchall()]
    ids = [session['user_id']] + friend_ids
    placeholders = ','.join('?' for _ in ids)
    rows = db.execute(f"""SELECT af.*, u.name, u.email FROM activity_feed af
                         JOIN user u ON u.id=af.user_id
                         WHERE af.user_id IN ({placeholders})
                         ORDER BY af.created_at DESC LIMIT 50""", ids).fetchall()
    return jsonify([dict(r) for r in rows])

# ─────────────────────────────────────────────────────────────────────────────
# SOCIAL API — Challenges
# ─────────────────────────────────────────────────────────────────────────────
@app.route('/api/challenges', methods=['GET'])
@login_required
def api_get_challenges():
    db = get_db()
    rows = db.execute("""SELECT c.*, u.name as creator_name,
                         (SELECT COUNT(*) FROM challenge_participant WHERE challenge_id=c.id) as participant_count,
                         (SELECT progress FROM challenge_participant WHERE challenge_id=c.id AND user_id=?) as my_progress,
                         (SELECT joined_at FROM challenge_participant WHERE challenge_id=c.id AND user_id=?) as joined
                         FROM challenge c JOIN user u ON u.id=c.created_by
                         WHERE c.is_public=1 OR c.created_by=? ORDER BY c.created_at DESC""",
                      (session['user_id'],session['user_id'],session['user_id'])).fetchall()
    return jsonify([dict(r) for r in rows])

@app.route('/api/challenges', methods=['POST'])
@login_required
def api_create_challenge():
    data = request.get_json()
    db = get_db()
    db.execute("INSERT INTO challenge (name,description,start_date,end_date,goal_type,goal_value,created_by,is_public) VALUES (?,?,?,?,?,?,?,?)",
               (data['name'],data.get('description',''),data['start_date'],data['end_date'],
                data['goal_type'],data['goal_value'],session['user_id'],data.get('is_public',1)))
    db.commit()
    cid = db.execute("SELECT last_insert_rowid()").fetchone()[0]
    db.execute("INSERT INTO challenge_participant (user_id,challenge_id) VALUES (?,?)", (session['user_id'],cid))
    db.commit()
    _add_feed(db, session['user_id'], 'challenge_created', f"Created challenge: {data['name']} 🏅")
    db.commit()
    return jsonify({'success':True,'id':cid})

@app.route('/api/challenges/<int:cid>/join', methods=['POST'])
@login_required
def api_join_challenge(cid):
    db = get_db()
    try:
        db.execute("INSERT INTO challenge_participant (user_id,challenge_id) VALUES (?,?)", (session['user_id'],cid))
        db.commit()
        c = db.execute("SELECT name FROM challenge WHERE id=?", (cid,)).fetchone()
        _add_feed(db, session['user_id'], 'challenge_join', f"Joined challenge: {c['name']} 💪")
        count = db.execute("SELECT COUNT(*) FROM challenge_participant WHERE user_id=?", (session['user_id'],)).fetchone()[0]
        check_badges(db, session['user_id'], 'challenge_count', count)
        db.commit()
    except Exception:
        return jsonify({'error':'Already joined'}),409
    return jsonify({'success':True})

@app.route('/api/challenges/<int:cid>/leaderboard', methods=['GET'])
@login_required
def api_challenge_leaderboard(cid):
    db = get_db()
    rows = db.execute("""SELECT cp.user_id, cp.progress, u.name, u.email
                         FROM challenge_participant cp JOIN user u ON u.id=cp.user_id
                         WHERE cp.challenge_id=? ORDER BY cp.progress DESC""", (cid,)).fetchall()
    return jsonify([dict(r) for r in rows])

def _update_challenge_progress(db, user_id, activity_type, increment):
    today = date.today().isoformat()
    active_challenges = db.execute("""SELECT cp.id, c.goal_type FROM challenge_participant cp
                                      JOIN challenge c ON c.id=cp.challenge_id
                                      WHERE cp.user_id=? AND c.start_date<=? AND c.end_date>=?""",
                                   (user_id, today, today)).fetchall()
    for cp in active_challenges:
        if cp['goal_type'] == activity_type or cp['goal_type'] == 'both':
            db.execute("UPDATE challenge_participant SET progress=progress+? WHERE id=?",
                       (increment, cp['id']))

# ─────────────────────────────────────────────────────────────────────────────
# MESSAGING API
# ─────────────────────────────────────────────────────────────────────────────
@app.route('/api/messages/<int:friend_id>', methods=['GET'])
@login_required
def api_get_messages(friend_id):
    db = get_db()
    rows = db.execute("""SELECT m.*, u.name, u.email FROM message m JOIN user u ON u.id=m.sender_id
                         WHERE (sender_id=? AND receiver_id=?) OR (sender_id=? AND receiver_id=?)
                         ORDER BY timestamp ASC LIMIT 100""",
                      (session['user_id'],friend_id,friend_id,session['user_id'])).fetchall()
    db.execute("UPDATE message SET read_status=1 WHERE receiver_id=? AND sender_id=?",
               (session['user_id'], friend_id))
    db.commit()
    return jsonify([dict(r) for r in rows])

@app.route('/api/messages/send', methods=['POST'])
@login_required
def api_send_message():
    data = request.get_json()
    rid, content = data.get('receiver_id'), (data.get('content') or '').strip()
    if not content: return jsonify({'error':'Empty message'}),400
    db = get_db()
    db.execute("INSERT INTO message (sender_id,receiver_id,content) VALUES (?,?,?)",
               (session['user_id'], rid, content))
    db.commit()
    mid = db.execute("SELECT last_insert_rowid()").fetchone()[0]
    return jsonify({'id':mid,'success':True})

@app.route('/api/messages/unread_count', methods=['GET'])
@login_required
def api_unread_count():
    db = get_db()
    count = db.execute("SELECT COUNT(*) FROM message WHERE receiver_id=? AND read_status=0",
                       (session['user_id'],)).fetchone()[0]
    return jsonify({'count':count})

# ─────────────────────────────────────────────────────────────────────────────
# COMPETITIVE EVENTS API
# ─────────────────────────────────────────────────────────────────────────────
@app.route('/api/competitive_events', methods=['GET'])
@login_required
def api_competitive_events():
    db = get_db()
    rows = db.execute("""SELECT ce.*, u.name, u.email FROM competitive_event ce
                         JOIN user u ON u.id=ce.friend_id WHERE ce.user_id=?
                         ORDER BY ce.created_at DESC LIMIT 20""", (session['user_id'],)).fetchall()
    return jsonify([dict(r) for r in rows])

@app.route('/api/competitive_events/<int:eid>/notify', methods=['POST'])
@login_required
def api_notify_friend(eid):
    db = get_db()
    ev = db.execute("SELECT * FROM competitive_event WHERE id=? AND user_id=?",
                    (eid, session['user_id'])).fetchone()
    if not ev: return jsonify({'error':'Not found'}),404
    data = request.get_json()
    msg = data.get('message', f"I just beat your {ev['event_type'].replace('_',' ')} record! 😎")
    db.execute("INSERT INTO message (sender_id,receiver_id,content) VALUES (?,?,?)",
               (session['user_id'], ev['friend_id'], msg))
    db.execute("UPDATE competitive_event SET notified=1 WHERE id=?", (eid,))
    db.commit()
    return jsonify({'success':True})

# ─────────────────────────────────────────────────────────────────────────────
# WORKOUT PLAN API
# ─────────────────────────────────────────────────────────────────────────────
@app.route('/api/plan/generate', methods=['POST'])
@login_required
def api_generate_plan():
    data = request.get_json()
    u = get_user(session['user_id'])
    weeks = int(data.get('weeks', 4))
    name = data.get('name', f"{weeks}-Week Plan")
    plan_goal = data.get('goal', u['goal'])
    start = date.today()
    end = start + timedelta(weeks=weeks)
    db = get_db()
    # Deactivate existing plans
    db.execute("UPDATE workout_plan SET active=0 WHERE user_id=?", (session['user_id'],))
    db.execute("INSERT INTO workout_plan (user_id,name,start_date,end_date,goal,weeks,active) VALUES (?,?,?,?,?,?,1)",
               (session['user_id'], name, start.isoformat(), end.isoformat(), plan_goal, weeks))
    db.commit()
    pid = db.execute("SELECT last_insert_rowid()").fetchone()[0]
    workouts = generate_plan(u, weeks, plan_goal)
    for w in workouts:
        db.execute("INSERT INTO plan_workout (plan_id,week,day_label,workout_routine) VALUES (?,?,?,?)",
                   (pid, w['week'], w['day_label'], json.dumps(w['routine'])))
    db.commit()
    _add_feed(db, session['user_id'], 'plan', f"Generated {weeks}-week workout plan: {name} 📅")
    count = db.execute("SELECT COUNT(*) FROM workout_plan WHERE user_id=?", (session['user_id'],)).fetchone()[0]
    check_badges(db, session['user_id'], 'plan_count', count)
    award_xp(db, session['user_id'], 30, "Generated workout plan")
    db.commit()
    return jsonify({'success':True,'plan_id':pid})

@app.route('/api/plan/current', methods=['GET'])
@login_required
def api_current_plan():
    db = get_db()
    plan = db.execute("SELECT * FROM workout_plan WHERE user_id=? AND active=1 ORDER BY created_at DESC LIMIT 1",
                      (session['user_id'],)).fetchone()
    if not plan: return jsonify({'has_plan':False})
    workouts = db.execute("SELECT * FROM plan_workout WHERE plan_id=? ORDER BY week,id",
                          (plan['id'],)).fetchall()
    return jsonify({'has_plan':True,'plan':dict(plan),
                    'workouts':[{**dict(w),'routine':json.loads(w['workout_routine'])} for w in workouts]})

@app.route('/api/plan/<int:pid>', methods=['GET'])
@login_required
def api_get_plan(pid):
    db = get_db()
    plan = db.execute("SELECT * FROM workout_plan WHERE id=? AND user_id=?", (pid, session['user_id'])).fetchone()
    if not plan: return jsonify({'error':'Not found'}),404
    workouts = db.execute("SELECT * FROM plan_workout WHERE plan_id=? ORDER BY week,id", (pid,)).fetchall()
    return jsonify({'plan':dict(plan),'workouts':[{**dict(w),'routine':json.loads(w['workout_routine'])} for w in workouts]})

@app.route('/api/plan/<int:pid>/workout/<int:wid>/complete', methods=['PUT'])
@login_required
def api_complete_plan_workout(pid, wid):
    db = get_db()
    pw = db.execute("SELECT pw.* FROM plan_workout pw JOIN workout_plan wp ON wp.id=pw.plan_id WHERE pw.id=? AND wp.user_id=?",
                    (wid, session['user_id'])).fetchone()
    if not pw: return jsonify({'error':'Not found'}),404
    db.execute("UPDATE plan_workout SET completed=1,completed_at=? WHERE id=?",
               (datetime.utcnow().isoformat(), wid))
    db.commit()
    uid = session['user_id']
    award_xp(db, uid, 40, "Completed plan workout")
    db.commit()
    return jsonify({'success':True,'xp_earned':40})

# ─────────────────────────────────────────────────────────────────────────────
# HISTORY API
# ─────────────────────────────────────────────────────────────────────────────
@app.route('/api/history', methods=['GET'])
@login_required
def api_history():
    db = get_db()
    meal_dates = {r[0] for r in db.execute("SELECT DISTINCT date(logged_at) FROM meal WHERE user_id=?", (session['user_id'],)).fetchall()}
    workout_dates = {r[0] for r in db.execute("SELECT DISTINCT date FROM workout WHERE user_id=?", (session['user_id'],)).fetchall()}
    all_dates = sorted(meal_dates|workout_dates, reverse=True)[:30]
    result = []
    for d in all_dates:
        meals = db.execute("SELECT calories FROM meal WHERE user_id=? AND date(logged_at)=?", (session['user_id'],d)).fetchall()
        total = sum(r['calories'] or 0 for r in meals)
        mc = db.execute("SELECT COUNT(*) FROM meal WHERE user_id=? AND date(logged_at)=?", (session['user_id'],d)).fetchone()[0]
        w = db.execute("SELECT * FROM workout WHERE user_id=? AND date=? ORDER BY created_at DESC LIMIT 1", (session['user_id'],d)).fetchone()
        r_data = json.loads(w['routine']) if w and w['routine'] else {}
        result.append({'date':d,'total_calories':total,'meal_count':mc,
                       'workout_name':r_data.get('name') if w else None,
                       'workout_completed':bool(w['completed']) if w else False,
                       'workout_id':w['id'] if w else None})
    return jsonify(result)

@app.route('/api/history/<date_str>', methods=['GET'])
@login_required
def api_history_detail(date_str):
    u = get_user(session['user_id'])
    db = get_db()
    meals = [dict(r) for r in db.execute("SELECT * FROM meal WHERE user_id=? AND date(logged_at)=? ORDER BY logged_at",
                                          (session['user_id'],date_str)).fetchall()]
    total = sum(m['calories'] or 0 for m in meals)
    w = db.execute("SELECT * FROM workout WHERE user_id=? AND date=? ORDER BY created_at DESC LIMIT 1",
                   (session['user_id'],date_str)).fetchone()
    workout = {'id':w['id'],'routine':json.loads(w['routine'] or '{}'),'completed':bool(w['completed'])} if w else None
    return jsonify({'date':date_str,'meals':meals,'total_calories':total,
                    'target_calories':int(daily_calorie_target(u)),'workout':workout})

# ─────────────────────────────────────────────────────────────────────────────
def _seed_dummy_data():
    """Populate DB with realistic Indian dummy users for demo/testing."""
    import hashlib
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    dummy_users = [
        ("rahul.sharma@fitlog.demo", "Rahul Sharma", 28, "male", 72, 175, "moderately_active", "loss", 68),
        ("priya.patel@fitlog.demo", "Priya Patel", 26, "female", 58, 163, "active", "maintain", 58),
        ("amit.singh@fitlog.demo", "Amit Singh", 31, "male", 85, 180, "lightly_active", "loss", 78),
        ("deepika.nair@fitlog.demo", "Deepika Nair", 24, "female", 55, 160, "very_active", "maintain", 54),
        ("arjun.reddy@fitlog.demo", "Arjun Reddy", 29, "male", 78, 178, "active", "gain", 82),
        ("anjali.mehta@fitlog.demo", "Anjali Mehta", 27, "female", 62, 165, "moderately_active", "loss", 58),
        ("rohan.kapoor@fitlog.demo", "Rohan Kapoor", 33, "male", 90, 182, "lightly_active", "loss", 82),
        ("sneha.gupta@fitlog.demo", "Sneha Gupta", 25, "female", 57, 161, "active", "maintain", 57),
    ]

    indian_meals = [
        ("Masala Dosa with Sambar ~350 cal", 350),
        ("Chole Bhature ~600 cal", 600),
        ("Dal Makhani with Rice ~480 cal", 480),
        ("Paneer Tikka ~320 cal", 320),
        ("Biryani (Chicken) ~550 cal", 550),
        ("Idli Sambar (3 pieces) ~250 cal", 250),
        ("Aloo Paratha with Curd ~420 cal", 420),
        ("Rajma Chawal ~500 cal", 500),
        ("Butter Chicken with Naan ~650 cal", 650),
        ("Upma ~280 cal", 280),
        ("Poha ~200 cal", 200),
        ("Mango Lassi ~180 cal", 180),
        ("Grilled Paneer Wrap ~380 cal", 380),
        ("Egg Bhurji with Toast ~310 cal", 310),
        ("Protein Shake ~150 cal", 150),
    ]

    badge_ids = [r[0] for r in conn.execute("SELECT id FROM badge LIMIT 6").fetchall()]
    exercise_names = [r[0] for r in conn.execute("SELECT name FROM exercise LIMIT 10").fetchall()]

    import random as rnd
    from datetime import date, timedelta

    for email, name, age, gender, weight, height, activity, goal, target_w in dummy_users:
        # Skip if already exists
        if conn.execute("SELECT id FROM user WHERE email=?", (email,)).fetchone():
            continue
        pw_hash = generate_password_hash("FitLog2025!")
        xp = rnd.randint(150, 2400)
        level = get_level_from_xp(xp)
        meal_streak = rnd.randint(3, 45)
        workout_streak = rnd.randint(2, 30)
        conn.execute("""INSERT INTO user (email,password_hash,name,age,gender,weight,height,
            activity_level,goal,target_weight,xp,level,
            current_streak_meal,max_streak_meal,current_streak_workout,max_streak_workout)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (email, pw_hash, name, age, gender, weight, height,
             activity, goal, target_w, xp, level,
             meal_streak, meal_streak + rnd.randint(0,10),
             workout_streak, workout_streak + rnd.randint(0,8)))
        conn.commit()
        uid = conn.execute("SELECT id FROM user WHERE email=?", (email,)).fetchone()[0]

        # Seed meals for past 7 days
        for days_ago in range(7):
            d = (date.today() - timedelta(days=days_ago)).isoformat()
            n_meals = rnd.randint(2, 4)
            for _ in range(n_meals):
                meal_desc, meal_cals = rnd.choice(indian_meals)
                conn.execute("INSERT INTO meal (user_id,description,calories,logged_at) VALUES (?,?,?,?)",
                    (uid, meal_desc, meal_cals, d + "T" + f"{rnd.randint(7,20):02d}:{rnd.randint(0,59):02d}:00"))

        # Seed workouts for past 5 days
        for days_ago in range(5):
            d = (date.today() - timedelta(days=days_ago)).isoformat()
            if rnd.random() > 0.3:  # 70% chance of workout
                routine = {"name": rnd.choice(["Upper Body Strength","Full Body HIIT","Core & Cardio","Lower Body Power","Active Recovery"]),
                           "exercises": [{"name": n, "type": "strength", "sets": 3, "reps": "12-15", "target_muscles": "Full Body", "equipment": "none"}
                                        for n in rnd.sample(exercise_names or ["Push-Ups","Squats","Lunges"], min(3, len(exercise_names or ["Push-Ups"])))],
                           "warmup": [{"name": "Light Jog", "duration": "5 min"}],
                           "cooldown": [{"name": "Stretching", "duration": "5 min"}]}
                conn.execute("INSERT INTO workout (user_id,date,routine,completed,created_at) VALUES (?,?,?,1,?)",
                    (uid, d, json.dumps(routine), d + "T10:00:00"))

        # Award random badges
        for bid in rnd.sample(badge_ids, min(rnd.randint(1, 4), len(badge_ids))):
            try:
                conn.execute("INSERT INTO user_badge (user_id,badge_id) VALUES (?,?)", (uid, bid))
            except Exception:
                pass

        # Seed activity feed
        conn.execute("INSERT INTO activity_feed (user_id,activity_type,description,created_at) VALUES (?,?,?,?)",
            (uid, 'workout', f"Completed a workout 💪 ({workout_streak} day streak!)",
             (date.today() - timedelta(days=rnd.randint(0,2))).isoformat() + "T09:30:00"))
        conn.execute("INSERT INTO activity_feed (user_id,activity_type,description,created_at) VALUES (?,?,?,?)",
            (uid, 'meal', f"Logged {rnd.choice(indian_meals)[0]}",
             (date.today() - timedelta(days=rnd.randint(0,1))).isoformat() + "T12:00:00"))

        conn.commit()

    conn.close()


init_db()
if __name__ == '__main__':
    app.run(debug=True, port=5000)
