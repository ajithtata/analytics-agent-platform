from openai import OpenAI
from config import settings

client = OpenAI(
    base_url=settings.qwen_base_url,
    api_key=settings.qwen_api_key,
)


def generate(
    prompt: str,
    system: str = None,
    temperature: float = 0.0,
    max_tokens: int = 1024,
) -> str:

    messages = []

    if system:
        messages.append({
            "role": "system",
            "content": system
        })

    messages.append({
        "role": "user",
        "content": prompt
    })

    response = client.chat.completions.create(
        model=settings.qwen_model,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
    )

    return response.choices[0].message.content.strip()