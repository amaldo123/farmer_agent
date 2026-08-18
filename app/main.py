from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import engine, Base
import app.models  # load all models
from fastapi.staticfiles import StaticFiles
import os

from app.routers import (
    auth_router,
    farmers_router,
    crops_router,
    crop_history_router,
    weather_router,
    interactions_router,
    chat_router,
    hitl_router,
    admin_router,
    ws_router,
    predictions_router,
)

# Ensure tables exist on startup
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="FarmLine Backend v2 — Multilingual AI Agent System with WebSocket Visualizer"
)


@app.on_event("startup")
def startup_db_check():
    import app.models
    Base.metadata.create_all(bind=engine)
    try:
        from app.database import SessionLocal
        from app.services.farmer_context_manager import FarmerContextManager
        with SessionLocal() as db:
            FarmerContextManager.ensure_default_farmer(db)
    except Exception as e:
        print(f"[Startup] Default farmer check: {e}")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router)
app.include_router(farmers_router)
app.include_router(crops_router)
app.include_router(crop_history_router)
app.include_router(weather_router)
app.include_router(interactions_router)
app.include_router(chat_router)
app.include_router(hitl_router)
app.include_router(admin_router)
app.include_router(ws_router)
app.include_router(predictions_router)

# Mount static directory if present
static_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/", include_in_schema=False)
def root():
    static_index = os.path.join(static_dir, "index.html")
    if os.path.exists(static_index):
        from fastapi.responses import FileResponse
        return FileResponse(static_index, media_type="text/html")
    return {
        "name": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "docs_url": "http://127.0.0.1:8000/docs",
        "health_url": "http://127.0.0.1:8000/health"
    }


@app.get("/login", include_in_schema=False)
def login_page():
    login_path = os.path.join(static_dir, "login.html")
    if os.path.exists(login_path):
        from fastapi.responses import FileResponse
        return FileResponse(login_path, media_type="text/html")
    return {"detail": "Login page not found"}


@app.get("/dashboard", include_in_schema=False)
def dashboard_page():
    dash_path = os.path.join(static_dir, "dashboard.html")
    if os.path.exists(dash_path):
        from fastapi.responses import FileResponse
        return FileResponse(dash_path, media_type="text/html")
    return {"detail": "Dashboard page not found"}


@app.get("/prompts", include_in_schema=False)
def prompts_page():
    prompts_path = os.path.join(static_dir, "ai_prompts.html")
    if os.path.exists(prompts_path):
        from fastapi.responses import FileResponse
        return FileResponse(prompts_path, media_type="text/html")
    return {"detail": "AI Prompts page not found"}


@app.get("/predictor", include_in_schema=False)
def predictor_page():
    predictor_path = os.path.join(static_dir, "predictor.html")
    if os.path.exists(predictor_path):
        from fastapi.responses import FileResponse
        return FileResponse(predictor_path, media_type="text/html")
    return {"detail": "Predictor page not found"}



@app.get("/health", tags=["health"])
def health_check():
    return {"status": "ok", "version": settings.VERSION}


@app.get("/api/mcp/tools", tags=["mcp"])
def list_mcp_tools():
    """Returns all available MCP tool definitions exposed by MCP Tool Server."""
    from app.services.mcp_server import MCPToolServer
    tools = MCPToolServer.list_tools()
    return {
        "count": len(tools),
        "tools": tools
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
