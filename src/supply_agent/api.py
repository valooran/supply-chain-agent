import os
import secrets

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from pathlib import Path

from supply_agent.reports import document_path
from supply_agent.agent import run_agent
from supply_agent.config import data_source


app = FastAPI(title="Supply Chain Agent")

# STATIC_DIR = Path(__file__).parent / "static"
# app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


# @app.middleware("http")
# async def security_headers(request: Request, call_next):
#     response = await call_next(request)
#     response.headers["X-Content-Type-Options"] = "nosniff"
#     response.headers["Referrer-Policy"] = "no-referrer"
#     if not request.url.path.startswith(("/docs", "/openapi.json", "/redoc")):
#         response.headers["Content-Security-Policy"] = (
#             "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:"
#         )
#     return response


# @app.get("/", include_in_schema=False)
# def index():
#     return FileResponse(STATIC_DIR / "index.html")


# @app.get("/me")
# def me(role: str = Depends(get_role)):
#     return {"role": role, "data_source": data_source()}

def get_role(x_api_key: str | None = Header(default=None)) -> str:
    keys = {
        "viewer": os.getenv("VIEWER_API_KEY"),
        "approver": os.getenv("APPROVER_API_KEY"),
    }
    for role, expected in keys.items():
        if expected and x_api_key and secrets.compare_digest(x_api_key, expected):
            return role
    raise HTTPException(status_code=401, detail="Invalid or missing API key")


class AskRequest(BaseModel):
    question: str


class AskResponse(BaseModel):
    answer: str
    role: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest, role: str = Depends(get_role)):
    answer, _ = run_agent(req.question, verbose=False, role=role)
    return AskResponse(answer=answer, role=role)

@app.get("/documents/{doc_id}")
def download_document(doc_id: str, role: str = Depends(get_role)):
    path = document_path(doc_id)
    if path is None:
        raise HTTPException(status_code=404, detail="Document not found")
    return FileResponse(path, media_type="application/pdf", filename=path.name)