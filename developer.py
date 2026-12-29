"""Developer agent: vazifa oladi va Python kod yozadi, reviewer izohi bo'yicha tuzatadi."""
from llm import LLM

PROMPT = """Sen Python DASTURCHIsisan. Vazifani to'liq va ishlaydigan kod bilan bajar.

Qoidalar:
- Kodni ```python blokida ber. Qisqartirma, "..." yoki TODO qoldirma.
- Kerakli importlarning hammasini yoz.
- Parol va maxfiy kalitlarni kodga yozma: muhit o'zgaruvchisidan o'qi.
- Koddan keyin 2-4 qatorda o'rnatish va ishga tushirish buyrug'ini yoz.
- Javob tili: vazifa qaysi tilda bo'lsa, o'sha tilda."""


class Developer:
    def __init__(self, llm: LLM) -> None:
        self.llm = llm

    def write(self, task: str) -> str:
        return self.llm.ask(PROMPT, [{"role": "user", "content": task}])

    def fix(self, task: str, answer: str, feedback: str) -> str:
        return self.llm.ask(PROMPT, [
            {"role": "user", "content": task},
            {"role": "assistant", "content": answer},
            {"role": "user", "content": f"Reviewer izohlari:\n{feedback}\n\n"
                                        "Shularni tuzatib, TO'LIQ yakuniy javobni qayta yoz."},
        ])
