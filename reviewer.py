"""Reviewer agent: developer javobini tekshiradi.

Ikki bosqich:
1. Sintaksis tekshiruvi (AI'siz, kod ishga tushirilmaydi).
2. AI tekshiruvi: xatolar, mantiq, xavfsizlik, vazifaga moslik.
"""
import re
import textwrap
from dataclasses import dataclass

from llm import LLM

PROMPT = """Sen qattiqqo'l, lekin adolatli Python REVIEWERisan.

Faqat jiddiy muammolarni ko'rsat: ishga tushirganda xato beradigan joylar, noto'g'ri mantiq,
xavfsizlik teshiklari, vazifaning bajarilmagan qismi.
Uslub, izoh yoki ixtiyoriy yaxshilashlar xato hisoblanmaydi.

Javob formati:
- Jiddiy muammo bo'lmasa: faqat bitta so'z: OK
- Bo'lsa: birinchi qatorda XATO, keyin raqamlangan qisqa ro'yxat (muammo va qanday tuzatish)."""

CODE_BLOCK = re.compile(r"^[ \t]*```(?:python|py)[ \t]*\n(.*?)^[ \t]*```", re.M | re.S | re.I)


@dataclass
class Review:
    approved: bool
    feedback: str = ""


def syntax_errors(answer: str) -> list[str]:
    """Javobdagi Python bloklarini kompilyatsiya qilib ko'radi (ishga tushirmaydi)."""
    blocks = CODE_BLOCK.findall(answer)
    if not blocks:
        return ["Javobda to'liq yopilgan ```python kod bloki yo'q"]
    errors = []
    for number, block in enumerate(blocks, 1):
        try:
            compile(textwrap.dedent(block), f"blok{number}", "exec")
        except (SyntaxError, ValueError) as e:
            line = getattr(e, "lineno", "?")
            errors.append(f"{number}-kod bloki, {line}-qator: sintaksis xatosi: {getattr(e, 'msg', e)}")
    return errors


def parse_review(text: str) -> Review:
    """AI javobi "OK" so'zi bilan boshlansagina tasdiqlangan hisoblanadi."""
    text = text.strip()
    if re.match(r"[*_#\s]*OK\b", text, re.I):
        return Review(True)
    return Review(False, text or "Reviewer bo'sh javob qaytardi")


class Reviewer:
    def __init__(self, llm: LLM) -> None:
        self.llm = llm

    def review(self, task: str, answer: str) -> Review:
        errors = syntax_errors(answer)
        if errors:  # sintaksis buzuq bo'lsa AI'ga so'rov sarflanmaydi
            return Review(False, "\n".join(errors))
        content = f"Vazifa: {task}\n\nDasturchi javobi:\n{answer}"
        return parse_review(self.llm.ask(PROMPT, [{"role": "user", "content": content}], temperature=0.1))
