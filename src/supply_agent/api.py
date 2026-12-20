import os
import secrets

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel

from supply_agent.agent import run_agent

app = FastAPI(title="Supply Chain Agent")


def require_api_key(x_api_key: str | None = Header(default=None)):
    expected = os.getenv("APP_API_KEY")
    if not expected or not x_api_key or not secrets.compare_digest(x_api_key, expected):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


class AskRequest(BaseModel):
    question: str


class AskResponse(BaseModel):
    answer: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse, dependencies=[Depends(require_api_key)])
def ask(req: AskRequest):
    answer, _ = run_agent(req.question, verbose=False)
    return AskResponse(answer=answer)