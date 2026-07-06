import httpx

from app.core.config import settings


SYSTEM_PROMPT = """You are a legal document retrieval assistant.
Answer only from the supplied context.
If the context does not support the answer, say that the documents do not contain enough information.
Do not provide legal advice. Use concise, professional language.
Include citations in the form [Source 1], [Source 2] when referring to retrieved context."""


class GroqClient:
    def __init__(self) -> None:
        self.api_key = settings.groq_api_key
        self.model = settings.groq_model
        self.endpoint = "https://api.groq.com/openai/v1/chat/completions"

    async def generate_answer(self, question: str, contexts: list[dict]) -> str:
        if not self.api_key:
            raise RuntimeError("GROQ_API_KEY is not configured.")

        context_text = "\n\n".join(
            f"[Source {index}] {item['filename']} page {item.get('page_number') or 'N/A'}\n{item['text']}"
            for index, item in enumerate(contexts, start=1)
        )
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"Context:\n{context_text}\n\nQuestion: {question}\n\nGrounded answer:",
            },
        ]
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        payload = {"model": self.model, "messages": messages, "temperature": 0.1, "max_tokens": 700}
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(self.endpoint, headers=headers, json=payload)
            response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"].strip()
