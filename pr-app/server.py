import os
import io
import csv
import json
import hmac
import uuid
import base64
import hashlib
import secrets
import pyotp
from datetime import datetime, date, timedelta, timezone
from functools import wraps
from pathlib import Path
from flask import Flask, request, jsonify, g, make_response, send_from_directory, abort
from flask.json.provider import DefaultJSONProvider
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.exceptions import HTTPException
from psycopg import connect
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

ROOT = Path(__file__).resolve().parent
app = Flask(__name__, static_folder=None)
class ISOJSONProvider(DefaultJSONProvider):
    def default(self, value):
        if isinstance(value, (date, datetime)):
            return value.isoformat()
        if isinstance(value, uuid.UUID):
            return str(value)
        return super().default(value)
app.json = ISOJSONProvider(app)
app.config['MAX_CONTENT_LENGTH'] = 6 * 1024 * 1024
limiter = Limiter(get_remote_address, app=app, default_limits=['300 per hour'], storage_uri='memory://')
COOKIE = 'bjk_pr_session'
DB_URL = os.environ.get('DATABASE_URL')
SETUP = os.environ.get('SETUP_SECRET', '')
PRODUCTION = os.environ.get('NODE_ENV', 'production') == 'production'
PUBLIC_HOST = os.environ.get('PUBLIC_HOSTNAME') or os.environ.get('RENDER_EXTERNAL_HOSTNAME') or 'localhost'

def ident():
    return str(uuid.uuid4())

def digest(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()

def txt(value, limit=500):
    return str(value or '').strip()[:limit]

def good_email(value):
    return isinstance(value, str) and 3 < len(value) < 255 and '@' in value and '.' in value.split('@')[-1] and all(c not in value for c in ' \r\n\t')

def good_pw(value):
    return isinstance(value, str) and 12 <= len(value) <= 128

def fail(message, status=400):
    return jsonify(error=message), status

def db():
    if not hasattr(g, 'db'):
        if not DB_URL:
            abort(503)
        g.db = connect(DB_URL, row_factory=dict_row)
    return g.db

def q(sql, params=(), one=False):
    cur = db().execute(sql, params)
    if cur.description is None:
        return None
    return cur.fetchone() if one else cur.fetchall()

def changes(actor, entity, entity_id, operation, before=None, after=None):
    q('INSERT INTO changes (actor_id,entity,entity_id,operation,before_data,after_data) VALUES (%s,%s,%s,%s,%s,%s)',
      (actor, entity, str(entity_id), operation, Jsonb(before) if before is not None else None, Jsonb(after) if after is not None else None))

@app.teardown_appcontext
def close_db(exception):
    con = g.pop('db', None)
    if con:
        try:
            if exception or getattr(g, 'rollback', False):
                con.rollback()
            else:
                con.commit()
        finally:
            con.close()

@app.errorhandler(Exception)
def unhandled(exc):
    if isinstance(exc, HTTPException):
        if request.path.startswith('/api/'):
            return fail(exc.description, exc.code)
        return exc
    g.rollback = True
    app.logger.exception('API error: %s', type(exc).__name__)
    return fail('De bewerking kon niet worden uitgevoerd. Controleer de invoer of probeer opnieuw.', 500)

@app.after_request
def secure_headers(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['Permissions-Policy'] = 'camera=(), microphone=(), geolocation=()'
    response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
    if request.path.startswith('/api/'):
        response.headers['Cache-Control'] = 'no-store'
    return response

@app.before_request
def origin_guard():
    if request.method in ('POST', 'PATCH', 'PUT', 'DELETE'):
        origin = request.headers.get('Origin')
        if not origin:
            return fail('Herkomst ontbreekt', 403)
        from urllib.parse import urlparse
        u = urlparse(origin)
        allowed_hosts = {PUBLIC_HOST.lower(), (os.environ.get('RENDER_EXTERNAL_HOSTNAME') or '').lower()}
        local_dev = not PRODUCTION and u.hostname in ('localhost', '127.0.0.1')
        if not (local_dev or (u.scheme == 'https' and u.hostname in allowed_hosts)):
            return fail('Ongeldige herkomst', 403)

def auth(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        token = request.cookies.get(COOKIE, '')
        if len(token) < 20:
            return fail('Log eerst in', 401)
        user = q('SELECT u.id,u.email,u.name,u.role,u.active,(u.mfa_secret IS NOT NULL) AS mfa_enrolled,s.mfa_ok FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=%s AND s.expires_at>now()',
                 (digest(token),), one=True)
        if not user or not user['active']:
            return fail('Sessie verlopen', 401)
        g.user = user
        if user['role'] == 'admin' and not user['mfa_ok'] and request.endpoint not in ('me', 'logout', 'mfa_setup', 'mfa_verify'):
            return fail('Tweestapsverificatie vereist voordat je het beheer kunt openen', 428)
        return fn(*args, **kwargs)
    return wrapped

def admin(fn):
    @wraps(fn)
    @auth
    def wrapped(*args, **kwargs):
        if g.user['role'] != 'admin':
            return fail('Alleen beheerders', 403)
        return fn(*args, **kwargs)
    return wrapped

@app.get('/health')
def health():
    try:
        q('SELECT 1')
        return jsonify(status='ok', database='connected')
    except Exception:
        g.rollback = True
        return jsonify(status='unavailable'), 503

@app.get('/api/setup-state')
def setup_state():
    n = q('SELECT count(*) AS n FROM users', one=True)['n']
    return jsonify(needs_setup=n == 0, setup_enabled=len(SETUP) >= 24)

@app.post('/api/setup')
@limiter.limit('5 per 30 minutes')
def setup_admin():
    data = request.get_json(silent=True) or {}
    email = txt(data.get('email'), 254).lower()
    password = data.get('password')
    name = txt(data.get('name'), 100)
    token = str(data.get('secret', ''))
    if len(SETUP) < 24:
        return fail('Activeringscode niet geconfigureerd', 503)
    if not hmac.compare_digest(digest(SETUP), digest(token)):
        return fail('Onjuiste activeringscode', 403)
    if not good_email(email) or not good_pw(password) or not name:
        return fail('Vul naam, e-mail en een wachtwoord van minimaal 12 tekens in')
    with db().transaction():
        q('LOCK TABLE users IN SHARE ROW EXCLUSIVE MODE')
        if q('SELECT count(*) AS n FROM users', one=True)['n']:
            return fail('Beheerder is al geactiveerd', 409)
        identifier = ident()
        q('INSERT INTO users(id,email,name,role,password_hash) VALUES(%s,%s,%s,%s,%s)',
          (identifier, email, name, 'admin', generate_password_hash(password, method='scrypt')))
        changes(identifier, 'user', identifier, 'initial_setup')
    return jsonify(ok=True)

@app.post('/api/login')
@limiter.limit('8 per 15 minutes')
def login():
    data = request.get_json(silent=True) or {}
    email = txt(data.get('email'), 254).lower()
    password = data.get('password')
    if not good_email(email) or not isinstance(password, str):
        return fail('Inloggen mislukt', 401)
    user = q('SELECT * FROM users WHERE email=%s', (email,), one=True)
    if not user or not user['active'] or (user['locked_until'] and user['locked_until'] > datetime.now(timezone.utc)):
        return fail('Inloggen mislukt of account tijdelijk geblokkeerd', 401)
    if not check_password_hash(user['password_hash'], password):
        q("UPDATE users SET failed=failed+1,locked_until=CASE WHEN failed>=4 THEN now()+interval '15 minutes' ELSE locked_until END WHERE id=%s", (user['id'],))
        return fail('Inloggen mislukt of account tijdelijk geblokkeerd', 401)
    q('UPDATE users SET failed=0,locked_until=NULL WHERE id=%s', (user['id'],))
    token = secrets.token_urlsafe(32)
    q("INSERT INTO sessions(token_hash,user_id,expires_at,mfa_ok) VALUES(%s,%s,now()+interval '7 days',%s)", (digest(token), user['id'],user['role'] != 'admin'))
    response = jsonify(ok=True, mfa_required=user['role']=='admin', user={'name': user['name'], 'role': user['role'], 'email': user['email']})
    response.set_cookie(COOKIE, token, max_age=7*86400, secure=PRODUCTION, httponly=True, samesite='Strict', path='/')
    return response

@app.post('/api/logout')
@auth
def logout():
    token = request.cookies.get(COOKIE, '')
    q('DELETE FROM sessions WHERE token_hash=%s', (digest(token),))
    response = jsonify(ok=True)
    response.delete_cookie(COOKIE, secure=PRODUCTION, httponly=True, samesite='Strict', path='/')
    return response

@app.get('/api/me')
@auth
def me():
    return jsonify(user=g.user, needs_mfa=g.user['role']=='admin' and not g.user['mfa_ok'])

@app.get('/api/mfa/setup')
@auth
def mfa_setup():
    if g.user['role'] != 'admin':
        return fail('Alleen beheerders', 403)
    with db().transaction():
        q('UPDATE users SET mfa_pending_secret=%s WHERE id=%s AND mfa_secret IS NULL AND mfa_pending_secret IS NULL',
          (pyotp.random_base32(),g.user['id']))
        user=q('SELECT mfa_secret,mfa_pending_secret,email FROM users WHERE id=%s',(g.user['id'],),one=True)
        if user['mfa_secret']:
            return fail('Authenticator is al gekoppeld',409)
        seed=user['mfa_pending_secret']
    return jsonify(secret=seed,uri=pyotp.TOTP(seed).provisioning_uri(name=user['email'],issuer_name='BJK PR'))

@app.post('/api/mfa/verify')
@auth
@limiter.limit('8 per 15 minutes')
def mfa_verify():
    code=txt((request.get_json(silent=True) or {}).get('code'),12)
    if len(code)!=6 or not code.isascii() or not code.isdecimal():
        return fail('Voer een zescijferige code in',400)
    with db().transaction():
        user=q('SELECT mfa_secret,mfa_pending_secret,mfa_last_step FROM users WHERE id=%s FOR UPDATE',(g.user['id'],),one=True)
        if not user or g.user['role']!='admin':
            return fail('Alleen beheerders',403)
        enrolled=bool(user['mfa_secret'])
        secret=user['mfa_secret'] or user['mfa_pending_secret']
        if not secret:
            return fail('Koppel eerst een authenticator-app',409)
        totp=pyotp.TOTP(secret)
        current=int(datetime.now(timezone.utc).timestamp()//30)
        matched=next((step for step in (current-1,current,current+1)
                      if hmac.compare_digest(totp.at(step*30),code)),None)
        if matched is None or (user['mfa_last_step'] is not None and matched<=user['mfa_last_step']):
            return fail('Code onjuist, verlopen of al gebruikt',401)
        q('UPDATE users SET mfa_secret=%s,mfa_pending_secret=NULL,mfa_last_step=%s WHERE id=%s',
          (secret,matched,g.user['id']))
        q('UPDATE sessions SET mfa_ok=TRUE WHERE token_hash=%s AND user_id=%s',
          (digest(request.cookies.get(COOKIE,'')),g.user['id']))
        if not enrolled:
            changes(g.user['id'],'user',g.user['id'],'mfa_enrolled')
    return jsonify(ok=True)

@app.post('/api/password/change')
@auth
@limiter.limit('8 per hour')
def change_password():
    data=request.get_json(silent=True) or {}
    current=data.get('current_password')
    new=data.get('new_password')
    if not isinstance(current,str) or not good_pw(new) or current==new:
        return fail('Controleer je huidige en nieuwe wachtwoord (minimaal 12 tekens).')
    with db().transaction():
        account=q('SELECT password_hash FROM users WHERE id=%s FOR UPDATE',(g.user['id'],),one=True)
        if not account or not check_password_hash(account['password_hash'],current):
            return fail('Huidig wachtwoord onjuist',403)
        q('UPDATE users SET password_hash=%s,failed=0,locked_until=NULL WHERE id=%s',
          (generate_password_hash(new,method='scrypt'),g.user['id']))
        q('DELETE FROM sessions WHERE user_id=%s',(g.user['id'],))
        changes(g.user['id'],'user',g.user['id'],'password_changed')
    response=jsonify(ok=True,message='Wachtwoord gewijzigd. Log opnieuw in.')
    response.delete_cookie(COOKIE,secure=PRODUCTION,httponly=True,samesite='Strict',path='/')
    return response

@app.get('/api/groups')
@auth
def groups():
    return jsonify(groups=q('SELECT id,name,description FROM workgroups WHERE active ORDER BY name'))

@app.post('/api/groups')
@admin
def add_group():
    data = request.get_json(silent=True) or {}
    name, description = txt(data.get('name'), 90), txt(data.get('description'), 1000)
    if len(name) < 2:
        return fail('Geef een werkgroepnaam op')
    identifier = ident()
    with db().transaction():
        q('INSERT INTO workgroups(id,name,description) VALUES(%s,%s,%s)', (identifier, name, description))
        changes(g.user['id'], 'group', identifier, 'create', after={'name':name})
    return jsonify(id=identifier), 201

@app.patch('/api/groups/<uuid:gid>')
@admin
def edit_group(gid):
    data = request.get_json(silent=True) or {}
    name=txt(data.get('name'),90)
    if len(name) < 2:
        return fail('Ongeldige werkgroepnaam')
    with db().transaction():
        before=q('SELECT name,description FROM workgroups WHERE id=%s FOR UPDATE',(str(gid),),one=True)
        if not before:
            return fail('Werkgroep ontbreekt',404)
        q('UPDATE workgroups SET name=%s,description=%s WHERE id=%s',(name,txt(data.get('description'),1000),str(gid)))
        changes(g.user['id'],'group',str(gid),'update',before,{'name':name})
    return jsonify(ok=True)

@app.get('/api/users')
@admin
def get_users():
    return jsonify(users=q('SELECT id,email,name,role,active,created_at FROM users ORDER BY name'))

@app.patch('/api/users/<uuid:uid>')
@admin
def edit_user(uid):
    data=request.get_json(silent=True) or {}
    role,active=data.get('role'),data.get('active')
    if role not in ('admin','member') or type(active) is not bool:
        return fail('Ongeldige rol of status')
    if str(uid)==str(g.user['id']) and (role!='admin' or not active):
        return fail('Je kunt niet je eigen beheerdersaccount blokkeren')
    with db().transaction():
        before=q('SELECT id,role,active FROM users WHERE id=%s FOR UPDATE',(str(uid),),one=True)
        if not before:
            return fail('Gebruiker ontbreekt',404)
        q('UPDATE users SET role=%s,active=%s WHERE id=%s',(role,active,str(uid)))
        # Revoke existing sessions whenever the role or account state changes.
        # This prevents a member's MFA-exempt session from being reused as an admin.
        if before['role']!=role or before['active']!=active:
            q('DELETE FROM sessions WHERE user_id=%s',(str(uid),))
        changes(g.user['id'],'user',str(uid),'permissions',before,{'role':role,'active':active})
    return jsonify(ok=True)

@app.post('/api/invitations')
@admin
@limiter.limit('20 per hour')
def invite():
    data=request.get_json(silent=True) or {}
    email,role=txt(data.get('email'),254).lower(),data.get('role','member')
    if not good_email(email) or role not in ('admin','member'):
        return fail('Ongeldige uitnodiging')
    if q('SELECT 1 FROM users WHERE email=%s',(email,),one=True):
        return fail('Gebruiker bestaat al',409)
    token=secrets.token_urlsafe(32)
    identifier=ident()
    q("INSERT INTO invites(id,email,role,token_hash,creator_id,expires_at) VALUES(%s,%s,%s,%s,%s,now()+interval '7 days')",
      (identifier,email,role,digest(token),g.user['id']))
    link='https://'+PUBLIC_HOST+'/?invite='+token
    return jsonify(id=identifier,link=link,email=email,expires_in_days=7),201

@app.get('/api/invitations')
@admin
def invitations():
    return jsonify(invitations=q('SELECT id,email,role,expires_at,used_at,revoked_at FROM invites ORDER BY created_at DESC LIMIT 100'))

@app.post('/api/invitations/<uuid:inv>/revoke')
@admin
def revoke_invite(inv):
    q('UPDATE invites SET revoked_at=now() WHERE id=%s AND used_at IS NULL',(str(inv),))
    return jsonify(ok=True)

@app.get('/api/invite-details')
@limiter.limit('30 per hour')
def invite_details():
    token=txt(request.args.get('token'),150)
    row=q('SELECT email,role FROM invites WHERE token_hash=%s AND used_at IS NULL AND revoked_at IS NULL AND expires_at>now()',(digest(token),),one=True)
    return jsonify(row) if row else fail('Uitnodiging is verlopen of ongeldig',404)

@app.post('/api/accept-invite')
@limiter.limit('8 per 30 minutes')
def accept_invite():
    data=request.get_json(silent=True) or {}
    token=txt(data.get('token'),150)
    name=txt(data.get('name'),100)
    password=data.get('password')
    if not name or not good_pw(password):
        return fail('Naam en wachtwoord van minimaal 12 tekens zijn vereist')
    with db().transaction():
        invite=q('SELECT * FROM invites WHERE token_hash=%s AND used_at IS NULL AND revoked_at IS NULL AND expires_at>now() FOR UPDATE',(digest(token),),one=True)
        if not invite:
            return fail('Uitnodiging is verlopen of ongeldig',410)
        identifier=ident()
        q('INSERT INTO users(id,email,name,role,password_hash) VALUES (%s,%s,%s,%s,%s)',
          (identifier,invite['email'],name,invite['role'],generate_password_hash(password,method='scrypt')))
        q('UPDATE invites SET used_at=now() WHERE id=%s',(invite['id'],))
        changes(identifier,'user',identifier,'accept_invite')
    return jsonify(ok=True)

STATUSES={'new','planned','doing','blocked','done','cancelled'}
PRIORITIES={'high','normal','low'}
def validate_task(data):
    title=txt(data.get('title'),160)
    group=txt(data.get('workgroup_id'),50)
    if not title or not group:
        raise ValueError('Actie en werkgroep zijn verplicht')
    status=data.get('status','planned')
    priority=data.get('priority','normal')
    progress=int(data.get('progress',0))
    if status not in STATUSES or priority not in PRIORITIES or progress<0 or progress>100:
        raise ValueError('Ongeldige status, prioriteit of voortgang')
    if status=='done':
        progress=100
    if status!='done' and progress==100:
        raise ValueError('Zet de status op Afgerond bij 100%')
    dates=[]
    for field in ('start_date','end_date'):
        raw=data.get(field)
        dates.append(date.fromisoformat(raw) if raw else None)
    if dates[0] and dates[1] and dates[1]<dates[0]:
        raise ValueError('Deadline ligt voor startdatum')
    evidence=txt(data.get('evidence'),500)
    if evidence and not evidence.lower().startswith('https://'):
        raise ValueError('Bewijslink moet beginnen met https://')
    return {'title':title,'description':txt(data.get('description'),5000),'workgroup_id':group,
        'owner':txt(data.get('owner'),100),'start_date':dates[0],'end_date':dates[1],
        'status':status,'priority':priority,'progress':progress,'milestone':bool(data.get('milestone')),
        'evidence':evidence or None,'validation':data.get('validation') if data.get('validation')=='needs_review' else 'confirmed'}

def validate_dependencies(task_id, deps):
    if not isinstance(deps,list) or len(deps)>30 or len(set(deps))!=len(deps):
        raise ValueError('Ongeldige afhankelijkheden')
    for predecessor in deps:
        uuid.UUID(predecessor)
        if str(predecessor)==str(task_id):
            raise ValueError('Actie mag niet van zichzelf afhangen')
    if not deps:
        return
    count=q('SELECT count(*) AS n FROM tasks WHERE id=ANY(%s::uuid[]) AND archived_at IS NULL',(deps,),one=True)['n']
    if count!=len(deps):
        raise ValueError('Afhankelijkheid verwijst naar onbekende actie')
    chain=q('WITH RECURSIVE tree(n) AS (SELECT unnest(%s::uuid[]) UNION SELECT d.predecessor FROM dependencies d JOIN tree t ON d.task_id=t.n) SELECT DISTINCT n FROM tree',(deps,))
    if any(str(i['n'])==str(task_id) for i in chain):
        raise ValueError('Circulaire afhankelijkheid')

def task_list():
    return """SELECT t.*,w.name AS group_name,
    COALESCE((SELECT array_agg(predecessor::text) FROM dependencies WHERE task_id=t.id),ARRAY[]::text[]) dependencies,
    (SELECT count(*) FROM comments WHERE task_id=t.id) comments_count,
    (SELECT count(*) FROM files WHERE task_id=t.id) files_count
    FROM tasks t JOIN workgroups w ON w.id=t.workgroup_id"""

def serial(task):
    return {k:(str(v) if isinstance(v,uuid.UUID) else v) for k,v in task.items()}

@app.get('/api/tasks')
@auth
def tasks():
    return jsonify(tasks=q(task_list()+' WHERE t.archived_at IS NULL ORDER BY t.start_date NULLS LAST,t.title'))

@app.get('/api/tasks/<uuid:tid>')
@auth
def task_detail(tid):
    task=q(task_list()+' WHERE t.id=%s AND t.archived_at IS NULL',(str(tid),),one=True)
    if not task:
        return fail('Actie ontbreekt',404)
    comments=q('SELECT c.id,c.body,c.created_at,u.name author FROM comments c JOIN users u ON u.id=c.author_id WHERE task_id=%s ORDER BY c.created_at',(str(tid),))
    files=q('SELECT id,filename,mime,size,created_at FROM files WHERE task_id=%s ORDER BY created_at',(str(tid),))
    history=q("SELECT c.id,c.operation,c.at,c.before_data,c.after_data,u.name actor FROM changes c LEFT JOIN users u ON u.id=c.actor_id WHERE c.entity='task' AND c.entity_id=%s ORDER BY c.id DESC LIMIT 100",(str(tid),))
    return jsonify(task=task,comments=comments,files=files,history=history)

def insert_task(data, actor, import_id=None, source_id=None, source_file=None):
    tid=ident()
    columns=list(data)
    q('INSERT INTO tasks (id,created_by,updated_by,import_id,source_id,source_file,'+','.join(columns)+') VALUES (%s,%s,%s,%s,%s,%s,'+','.join(['%s']*len(columns))+')',
      (tid,actor,actor,import_id,source_id,source_file,*list(data.values())))
    return tid

@app.post('/api/tasks')
@auth
def new_task():
    data=request.get_json(silent=True) or {}
    try:
        validated=validate_task(data)
        deps=data.get('dependencies',[])
        with db().transaction():
            validate_dependencies(ident(),deps)
            if not q('SELECT id FROM workgroups WHERE id=%s',(validated['workgroup_id'],),one=True):
                return fail('Onbekende werkgroep')
            tid=insert_task(validated,g.user['id'])
            for dependency in deps:
                q('INSERT INTO dependencies(task_id,predecessor) VALUES (%s,%s)',(tid,dependency))
            changes(g.user['id'],'task',tid,'create',after={'title':validated['title']})
        return jsonify(id=tid),201
    except (ValueError,TypeError) as err:
        return fail(str(err))

@app.patch('/api/tasks/<uuid:tid>')
@auth
def update_task(tid):
    data=request.get_json(silent=True) or {}
    try:
        validated=validate_task(data)
        deps=data.get('dependencies',[])
        version=int(data.get('version',0))
        with db().transaction():
            before=q('SELECT * FROM tasks WHERE id=%s AND archived_at IS NULL FOR UPDATE',(str(tid),),one=True)
            if not before:
                return fail('Actie ontbreekt',404)
            if version!=before['version']:
                return fail('Actie is tussentijds gewijzigd. Vernieuw de pagina.',409)
            validate_dependencies(str(tid),deps)
            cols=list(validated)
            q('UPDATE tasks SET '+','.join(c+'=%s' for c in cols)+',version=version+1,updated_by=%s,updated_at=now() WHERE id=%s',
              (*list(validated.values()),g.user['id'],str(tid)))
            q('DELETE FROM dependencies WHERE task_id=%s',(str(tid),))
            for predecessor in deps:
                q('INSERT INTO dependencies(task_id,predecessor) VALUES(%s,%s)',(str(tid),predecessor))
            changes(g.user['id'],'task',str(tid),'update',
                    {k:str(before.get(k)) for k in ('title','status','start_date','end_date','progress','owner','version')},
                    {k:str(validated.get(k)) for k in ('title','status','start_date','end_date','progress','owner')})
        return jsonify(ok=True,version=version+1)
    except (ValueError,TypeError) as err:
        return fail(str(err))

@app.post('/api/tasks/<uuid:tid>/archive')
@admin
def archive_task(tid):
    before=q('SELECT title,archived_at FROM tasks WHERE id=%s',(str(tid),),one=True)
    if not before:
        return fail('Actie ontbreekt',404)
    q('UPDATE tasks SET archived_at=now(),version=version+1 WHERE id=%s',(str(tid),))
    changes(g.user['id'],'task',str(tid),'archive',before)
    return jsonify(ok=True)

@app.post('/api/tasks/<uuid:tid>/comments')
@auth
def add_comment(tid):
    body=txt((request.get_json(silent=True) or {}).get('body'),3000)
    if not body:
        return fail('Opmerking is leeg')
    cid=ident()
    with db().transaction():
        q('INSERT INTO comments(id,task_id,author_id,body) VALUES(%s,%s,%s,%s)',(cid,str(tid),g.user['id'],body))
        changes(g.user['id'],'comment',cid,'create',after={'task_id':str(tid)})
    return jsonify(id=cid),201

FILETYPES={'application/pdf','image/jpeg','image/png',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet','text/plain','text/csv'}
@app.post('/api/tasks/<uuid:tid>/files')
@auth
def add_file(tid):
    f=request.files.get('file')
    if not f or f.mimetype not in FILETYPES:
        return fail('Alleen PDF, Word, Excel, tekst, CSV, JPG en PNG')
    content=f.read(5*1024*1024+1)
    if len(content)>5*1024*1024:
        return fail('Maximale bestandsgrootte is 5 MB',413)
    import re
    filename=re.sub(r'[^a-zA-Z0-9._ ()À-ÿ-]','_',f.filename or 'bestand')[:180]
    identifier=ident()
    with db().transaction():
        q('INSERT INTO files(id,task_id,author_id,filename,mime,content,size) VALUES(%s,%s,%s,%s,%s,%s,%s)',
          (identifier,str(tid),g.user['id'],filename,f.mimetype,content,len(content)))
        changes(g.user['id'],'file',identifier,'upload',after={'filename':filename,'size':len(content)})
    return jsonify(id=identifier),201

@app.get('/api/files/<uuid:fid>')
@auth
def get_file(fid):
    row=q('SELECT filename,content FROM files WHERE id=%s',(str(fid),),one=True)
    if not row:
        return fail('Bestand ontbreekt',404)
    from urllib.parse import quote
    response=make_response(bytes(row['content']))
    response.headers['Content-Type']='application/octet-stream'
    response.headers['Content-Disposition']="attachment; filename*=UTF-8''"+quote(row['filename'])
    return response

@app.get('/api/decisions')
@auth
def decisions():
    return jsonify(decisions=q('SELECT d.*,w.name group_name FROM decisions d LEFT JOIN workgroups w ON w.id=d.workgroup_id ORDER BY created_at DESC'))

@app.post('/api/decisions')
@auth
def add_decision():
    data=request.get_json(silent=True) or {}
    title=txt(data.get('title'),160)
    if not title:
        return fail('Titel is verplicht')
    identifier=ident()
    with db().transaction():
        q('INSERT INTO decisions(id,title,detail,status,workgroup_id,due_date,created_by) VALUES(%s,%s,%s,%s,%s,%s,%s)',
          (identifier,title,txt(data.get('detail'),5000),'proposed',data.get('workgroup_id') or None,data.get('due_date') or None,g.user['id']))
        changes(g.user['id'],'decision',identifier,'propose',after={'title':title})
    return jsonify(id=identifier),201

@app.patch('/api/decisions/<uuid:did>')
@admin
def decision_status(did):
    status=(request.get_json(silent=True) or {}).get('status')
    if status not in ('open','proposed','approved','rejected'):
        return fail('Ongeldige status')
    with db().transaction():
        old=q('SELECT * FROM decisions WHERE id=%s FOR UPDATE',(str(did),),one=True)
        if not old:
            return fail('Besluit ontbreekt',404)
        q('UPDATE decisions SET status=%s,decided_by=%s,decided_at=%s WHERE id=%s',
          (status,g.user['id'] if status in ('approved','rejected') else None,
           datetime.now(timezone.utc) if status in ('approved','rejected') else None,str(did)))
        changes(g.user['id'],'decision',str(did),'decision_status',{'status':old['status']},{'status':status})
    return jsonify(ok=True)

@app.get('/api/audit')
@admin
def audit():
    return jsonify(events=q('SELECT c.id,c.at,c.entity,c.entity_id,c.operation,u.name actor FROM changes c LEFT JOIN users u ON c.actor_id=u.id ORDER BY c.id DESC LIMIT 200'))

def normal_import(row,workgroups,filename,line):
    gname=txt(row.get('group') or row.get('werkgroep') or row.get('Spoor'),100)
    group=next((x for x in workgroups if x['name'].lower()==gname.lower()),None)
    remap={'OPEN':'new','GEPLAND':'planned','IN UITVOERING':'doing','GEBLOKKEERD':'blocked','AFGEROND':'done','VERVALLEN':'cancelled'}
    raw_status=txt(row.get('status') or row.get('Status')).upper()
    item={'title':txt(row.get('title') or row.get('Actie') or row.get('Taak / besluit'),160),
        'description':txt(row.get('description') or row.get('Resultaat / deliverable'),5000),
        'workgroup_id':str(group['id']) if group else None,'group_name':gname,
        'owner':txt(row.get('owner') or row.get('Eigenaar'),100),
        'start_date':row.get('start_date') or row.get('start') or None,
        'end_date':row.get('end_date') or row.get('deadline') or row.get('end') or None,
        'status':raw_status.lower() if raw_status.lower() in STATUSES else remap.get(raw_status,'planned'),
        'priority':txt(row.get('priority')).lower() if txt(row.get('priority')).lower() in PRIORITIES else 'normal',
        'progress':int(row.get('progress') or 0),'milestone':str(row.get('milestone','')).lower()=='true',
        'source_id':txt(row.get('source_id') or row.get('ID'),80),'source_file':filename,
        'validation':'needs_review','issues':[],'row':line}
    if not item['title']:
        item['issues'].append('Titel ontbreekt')
    if not item['workgroup_id']:
        item['issues'].append('Werkgroep ontbreekt')
    try:
        validate_task(item)
    except Exception as exc:
        item['issues'].append(str(exc))
    return item

@app.post('/api/import/preview')
@admin
def import_preview():
    file=request.files.get('file')
    if not file:
        return fail('Selecteer CSV of JSON')
    b=file.read(700001)
    if len(b)>700000:
        return fail('Importbestand maximaal 700 KB',413)
    try:
        content=b.decode('utf-8-sig')
        if not file.filename or not file.filename.lower().endswith(('.csv','.json')):
            return fail('Gebruik een CSV- of JSON-bestand')
        if file.filename.lower().endswith('.json'):
            records=json.loads(content)
        else:
            reader=csv.DictReader(io.StringIO(content),delimiter=';' if ';' in content.split('\\n')[0] else ',')
            records=list(reader)
    except (UnicodeDecodeError,json.JSONDecodeError,csv.Error):
        return fail('Importbestand is ongeldig of niet UTF-8')
    if not isinstance(records,list) or len(records)>1500 or any(not isinstance(rec,dict) for rec in records):
        return fail('Import bevat ongeldige regels')
    workgroups=q('SELECT id,name FROM workgroups WHERE active')
    previous=q('SELECT lower(title) title,source_id FROM tasks WHERE archived_at IS NULL')
    seen_titles={x['title'] for x in previous}
    seen_ids={x['source_id'] for x in previous if x['source_id']}
    cleaned=[]
    for i,rec in enumerate(records):
        try:
            item=normal_import(rec,workgroups,txt(file.filename,180),i+2)
        except (ValueError,TypeError):
            return fail('Import bevat een ongeldige voortgang of veldwaarde op regel '+str(i+2))
        source_key=item['source_id']
        title_key=item['title'].casefold()
        if title_key in seen_titles or (source_key and source_key in seen_ids):
            item['issues'].append('Mogelijke dubbeling (bestaande actie of binnen dit bestand)')
        if title_key:
            seen_titles.add(title_key)
        if source_key:
            seen_ids.add(source_key)
        cleaned.append(item)
    return jsonify(rows=cleaned,ready=sum(not x['issues'] for x in cleaned),
                   issues=sum(bool(x['issues']) for x in cleaned))

@app.post('/api/import/commit')
@admin
def import_commit():
    data=request.get_json(silent=True) or {}
    rows=data.get('rows',[])
    label=txt(data.get('label'),150)
    source=txt(data.get('source'),180)
    if not label or not source or not isinstance(rows,list) or not rows or len(rows)>1500:
        return fail('Importgegevens ongeldig')
    identifier=ident()
    n=0
    skipped=0
    try:
        with db().transaction():
            q('LOCK TABLE tasks IN SHARE ROW EXCLUSIVE MODE')
            workgroups=q('SELECT id,name FROM workgroups WHERE active')
            group_names={str(g['id']):g['name'].casefold() for g in workgroups}
            previous=q('SELECT lower(title) title,source_id FROM tasks WHERE archived_at IS NULL')
            seen_titles={x['title'] for x in previous}
            seen_ids={x['source_id'] for x in previous if x['source_id']}
            accepted=[]
            for rec in rows:
                if not isinstance(rec,dict):
                    raise ValueError('Import bevat geen geldige acties')
                if rec.get('issues'):
                    skipped+=1
                    continue
                workgroup=txt(rec.get('workgroup_id'),50)
                group_name=txt(rec.get('group_name'),100).casefold()
                if not workgroup or group_names.get(workgroup)!=group_name:
                    raise ValueError('Werkgroep komt niet overeen met de gecontroleerde import')
                task=validate_task({**rec,'validation':'needs_review'})
                key=task['title'].casefold()
                source_id=txt(rec.get('source_id'),80)
                if key in seen_titles or (source_id and source_id in seen_ids):
                    skipped+=1
                    continue
                seen_titles.add(key)
                if source_id:
                    seen_ids.add(source_id)
                accepted.append((task,source_id))
            if not accepted:
                raise ValueError('Geen nieuwe, geldige acties om te importeren')
            q('INSERT INTO imports(id,title,source,created_by) VALUES(%s,%s,%s,%s)',
              (identifier,label,source,g.user['id']))
            for task,source_id in accepted:
                insert_task(task,g.user['id'],identifier,source_id,source)
                n+=1
            changes(g.user['id'],'import',identifier,'commit',after={'count':n,'skipped':skipped,'source':source})
    except (ValueError,TypeError) as err:
        return fail(str(err))
    return jsonify(id=identifier,count=n,skipped=skipped)

@app.get('/api/imports')
@admin
def imports():
    return jsonify(imports=q('SELECT i.*, (SELECT count(*) FROM tasks t WHERE t.import_id=i.id) count FROM imports i ORDER BY created_at DESC'))

@app.post('/api/imports/<uuid:imp>/rollback')
@admin
def rollback_import(imp):
    with db().transaction():
        record=q('SELECT rolled_back_at FROM imports WHERE id=%s FOR UPDATE',(str(imp),),one=True)
        if not record:
            return fail('Import ontbreekt',404)
        if record['rolled_back_at']:
            return fail('Import is al teruggedraaid',409)
        changed=q("""SELECT count(*) AS n FROM tasks WHERE import_id=%s AND
        (version>1 OR EXISTS(SELECT 1 FROM comments WHERE task_id=tasks.id)
        OR EXISTS(SELECT 1 FROM files WHERE task_id=tasks.id)
        OR EXISTS(SELECT 1 FROM dependencies d WHERE d.predecessor=tasks.id
                  AND d.task_id NOT IN (SELECT id FROM tasks WHERE import_id=%s)))""",
                  (str(imp),str(imp)),one=True)['n']
        if changed:
            return fail('Import heeft wijzigingen, bijlagen of afhankelijkheden; terugdraaien geblokkeerd',409)
        q('DELETE FROM tasks WHERE import_id=%s',(str(imp),))
        q('UPDATE imports SET rolled_back_at=now() WHERE id=%s',(str(imp),))
        changes(g.user['id'],'import',str(imp),'rollback')
    return jsonify(ok=True)

@app.get('/api/export')
@admin
def export_all():
    data={}
    for table in ('workgroups','tasks','dependencies','comments','decisions','imports'):
        data[table]=q('SELECT * FROM '+table)
    data['exported_at']=datetime.now(timezone.utc)
    response=jsonify(data)
    response.headers['Content-Disposition']='attachment; filename="bjk-pr-data-export.json"'
    return response


@app.get('/api/backup.zip')
@admin
def complete_backup():
    """Manual owner-held snapshot. Does not replace managed scheduled PostgreSQL backups."""
    import zipfile
    output=io.BytesIO()
    with zipfile.ZipFile(output,'w',compression=zipfile.ZIP_DEFLATED) as z:
        content={}
        for table in ('workgroups','tasks','dependencies','comments','decisions','imports','users','invites','changes'):
            if table=='users':
                rows=q('SELECT id,email,name,role,active,created_at FROM users')
            elif table=='invites':
                rows=q('SELECT id,email,role,expires_at,used_at,revoked_at,created_at FROM invites')
            else:
                rows=q('SELECT * FROM '+table)
            content[table]=rows
        content['exported_at']=datetime.now(timezone.utc)
        z.writestr('metadata.json',app.json.dumps(content,indent=2))
        attachments=q('SELECT id,task_id,filename,mime,size,content FROM files')
        manifest=[]
        for f in attachments:
            filename=str(f['id'])+'_'+f['filename']
            z.writestr('attachments/'+filename,bytes(f['content']))
            manifest.append({'id':str(f['id']),'task_id':str(f['task_id']),'filename':f['filename'],
                             'mime':f['mime'],'size':f['size'],'archive_path':'attachments/'+filename})
        z.writestr('attachments-manifest.json',app.json.dumps(manifest,indent=2))
    response=make_response(output.getvalue())
    response.headers['Content-Type']='application/zip'
    response.headers['Content-Disposition']='attachment; filename="bjk-pr-portal-full-backup.zip"'
    response.headers['Cache-Control']='no-store'
    return response

@app.get('/api/export-files')
@admin
def export_files():
    return jsonify(files=q('SELECT id,task_id,filename,size,created_at FROM files ORDER BY created_at'))

@app.get('/')
def home():
    return send_from_directory(ROOT / 'public','index.html')

@app.get('/assets/<path:name>')
def assets(name):
    return send_from_directory(ROOT / 'public',name)

def initialize():
    if not DB_URL:
        raise RuntimeError('DATABASE_URL ontbreekt: publieke dienst niet starten')
    with connect(DB_URL, row_factory=dict_row) as con:
        with con.cursor() as cur:
            cur.execute((ROOT/'schema.sql').read_text())
            cur.execute('SELECT count(*) FROM workgroups')
            if cur.fetchone()['count']==0:
                cur.execute('INSERT INTO workgroups(id,name,description) VALUES(%s,%s,%s)',
                            (ident(),'Website','Websiteproject BJK 2.0; andere PR-werkgroepen worden uit het vastgestelde beleidsplan toegevoegd'))
            cur.execute('DELETE FROM sessions WHERE expires_at<now()')

initialize()
