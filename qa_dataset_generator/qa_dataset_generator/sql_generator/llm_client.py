"""
Multi-provider chat-style completion for SQL dataset generation (Groq, OpenAI, Gemini).
"""

from typing import Optional


def complete_user_message(
    *,
    provider: str,
    api_key: str,
    model: str,
    user_content: str,
    temperature: float,
    max_tokens: int,
) -> Optional[str]:
    """
    Single-turn completion with one user message. Returns stripped text or None on failure.
    """
    if not api_key or not user_content:
        return None

    p = (provider or "groq").lower().strip()
    if p == "groq":
        from groq import Groq

        client = Groq(api_key=api_key)
        r = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": user_content}],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        msg = r.choices[0].message
        return (msg.content or "").strip() if msg else None

    if p == "openai":
        from openai import OpenAI

        client = OpenAI(api_key=api_key)
        r = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": user_content}],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        msg = r.choices[0].message
        return (msg.content or "").strip() if msg else None

    if p in ("gemini", "google"):
        import google.generativeai as genai

        genai.configure(api_key=api_key)
        m = genai.GenerativeModel(model)
        resp = m.generate_content(
            user_content,
            generation_config={
                "temperature": temperature,
                "max_output_tokens": max_tokens,
            },
        )
        if not resp.candidates:
            return None
        try:
            return (resp.text or "").strip()
        except ValueError:
            parts = []
            for c in resp.candidates:
                if c.content and c.content.parts:
                    for part in c.content.parts:
                        if hasattr(part, "text") and part.text:
                            parts.append(part.text)
            return "\n".join(parts).strip() if parts else None

    raise ValueError(f"Unsupported LLM provider: {provider}")
