from fastapi import FastAPI
from pydantic import BaseModel

from supply_agent.agent import run_agent

app = FastAPI(title="Supply Chain Agent")


class AskRequest(BaseModel):
    question: str


class AskResponse(BaseModel):
    answer: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest):
    answer, _ = run_agent(req.question, verbose=False)
    return AskResponse(answer=answer)