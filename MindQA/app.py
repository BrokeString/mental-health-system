"""Run with python app.py. No server-side chat log or external inference."""
import argparse
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import uvicorn

from engine import Engine, check_mode
from dialogue import chat

app = FastAPI(title="心语 · 心理健康知识问答")
static = Path(__file__).parent / "web"
app.mount("/web", StaticFiles(directory=static), name="web")
engine = Engine.local()


class Pair(BaseModel):
    question: str = Field(max_length=3000)
    answer: str = Field(max_length=5000)
    state: str = Field(default="",max_length=48)


class Ask(BaseModel):
    question: str = Field(min_length=1, max_length=3000)
    history: list[Pair] = Field(default_factory=list, max_length=500)
    use_model: bool = True


@app.get("/")
def home():
    return FileResponse(static / "index.html")


@app.get("/api/health")
def health():
    return {"model":check_mode(),"stats":engine.stats,"retriever":engine.retriever}


@app.post("/api/ask")
def ask(body: Ask):
    if not body.question.strip():
        raise HTTPException(422,"请输入问题")
    history = [p.model_dump() for p in body.history]
    if sum(len(x["question"])+len(x["answer"]) for x in history)>160000:
        raise HTTPException(413,"会话过长，请新建对话。")
    result = chat(engine,body.question,history,llm=body.use_model)
    gen = result.pop("generation")
    if gen:
        result["tokens"] = gen["input_tokens"]
        result["attempts"] = gen.get("attempts", 1)
        result["accepted"] = gen["accepted"]
    return result


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--port",type=int,default=8765)
    args=parser.parse_args()
    uvicorn.run(app, host="127.0.0.1", port=args.port,access_log=False)
