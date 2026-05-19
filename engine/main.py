from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from engine.api.routes import router

app = FastAPI(title="CAF Automation Engine", version="2.0.0", description="Config-driven automation engine")

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


@app.middleware("http")
async def session_middleware(request: Request, call_next):
    session_id = request.cookies.get("session_id") or request.headers.get("x-session-id")
    request.state.session_id = session_id
    return await call_next(request)


app.include_router(router)


@app.get("/health")
async def health():
    return {"status": "ok", "engine": "config-driven"}
