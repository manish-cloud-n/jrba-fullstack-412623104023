import os
import sqlite3
from pathlib import Path
from contextlib import closing
from datetime import date
from flask import Flask, jsonify, request, session
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import re
import pricing

app = Flask(__name__)
DATABASE_PATH = os.environ.get('DATABASE_PATH', 'arena.db')
APP_ENV = os.environ.get('APP_ENV', 'development')
SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-only-secret')
if APP_ENV == 'production' and SECRET_KEY in ('', 'dev-only-secret'):
    raise RuntimeError('SECRET_KEY must be set in production')
app.config.update(SECRET_KEY=SECRET_KEY, SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax', SESSION_COOKIE_SECURE=APP_ENV == 'production')
BASE_DIR = Path(__file__).resolve().parent
SEED_PASSWORDS = {
    'nandhini@aadukalam.in': 'Staff@2026',
    'arun@example.com': 'Arun@2026',
    'divya@example.com': 'Divya@2026',
    'farhan@example.com': 'Farhan@2026',
}

def get_db():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    return conn

def init_db():
    with closing(get_db()) as conn:
        for filename in ("schema.sql", "seed.sql"):
            conn.executescript(
                (BASE_DIR / filename).read_text()
            )

        for email, password in SEED_PASSWORDS.items():
            conn.execute(
                "UPDATE users SET password_hash = ? WHERE email = ?",
                (generate_password_hash(password), email)
            )

        conn.commit()

@app.get('/api/health')
def health():
    return jsonify(status='ok', env=APP_ENV)

@app.get('/api/courts')
def get_courts():
    sql = 'SELECT id,name,sport,price_per_hour FROM courts WHERE is_active=1'
    params = []
    sport = request.args.get('sport')
    if sport is not None:
        sql += ' AND sport = ? COLLATE NOCASE'
        params.append(sport)
    with closing(get_db()) as conn:
        courts = [dict(r) for r in conn.execute(sql + ' ORDER BY id', params)]
    return jsonify(count=len(courts), courts=courts)

@app.get('/api/courts/<int:court_id>')
def get_court(court_id):
    with closing(get_db()) as conn:
        court = conn.execute('SELECT id,name,sport,price_per_hour FROM courts WHERE id=? AND is_active=1', (court_id,)).fetchone()
    if court is None:
        return jsonify(error='Court not found'), 404
    return jsonify(dict(court))

@app.get('/api/courts/<int:court_id>/slots')
def get_slots(court_id):
    play_date = request.args.get('date', '')
    with closing(get_db()) as conn:
        if conn.execute('SELECT id FROM courts WHERE id=? AND is_active=1', (court_id,)).fetchone() is None:
            return jsonify(error='Court not found'), 404
        try:
            if date.fromisoformat(play_date).isoformat() != play_date:
                raise ValueError()
        except ValueError:
            return jsonify(error='Validation failed', details={'date':'Enter a valid date in YYYY-MM-DD format'}), 400
        bookings = conn.execute("SELECT start_hour,hours FROM bookings WHERE court_id=? AND play_date=? AND status='booked'", (court_id,play_date)).fetchall()
    booked = {h for b in bookings for h in range(b['start_hour'], b['start_hour']+b['hours'])}
    return jsonify(court_id=court_id, date=play_date, slots=[{'hour':h,'available':h not in booked} for h in range(6,22)])

@app.errorhandler(404)
def not_found(error):
    return jsonify(error='Not found'), 404

@app.errorhandler(405)
def method_not_allowed(error):
    return jsonify(error='Method not allowed'), 405

@app.errorhandler(500)
def internal_error(error):
    return jsonify(error='Internal server error'), 500

@app.get('/')
def home():
    return app.send_static_file('index.html')

def fail(message, status=400):
    return jsonify(error=message), status

def invalid(details):
    return jsonify(error='Validation failed', details=details), 400

def body():
    value = request.get_json(silent=True)
    return value if isinstance(value, dict) else None

def current_user():
    with closing(get_db()) as conn:
        row = conn.execute('SELECT id,name,email,role FROM users WHERE id=?', (session.get('user_id'),)).fetchone()
    return dict(row) if row else None

def login_required(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        if not current_user(): return fail('Login required', 401)
        return fn(*a, **kw)
    return wrapper

def staff_required(fn):
    @wraps(fn)
    @login_required
    def wrapper(*a, **kw):
        if current_user()['role'] != 'staff': return fail('Staff only', 403)
        return fn(*a, **kw)
    return wrapper

@app.post('/api/auth/register')
def register():
    d = body()
    if d is None: return fail('Request body must be JSON')
    name, email, password = (d.get(k) for k in ('name','email','password'))
    errors = {}
    if not isinstance(name,str) or not 2 <= len(name.strip()) <= 60: errors['name']='Use 2–60 characters'
    if not isinstance(email,str) or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email.strip()): errors['email']='Enter a valid email'
    if not isinstance(password,str) or len(password)<8 or not re.search(r'[A-Za-z]',password) or not re.search(r'\d',password): errors['password']='Use 8 characters with a letter and digit'
    if errors: return invalid(errors)
    with closing(get_db()) as conn:
        try:
            cur=conn.execute('INSERT INTO users(name,email,password_hash) VALUES(?,?,?)',(name.strip(),email.strip().lower(),generate_password_hash(password)))
            conn.commit()
        except sqlite3.IntegrityError: return fail('Email already registered',409)
        uid=cur.lastrowid
    session.clear(); session['user_id']=uid
    return jsonify(user=current_user()),201

@app.post('/api/auth/login')
def login():
    d=body()
    if d is None: return fail('Request body must be JSON')
    email,password=d.get('email'),d.get('password')
    if not isinstance(email,str) or not isinstance(password,str): return fail('Invalid email or password',401)
    with closing(get_db()) as conn:
        row=conn.execute('SELECT * FROM users WHERE email=?',(email.strip().lower(),)).fetchone()
    if not row or not check_password_hash(row['password_hash'],password): return fail('Invalid email or password',401)
    session.clear(); session['user_id']=row['id']
    return jsonify(user=current_user())

@app.post('/api/auth/logout')
def logout():
    session.clear(); return jsonify(status='logged out')

@app.get('/api/auth/me')
@login_required
def me(): return jsonify(user=current_user())

def valid_date(v):
    try: return isinstance(v,str) and date.fromisoformat(v).isoformat()==v
    except ValueError: return False

def validate(d):
    e={}
    for k,lo,hi in [('court_id',1,None),('start_hour',6,21),('hours',1,3)]:
        v=d.get(k)
        if type(v) is not int or v<lo or (hi is not None and v>hi): e[k]='Invalid '+k
    if not valid_date(d.get('date')): e['date']='Enter a valid YYYY-MM-DD date'
    if not e:
        msg=pricing.check_slot(d['start_hour'],d['hours'])
        if msg: e['slot']=msg
    return e

BOOK_SQL='SELECT b.*, c.name AS court_name FROM bookings b JOIN courts c ON c.id=b.court_id'

@app.get('/api/quote')
def quote_api():
    d=request.args.to_dict()
    for k in ('court_id','start_hour','hours'):
        try: d[k]=int(d.get(k,''))
        except ValueError: pass
    e=validate(d)
    if e: return invalid(e)
    with closing(get_db()) as conn:
        c=conn.execute('SELECT price_per_hour FROM courts WHERE id=? AND is_active=1',(d['court_id'],)).fetchone()
    if not c: return fail('Court not found',404)
    return jsonify(court_id=d['court_id'],date=d['date'],start_hour=d['start_hour'],hours=d['hours'],**pricing.quote(c[0],d['date'],d['start_hour'],d['hours']))

@app.post('/api/bookings')
@login_required
def book():
    d=body()
    if d is None: return fail('Request body must be JSON')
    e=validate(d)
    if e: return invalid(e)
    cid,day,start,hours=(d[k] for k in ('court_id','date','start_hour','hours'))
    with closing(get_db()) as conn:
        conn.execute('BEGIN IMMEDIATE')
        c=conn.execute('SELECT price_per_hour FROM courts WHERE id=? AND is_active=1',(cid,)).fetchone()
        if not c: return fail('Court not found',404)
        if conn.execute("SELECT id FROM bookings WHERE court_id=? AND play_date=? AND status='booked' AND start_hour<? AND start_hour+hours>?",(cid,day,start+hours,start)).fetchone(): return fail('Slot already booked',409)
        amount=pricing.quote(c[0],day,start,hours)['total']
        cur=conn.execute('INSERT INTO bookings(user_id,court_id,play_date,start_hour,hours,amount) VALUES(?,?,?,?,?,?)',(session['user_id'],cid,day,start,hours,amount))
        row=conn.execute(BOOK_SQL+' WHERE b.id=?',(cur.lastrowid,)).fetchone(); conn.commit()
    return jsonify(dict(row)),201

@app.get('/api/bookings/mine')
@login_required
def mine():
    with closing(get_db()) as conn:
        rows=[dict(r) for r in conn.execute(BOOK_SQL+' WHERE b.user_id=? ORDER BY b.play_date,b.start_hour',(session['user_id'],))]
    return jsonify(count=len(rows),bookings=rows)

@app.post('/api/bookings/<int:bid>/cancel')
@login_required
def cancel(bid):
    user=current_user()
    with closing(get_db()) as conn:
        conn.execute('BEGIN IMMEDIATE')
        row=conn.execute(BOOK_SQL+' WHERE b.id=?',(bid,)).fetchone()
        if not row: return fail('Booking not found',404)
        if row['user_id']!=user['id'] and user['role']!='staff': return fail('Not your booking',403)
        if row['status']=='cancelled': return fail('Booking already cancelled',409)
        conn.execute("UPDATE bookings SET status='cancelled' WHERE id=?",(bid,)); conn.commit()
        row=conn.execute(BOOK_SQL+' WHERE b.id=?',(bid,)).fetchone()
    return jsonify(dict(row))

# AI-assisted: Staff customer booking details
@app.get('/api/admin/bookings')
@app.get('/api/admin/bookings/all')
@staff_required
def admin():
    day = request.args.get('date')

    sql = """
        SELECT b.*,
               c.name AS court_name,
               u.name AS customer_name,
               u.email AS customer_email
        FROM bookings b
        JOIN courts c ON c.id = b.court_id
        JOIN users u ON u.id = b.user_id
    """

    params = []

    if day:
        if not valid_date(day):
            return invalid({'date': 'Invalid date'})

        sql += " WHERE b.play_date = ?"
        params.append(day)

    sql += " ORDER BY b.play_date, b.start_hour"

    with closing(get_db()) as conn:
        rows = [
            dict(r) for r in conn.execute(sql, params)
        ]

    return jsonify(
        count=len(rows),
        total_bookings=len(rows),
        booked=sum(r['status'] == 'booked' for r in rows),
        cancelled=sum(r['status'] == 'cancelled' for r in rows),
        bookings=rows
    )

if not os.path.exists(DATABASE_PATH):
    init_db()

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=False)
