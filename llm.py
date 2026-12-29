"""AI provayderlar: Groq (asosiy) va Gemini (zaxira). Ikkalasi ham OpenAI formatida ishlaydi.

Kalitlar faqat muhit o'zgaruvchilaridan (.env) olinadi. Asosiy provayder xato bersa
(limit, noto'g'ri kalit, tarmoq, bo'sh javob), so'rov avtomatik zaxiraga o'tadi.
"""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI, OpenAIError

# (nom, base_url, standart model). Tartib muhim: birinchisi asosiy.
PROVIDERS = (
    ("groq", "https://api.groq.com/openai/v1", "openai/gpt-oss-120b"),
    ("gemini", "https://generativelanguage.googleapis.com/v1beta/openai/", "gemini-flash-lite-latest"),
)


class LLMError(RuntimeError):
    """Hech bir provayder javob bera olmadi."""


def load_providers() -> list[tuple[str, OpenAI, str]]:
    """Kaliti bor provayderlar ro'yxati: (nom, klient, model)."""
    load_dotenv(Path(__file__).with_name(".env"))
    providers = []
    for name, url, default_model in PROVIDERS:
        key = os.getenv(f"{name.upper()}_API_KEY", "").strip()
        if not key:
            continue
        model = os.getenv(f"{name.upper()}_MODEL", "").strip() or default_model
        client = OpenAI(api_key=key, base_url=url, timeout=120, max_retries=1)
        providers.append((name, client, model))
    return providers


class LLM:
    def __init__(self, providers: list | None = None) -> None:
        self.providers = load_providers() if providers is None else providers
        if not self.providers:
            raise LLMError("AI kaliti topilmadi: .env fayliga GROQ_API_KEY yoki GEMINI_API_KEY yozing")

    def ask(self, system: str, messages: list[dict], temperature: float = 0.3) -> str:
        errors = []
        for name, client, model in self.providers:
            try:
                response = client.chat.completions.create(
                    model=model,
                    temperature=temperature,
                    messages=[{"role": "system", "content": system}, *messages],
                )
                text = (response.choices[0].message.content or "").strip() if response.choices else ""
                if text:
                    print(f"   [{name}: {model}]", file=sys.stderr)
                    return text
                errors.append(f"{name}: bo'sh javob")
            except OpenAIError as e:
                errors.append(f"{name}: {type(e).__name__}")
            print(f"   [{errors[-1]}]", file=sys.stderr)
        raise LLMError("Hech bir AI javob bermadi (" + "; ".join(errors) + ")")
