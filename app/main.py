from fastapi import FastAPI
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from app.api.endpoints import tasks

# ліміти рахуються за IP-адресою клієнта
limiter = Limiter(key_func=get_remote_address)

app = FastAPI(
    title="To-Do List API",
    description="REST API для управління списком завдань з Rate Limiting",
    version="1.0.0"
)

# Rate Limits 
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

app.include_router(tasks.router, prefix="/tasks", tags=["Tasks"])