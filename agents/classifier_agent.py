import json

from services.qwen_client import generate


class ClassifierAgent:

    def classify(
        self,
        question
    ):

        prompt = f"""
    /no_think
    You are an analytics classifier.
    Classify the following question into exactly one category.
    Analyze the user question and return ONLY valid JSON.

    Categories:
    1. Descriptive
    2. Diagnostic
    3. Predictive
    4. Prescriptive

    Also determine hypothesis for the question
    Confidence must be in percentage not in decimals
    Confidence must be between 0 and 100.

    Do not return markdown.
    Do not return explanations.
    Only JSON.

    Return JSON format:

{{
 "category":"",
 "confidence":0,
 "hypothesis":"",
 "measure":"",
 "dimensions":[],
 "reasoning":"",
 "recommended_agent":"",
 "requires_clarification":false
}}

Question:

{question}
"""

        result=generate(prompt)

        return json.loads(result)