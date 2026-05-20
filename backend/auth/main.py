# =========================
# Dependencies
# =========================

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.extension import _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from prometheus_fastapi_instrumentator import Instrumentator
import os

from routers import login

# =========================
# Paths
# =========================

# Database
DB_PATH = os.path.join(
    os.path.dirname(__file__),
    'db',
    'users.json'
)

# =========================
# FastAPI
# =========================

# App
app = FastAPI(
    title='Authentication',
    version='1.0.0'
)

# Routers
app.include_router(login.router)

# Observability
if 'OBSERVABILITY' in os.environ:
    Instrumentator().instrument(app).expose(app)

# Middleware (CORS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=['GET', 'POST', 'OPTIONS'],
    allow_headers=['Content-Type']
)

# Middleware (Rate Limiting)
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=['60/minute']
)
app.state.limiter = limiter
app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler
)
app.add_middleware(SlowAPIMiddleware)

# Middleware (Security Headers)
@app.middleware('http')
async def add_security_headers(request, call_next):
    response = await call_next(request)
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['Referrer-Policy'] = 'same-origin'
    response.headers['Permissions-Policy'] = 'camera=(), microphone=(), geolocation=()'
    return response

# Events
@app.on_event('startup')
def setup():

    # Paths
    app.state.DB_PATH = DB_PATH

# Health Check
@limiter.exempt
@app.get('/health')
def health():
    return {'status': 'ok'}
