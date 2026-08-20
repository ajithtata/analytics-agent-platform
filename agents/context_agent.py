from services.qwen_client import generate


class ContextAgent:

    def resolve(
        self,
        question,
        memory
    ):

        prompt=f"""
Context:
You are a Context Resolution Agent.

Your task is to rewrite follow-up questions into complete,
standalone questions.

Rules:

- Preserve the user's intent.
- Use the previous question when needed.
- Keep explicit filters already mentioned.
- Do not invent new information.
- Return only the rewritten question.

{memory}

Question:

{question}

"""

        return generate(prompt)