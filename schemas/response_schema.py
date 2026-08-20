from pydantic import BaseModel
from typing import List


class ClassificationResult(BaseModel):

    question:str

    category:str

    confidence:float

    hypothesis:str

    measure:str

    dimensions:List[str]

    reasoning:str

    recommended_agent:str

    requires_clarification:bool