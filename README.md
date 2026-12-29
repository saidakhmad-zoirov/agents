# agents: Developer + Reviewer

Ikki AI agentli kichik buyruq qatori dasturi: biri Python kod yozadi, ikkinchisi tekshiradi va xato topsa qaytaradi.

*English: a minimal two-agent CLI. A developer agent writes Python code, a reviewer agent checks it and sends it back up to two times. Groq is the primary LLM provider, Gemini is the fallback.*

## Agentlar

| Fayl | Vazifasi |
|---|---|
| `developer.py` | Vazifani oladi va Python kod yozadi. Reviewer izohi kelsa, to'liq javobni qayta yozadi. |
| `reviewer.py` | Avval sintaksisni tekshiradi (AI'siz), keyin AI orqali xato, mantiq, xavfsizlik va vazifaga moslikni tekshiradi. |
| `main.py` | Ikkalasini ulaydi. Developer'ga qaytarish **ko'pi bilan 2 marta**. |
| `llm.py` | Groq (asosiy) va Gemini (zaxira). Limit, noto'g'ri kalit, tarmoq xatosi yoki bo'sh javobda zaxiraga o'tadi. |

## Arxitektura

```mermaid
flowchart TD
    U([Vazifa]) --> M[main.py]
    M --> D[Developer: kod yozadi]
    D --> S{Sintaksis to'g'rimi?}
    S -- yo'q --> Q
    S -- ha --> R{Reviewer: jiddiy xato bormi?}
    R -- yo'q --> OK([✅ Tasdiqlangan natija])
    R -- ha --> Q{2 marta qaytarildimi?}
    Q -- yo'q --> F[Developer: tuzatadi]
    F --> S
    Q -- ha --> W([⚠️ Natija + qolgan izohlar])

    D -.-> L[llm.py]
    R -.-> L
    F -.-> L
    L --> G[Groq: asosiy]
    L -. xato bo'lsa .-> Z[Gemini: zaxira]
```

## O'rnatish

Python 3.10 yoki yangiroq kerak (3.11 da sinalgan).

```bash
git clone https://github.com/saidakhmad-zoirov/agents.git
cd agents
python -m venv venv
venv\Scripts\activate            # Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env           # Linux/macOS: cp .env.example .env
```

`.env` faylini ochib, kamida bitta kalit yozing:

- `GROQ_API_KEY`: <https://console.groq.com/keys> (tekin)
- `GEMINI_API_KEY`: <https://aistudio.google.com/apikey> (zaxira)

## Ishga tushirish

```bash
python main.py "FastAPI'da login endpoint yoz"
```

Yakuniy natija `stdout`'ga, jarayon xabarlari `stderr`'ga chiqadi, shuning uchun natijani faylga yozish mumkin:

```bash
python main.py "FastAPI'da login endpoint yoz" > natija.md
```

## Testlar

Testlar AI'ga so'rov yubormaydi va kalit talab qilmaydi:

```bash
pytest -q
```

## Real misollar

Quyidagilar dasturning haqiqiy ishga tushirilgan natijalari, tahrirlanmagan. Model javobi har safar boshqacha bo'lishi mumkin.

### 1-misol: login endpoint (1 marta qaytarilgan)

Bu yerda reviewer birinchi variantda xato topdi, developer tuzatdi. Ikkinchi tekshiruvda Groq limitga yetdi va javobni zaxira (Gemini) berdi.

**Kirish:**

```bash
python main.py "FastAPI'da login endpoint yoz"
```

**Jarayon:**

````text
Developer yozyapti...
   [groq: openai/gpt-oss-120b]
Reviewer tekshiryapti...
   [groq: openai/gpt-oss-120b]
Reviewer izohi:
XATO
1. **`/me` endpoint noto‘g‘ri tokenni olishga harakat qiladi** – `Depends(OAuth2PasswordRequestForm)` form‑ma’lumotlarini kutadi, lekin JWT token `Authorization: Bearer <token>` headeridan olinishi kerak. Bu 422 xatosiga olib keladi va token hech qachon tekshirilmaydi.  
   *Tuzatish:* `OAuth2PasswordBearer` dan foydalaning:  

   ```python
   from fastapi.security import OAuth2PasswordBearer
   oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login")

   @app.get("/me")
   async def read_me(token: str = Depends(oauth2_scheme)):
       ...
   ```

2. **Tokenni noto‘g‘ri tarzda dekodlash** – kod `token.password` ni dekodlashga urinadi, lekin `OAuth2PasswordRequestForm` obyekti mavjud bo‘lsa ham `password` maydoni foydalanuvchi paroli uchun mo‘ljallangan.  
   *Tuzatish:* tokenni to‘g‘ridan‑to‘g‘ri string sifatida dekodlang:

   ```python
   payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
   ```

3. **`OAuth2PasswordBearer` importi va obyektining yo‘qligi** – yuqoridagi tuzatishdan so‘ng `oauth2_scheme` nomi aniqlanmagan bo‘ladi.  
   *Tuzatish:* fayl boshida kerakli importni qo‘shing:

   ```python
   from fastapi.security import OAuth2PasswordBearer
   ```

   va `oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login")` ni e’lon qiling.
Developer tuzatyapti (1/2)...
   [groq: openai/gpt-oss-120b]
Reviewer tekshiryapti...
   [groq: RateLimitError]
   [gemini: gemini-flash-lite-latest]
Reviewer: OK
````

<details>
<summary><b>Chiqish (yakuniy natija)</b></summary>

**`main.py`**

```python
import os
from datetime import datetime, timedelta
from typing import Optional

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from pydantic import BaseModel
from jose import JWTError, jwt
from passlib.context import CryptContext

# -------------------------------------------------
# Konfiguratsiya (maxfiy kalit .env yoki tizim o'zgaruvchisidan o'qiladi)
# -------------------------------------------------
SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY muhit o'zgaruvchisi o'rnatilmagan!")

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# -------------------------------------------------
# Parolni hash qilish uchun konteks
# -------------------------------------------------
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# -------------------------------------------------
# Demo maqsadida in‑memory foydalanuvchi bazasi
# -------------------------------------------------
def get_hashed(pwd: str) -> str:
    """Har safar server start bo‘lganda bir xil hashni olish uchun."""
    # Boshqa server restartlarda hash o‘zgarmasligi uchun
    # static salt ishlatmaymiz – passlib har safar yangi salt qo‘shadi,
    # lekin bu demo uchun muammo emas.
    return pwd_context.hash(pwd)


fake_users_db = {
    "alice": {
        "username": "alice",
        # password: "wonderland"
        "hashed_password": get_hashed("wonderland"),
        "disabled": False,
    },
    "bob": {
        "username": "bob",
        # password: "builder"
        "hashed_password": get_hashed("builder"),
        "disabled": True,   # bloklangan foydalanuvchi misoli
    },
}


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def get_user(username: str) -> Optional[dict]:
    return fake_users_db.get(username)


def authenticate_user(username: str, password: str) -> Optional[dict]:
    user = get_user(username)
    if not user:
        return None
    if not verify_password(password, user["hashed_password"]):
        return None
    if user.get("disabled"):
        return None
    return user


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=15))
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


# -------------------------------------------------
# FastAPI ilovasi
# -------------------------------------------------
app = FastAPI()

# OAuth2PasswordBearer tokenni headerdan olish uchun
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login")


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


@app.post("/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    """
    Foydalanuvchi login qilganda JWT token qaytaradi.
    """
    user = authenticate_user(form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Noto'g'ri foydalanuvchi nomi yoki parol",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user["username"]}, expires_delta=access_token_expires
    )
    return Token(access_token=access_token)


@app.get("/me")
async def read_me(token: str = Depends(oauth2_scheme)):
    """
    JWT token orqali foydalanuvchi ma'lumotlarini olish.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token yaroqsiz yoki muddati o'tgan",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = get_user(username)
    if user is None:
        raise credentials_exception
    return {"username": user["username"]}


# -------------------------------------------------
# Ilovani ishga tushurish uchun
# -------------------------------------------------
if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
```

---

### O‘rnatish va ishga tushirish

```bash
# 1. Virtual muhit (ixtiyoriy)
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

# 2. Kerakli paketlarni o‘rnatish
pip install fastapi uvicorn python-jose[cryptography] passlib[bcrypt] python-dotenv

# 3. SECRET_KEY muhit o‘zgaruvchisini belgilash
export SECRET_KEY="sizning_jwt_maxfiy_kalitingiz"   # Windows: set SECRET_KEY=...

# 4. Serverni ishga tushirish
uvicorn main:app --reload
```

**Sinov:**

```bash
# Login (form‑urlencoded)
curl -X POST "http://127.0.0.1:8000/login" \
     -H "Content-Type: application/x-www-form-urlencoded" \
     -d "username=alice&password=wonderland"

# Olingan token bilan himoyalangan endpointga murojaat
TOKEN=eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...
curl -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8000/me
```

`/login` endpointi JWT token qaytaradi, `/me` esa `Authorization: Bearer <token>` headeri orqali tokenni tekshirib, foydalanuvchi nomini qaytaradi.

---
✅ Reviewer tasdiqladi (tuzatishlar soni: 1)

</details>

**Qo'lda tekshirildi:** `/login` 200, `/me` foydalanuvchini qaytardi, noto'g'ri parol 401 berdi. **Kamchilik:** model yozgan `pip install` buyrug'ida `python-multipart` yo'q va usiz server ishga tushmaydi. Reviewer buni sezmadi. Uni alohida o'rnating: `pip install python-multipart`.

### 2-misol: so'z chastotasi va testlar (birinchi urinishda tasdiqlangan)

**Kirish:**

```bash
python main.py "Matndagi eng ko'p uchraydigan 3 ta so'zni topadigan funksiya va unga pytest testlari yoz"
```

**Jarayon:**

````text
Developer yozyapti...
   [groq: openai/gpt-oss-120b]
Reviewer tekshiryapti...
   [groq: openai/gpt-oss-120b]
Reviewer: OK
````

<details>
<summary><b>Chiqish (yakuniy natija)</b></summary>

**`top_words.py`**

```python
import re
from collections import Counter
from typing import List


def top_three_words(text: str) -> List[str]:
    """
    Matndagi eng ko'p uchraydigan 3 ta so'zni qaytaradi.

    - So'zlar harflar va raqamlar (``\\w``) kombinatsiyasidan iborat deb hisoblanadi.
    - Katta‑kichik harflar farqlanmaydi (case‑insensitive).
    - Natija chastota bo'yicha kamayish tartibida, tenglik bo'lsa alifbo tartibida.
    - Agar matnda 3 tadan kam noyob so'z bo'lsa, ularning barchasini qaytaradi.
    """
    # 1. So'zlarni ajratish (case‑insensitive)
    words = re.findall(r"\b\w+\b", text.lower())
    if not words:
        return []

    # 2. Har bir so'zning chastotasini hisoblash
    counter = Counter(words)

    # 3. Chastota → alifbo tartibi bo'yicha saralash
    #    (-count) → kamayish, word → alifbo (tenglikda)
    sorted_words = sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))

    # 4. Birinchi 3 ta so'zni olish
    top_three = [word for word, _ in sorted_words[:3]]
    return top_three
```

**`test_top_words.py`**

```python
import pytest
from top_words import top_three_words


@pytest.mark.parametrize(
    "text,expected",
    [
        # Oddiy holat
        ("apple banana apple orange banana apple", ["apple", "banana", "orange"]),
        # Katta‑kichik harflar farqlanmasligi
        ("Dog dog DOG cat CAT", ["dog", "cat"]),
        # Punctuations ignored
        ("Hello, world! Hello... world??", ["hello", "world"]),
        # Ties – alifbo tartibi ishlaydi
        ("a b c a b c d e f", ["a", "b", "c"]),
        # Bo'sh matn
        ("", []),
        # Bir so'z yetarli
        ("unique", ["unique"]),
        # Raqamlar ham so'z sifatida qabul qilinadi
        ("123 123 456 789 456 123", ["123", "456", "789"]),
    ],
)
def test_top_three_words(text, expected):
    assert top_three_words(text) == expected
```

**Oʻrnatish va ishga tushirish**

```bash
pip install pytest
pytest -q
```

---
✅ Reviewer tasdiqladi (tuzatishlar soni: 0)

</details>

**Qo'lda tekshirildi:** yozilgan 7 ta test o'tdi.

## Cheklovlar

- Reviewer kodni ishga tushirmaydi: faqat sintaksisni kompilyatsiya qiladi va AI fikrini oladi. "✅ Tasdiqladi" kod ishlashiga kafolat emas (1-misolga qarang).
- Yozilgan kodni ishlatishdan oldin o'zingiz o'qib chiqing.
- Vazifa matni va kod Groq yoki Google serverlariga yuboriladi: maxfiy ma'lumot yozmang.
