import os, psycopg, secrets, hmac, json, csv, io
from flask import Flask, request, jsonify, send_from_directory, Response, session
app=Flask(__name__); app.secret_key=os.environ.get('SECRET_KEY',secrets.token_hex(32))
DB=os.environ.get('DATABASE_URL'); PIN=os.environ.get('HOST_PIN',''); CODE=os.environ.get('JUDGE_CODE','')
artists=['Madonna','Whitney Houston','Cyndi Lauper','Cher','Celine Dion','Britney Spears','Aqua','Mariah Carey','Michael Jackson']; limits=[30,25,20,15,10]
def db():
 c=psycopg.connect(DB)
 c.execute('SELECT pg_advisory_xact_lock(726190)')
 c.execute('CREATE TABLE IF NOT EXISTS judges(id TEXT PRIMARY KEY,name TEXT UNIQUE)')
 c.execute('CREATE UNIQUE INDEX IF NOT EXISTS judges_name_lower ON judges(lower(name))')
 c.execute('CREATE TABLE IF NOT EXISTS scores(j TEXT REFERENCES judges(id),a INTEGER,v TEXT,PRIMARY KEY(j,a))')
 c.execute('CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY,v TEXT)')
 return c
def setting(c,k):
 r=c.execute('SELECT v FROM settings WHERE k=%s',(k,)).fetchone(); return bool(r and r[0]=='1')
def host(): return session.get('host') is True
@app.get('/')
def home(): return send_from_directory('.', 'index.html')
@app.post('/api/login')
def login():
 d=request.json or {}; p=str(d.get('pin',''))
 if not PIN or not hmac.compare_digest(p,PIN): return jsonify(error='Invalid host PIN'),403
 session['host']=True; return jsonify(ok=True)
@app.post('/api/join')
def join():
 d=request.json or {}; name=str(d.get('name','')).strip()[:80]
 if not CODE or not hmac.compare_digest(str(d.get('code','')),CODE) or not name: return jsonify(error='Invalid code or name'),403
 with db() as c:
  if session.get('judge'):
   r=c.execute('SELECT name FROM judges WHERE id=%s',(session['judge'],)).fetchone()
   if r and r[0]==name:return jsonify(ok=True)
  if c.execute('SELECT 1 FROM judges WHERE lower(name)=lower(%s)',(name,)).fetchone():return jsonify(error='Name already registered; use original browser'),409
  if setting(c,'locked'):return jsonify(error='Judging locked'),409
  j=secrets.token_hex(24); c.execute('INSERT INTO judges VALUES(%s,%s)',(j,name)); session['judge']=j
 return jsonify(ok=True)
@app.route('/api/score',methods=['POST'])
def score():
 d=request.json or {}; j=session.get('judge'); a=d.get('a'); v=d.get('v')
 if not j or type(a)!=int or not 0<=a<9 or not isinstance(v,list) or len(v)!=5 or any(type(x)!=int or not 0<=x<=m for x,m in zip(v,limits)):return jsonify(error='Invalid score'),400
 with db() as c:
  if setting(c,'locked'):return jsonify(error='Judging locked'),409
  c.execute('INSERT INTO scores VALUES(%s,%s,%s) ON CONFLICT(j,a) DO UPDATE SET v=EXCLUDED.v',(j,a,json.dumps(v)))
 return jsonify(ok=True)
def results(c):
 rows=c.execute('SELECT j,a,v FROM scores').fetchall(); out=[]
 for a,n in enumerate(artists):
  vs=[json.loads(v) for j,i,v in rows if i==a]; count=len(vs); av=[sum(v[k] for v in vs)/count for k in range(5)] if count else [0]*5
  out.append(dict(a=a,name=n,count=count,total=sum(av),costume=av[2],criteria=av))
 return out
@app.get('/api/state')
def state():
 with db() as c:
  locked=setting(c,'locked'); reveal=setting(c,'reveal'); j=session.get('judge'); data=dict(locked=locked,reveal=reveal,host=host(),judge=bool(j),mine={a:json.loads(v) for a,v in c.execute('SELECT a,v FROM scores WHERE j=%s',(j,))})
  if host():data.update(judges=[dict(name=n,count=k) for n,k in c.execute('SELECT name,(SELECT COUNT(*) FROM scores WHERE j=judges.id) FROM judges')],results=results(c))
  elif reveal:data['results']=results(c)
 return jsonify(data)
@app.post('/api/control')
def control():
 if not host():return jsonify(error='Forbidden'),403
 d=request.json or {}; k=d.get('key'); v=bool(d.get('value'))
 if k not in ['locked','reveal']:return jsonify(error='Invalid'),400
 with db() as c:
  if k=='reveal' and v:
   n=c.execute('SELECT COUNT(*) FROM judges').fetchone()[0]; s=c.execute('SELECT COUNT(*) FROM scores').fetchone()[0]
   if not setting(c,'locked') or not n or s!=n*9:return jsonify(error='Lock judging and complete all scorecards first'),409
  if k=='locked' and not v:c.execute("INSERT INTO settings VALUES('reveal','0') ON CONFLICT(k) DO UPDATE SET v=EXCLUDED.v")
  c.execute('INSERT INTO settings VALUES(%s,%s) ON CONFLICT(k) DO UPDATE SET v=EXCLUDED.v',(k,str(int(v))))
 return jsonify(ok=True)
@app.get('/api/export')
def export():
 if not host():return 'Forbidden',403
 f=io.StringIO(); w=csv.writer(f); w.writerow(['Judge','Artist','Lip Sync','Stage Presence','Costume','Creativity','Audience','Total'])
 with db() as c:
  for n,a,v in c.execute('SELECT name,a,v FROM scores JOIN judges ON j=id ORDER BY name,a'):
   v=json.loads(v); w.writerow([("'"+n if n.startswith(('=','+','-','@')) else n),artists[a],*v,sum(v)])
 return Response('\ufeff'+f.getvalue(),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=mai-ball-scores.csv'})
@app.get('/qr')
def qr():
 import qrcode
 url=os.environ.get('RENDER_EXTERNAL_URL',request.url_root.rstrip('/')).rstrip('/')+'/'+'?view=judge'; f=io.BytesIO(); qrcode.make(url).save(f,format='PNG'); return Response(f.getvalue(),mimetype='image/png')
