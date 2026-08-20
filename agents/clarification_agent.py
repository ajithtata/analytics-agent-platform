from services.qwen_client import generate


class ClarificationAgent:

    def execute(
        self,
        question,
        classification
    ):

        prompt=f"""
Question is ambiguous.

Question:

{question}

Classification:

{classification}

Generate 3 short
clarification questions.
"""

        return generate(prompt)