from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from .config import settings
from .database import get_db
from .routes import auth, products, customers, chat, admin

app = FastAPI(title="Dell laptop sales demo")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins.split(","),
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.exception_handler(RequestValidationError)
async def invalid_request(request, exc):
    error = exc.errors()[0]
    return JSONResponse(
        status_code=422, content={"detail": f"{error['loc'][-1]} — {error['msg']}"}
    )


@app.get("/api/health")
def health(db=Depends(get_db)) -> dict:
    db.execute(text("SELECT 1 FROM products LIMIT 1"))
    return {"status": "ready", "model": settings.llm_model, "demo": settings.demo_mode}


for route in (auth, products, customers, chat, admin):
    app.include_router(route.router, prefix="/api")
