import hashlib, hmac, secrets, time, os, re
from fastapi import HTTPException, Request, Response
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import Column, String, Integer
from sqlalchemy.exc import IntegrityError

COOKIE = 'agriculture_session'
TTL = 7 * 86400

def install(app, Base, DB):
    class User(Base):
        __tablename__ = 'users'
        username = Column(String, primary_key=True)
        password = Column(String, nullable=False)
    class Session(Base):
        __tablename__ = 'user_sessions'
        token = Column(String, primary_key=True)
        username = Column(String, nullable=False)
        expires = Column(Integer, nullable=False)
    class Credentials(BaseModel):
        username: str = Field(min_length=3, max_length=254)
        @field_validator('username', mode='before')
        @classmethod
        def identity(cls, value):
            if not isinstance(value, str): return value
            value = value.strip().lower()
            if not (re.fullmatch(r'[a-z0-9_.-]+', value) or re.fullmatch(r"[a-z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-z0-9-]+(?:\.[a-z0-9-]+)+", value)):
                raise ValueError('Enter a valid username or email address (no spaces).')
            return value
        password: str = Field(min_length=8, max_length=128)
    def digest(token):
        return hashlib.sha256(token.encode()).hexdigest()
    def password_hash(password, salt):
        return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()
    def current(request):
        token = request.cookies.get(COOKIE)
        if token:
            with DB() as s:
                row = s.get(Session, digest(token))
                if row and row.expires > time.time(): return row.username
        return None
    def begin(response, username):
        token = secrets.token_urlsafe(32)
        with DB() as s:
            s.query(Session).filter(Session.expires <= int(time.time())).delete()
            s.add(Session(token=digest(token), username=username, expires=int(time.time())+TTL)); s.commit()
        response.set_cookie(COOKIE, token, max_age=TTL, httponly=True, samesite='strict', secure=os.getenv('COOKIE_SECURE')=='1')
        return {'username':username}
    @app.post('/api/auth/register', status_code=201)
    def register(data: Credentials, response: Response):
        name=data.username.lower(); salt=secrets.token_hex(16)
        with DB() as s:
            s.add(User(username=name,password=salt+':'+password_hash(data.password,salt)))
            try: s.commit()
            except IntegrityError: raise HTTPException(409,'Username already exists')
        return begin(response,name)
    @app.post('/api/auth/login')
    def login(data: Credentials, response: Response):
        name=data.username.lower()
        with DB() as s:
            user=s.get(User,name)
            salt, expected=user.password.split(':') if user else ('00'*16,'00'*64)
            valid=hmac.compare_digest(password_hash(data.password,salt),expected)
            if not user or not valid: raise HTTPException(401,'Invalid username/email or password')
        return begin(response,name)
    @app.get('/api/auth/me')
    def me(request: Request):
        name=current(request)
        if not name: raise HTTPException(401,'Login required')
        return {'username':name}
    @app.post('/api/auth/logout')
    def logout(request: Request,response: Response):
        token=request.cookies.get(COOKIE)
        if token:
            with DB() as s:
                s.query(Session).filter_by(token=digest(token)).delete(); s.commit()
        response.delete_cookie(COOKIE); return {'status':'ok'}
    @app.middleware('http')
    async def protect(request, call_next):
        from fastapi.responses import JSONResponse
        path=request.url.path
        public={'/api/health','/api/auth/login','/api/auth/register','/api/auth/me','/api/auth/logout'}
        if path.startswith('/api/') and path not in public and request.method!='OPTIONS' and not current(request):
            return JSONResponse({'detail':'Login required'},status_code=401)
        return await call_next(request)
    return current
