from fastapi import FastAPI
from pydantic import BaseModel

from orchestrator.parent_agent import (
    ParentAgent
)

app = FastAPI()

agent = ParentAgent()


class Question(BaseModel):

    user_id:str

    question:str


@app.post("/ask")
def ask(
    payload:Question
):
    print(payload.question)
    return agent.process(
        payload.user_id,
        payload.question
    )

@app.post("/re-ask")
def reask(
    payload:Question
):
    print(payload.question)
    return agent.get_power_bi_results(payload.dax)