from services.qwen_client import generate


class ReviewerAgent:

    def review(
        self,
        question,
        answer
    ):

        prompt=f"""
Question:

{question}

Answer:

{answer}

Improve accuracy.
Return final answer.
"""

        return generate(prompt)
