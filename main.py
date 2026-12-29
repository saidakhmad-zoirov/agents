"""Developer va Reviewer agentlarini ulaydi.

Ishlatish: python main.py "FastAPI'da login endpoint yoz"
"""
import sys
from dataclasses import dataclass

from developer import Developer
from llm import LLM, LLMError
from reviewer import Review, Reviewer

MAX_FIXES = 2  # reviewer kodni developer'ga ko'pi bilan shuncha marta qaytaradi


@dataclass
class Result:
    answer: str
    review: Review
    fixes: int


def log(message: str) -> None:
    """Jarayon xabarlari stderr'ga, yakuniy natija stdout'ga chiqadi."""
    print(message, file=sys.stderr, flush=True)


def run(task: str, developer: Developer, reviewer: Reviewer) -> Result:
    log("Developer yozyapti...")
    answer = developer.write(task)
    fixes = 0
    while True:
        log("Reviewer tekshiryapti...")
        try:
            review = reviewer.review(task, answer)
        except LLMError as e:  # yozilgan kod yo'qolmasin
            return Result(answer, Review(False, f"Tekshiruv bajarilmadi: {e}"), fixes)
        if review.approved:
            log("Reviewer: OK")
            return Result(answer, review, fixes)
        log(f"Reviewer izohi:\n{review.feedback}")
        if fixes == MAX_FIXES:
            return Result(answer, review, fixes)
        log(f"Developer tuzatyapti ({fixes + 1}/{MAX_FIXES})...")
        try:
            answer = developer.fix(task, answer, review.feedback)
        except LLMError as e:
            return Result(answer, Review(False, f"{review.feedback}\n\nTuzatish bajarilmadi: {e}"), fixes)
        fixes += 1


def format_result(result: Result) -> str:
    if result.review.approved:
        status = f"✅ Reviewer tasdiqladi (tuzatishlar soni: {result.fixes})"
        return f"{result.answer}\n\n---\n{status}"
    status = f"⚠️ Reviewer tasdiqlamadi (tuzatishlar soni: {result.fixes}). Qolgan izohlar:"
    return f"{result.answer}\n\n---\n{status}\n{result.review.feedback}"


def main(argv: list[str]) -> int:
    for stream in (sys.stdout, sys.stderr):  # Windows konsolida o'zbekcha matn va emoji uchun
        stream.reconfigure(encoding="utf-8", errors="replace")
    task = " ".join(argv).strip()
    if not task:
        log('Ishlatish: python main.py "FastAPI\'da login endpoint yoz"')
        return 2
    try:
        llm = LLM()
        result = run(task, Developer(llm), Reviewer(llm))
    except LLMError as e:
        log(f"Xato: {e}")
        return 1
    print(format_result(result))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
