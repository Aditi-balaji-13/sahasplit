"""
LLM-based natural language parsing for expense intents.
Uses Groq (llama-3.1-8b-instant) with a regex fallback.
"""
import json
import os
import re
from typing import Dict, List, Optional

from groq import Groq

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
_client: Optional[Groq] = None


def _get_client() -> Groq:
    global _client
    if _client is None:
        _client = Groq(api_key=GROQ_API_KEY)
    return _client


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def parse_expense_intent(
    text: str,
    friend_names: List[str],
    current_user_name: str,
) -> Optional[Dict]:
    """
    Parse a free-form expense sentence into a structured dict:

        {
            "amount":       float,          # required
            "description":  str,            # e.g. "dinner"
            "payer":        str,            # "me" or a friend's name
            "split_with":   list[str],      # names of people who owe
            "split_equally": bool,          # True = equal split; False = others owe full amount
        }

    Returns None if amount cannot be extracted.
    """
    if GROQ_API_KEY:
        try:
            return _llm_parse(text, friend_names, current_user_name)
        except Exception as exc:
            print(f"[nlp] LLM parse failed ({exc}), falling back to regex")

    return _regex_parse(text)


# ---------------------------------------------------------------------------
# LLM path
# ---------------------------------------------------------------------------

_SYSTEM = (
    "You extract Splitwise expense information from user speech and return only valid JSON. "
    "Never add explanation or markdown — output raw JSON only."
)

_PROMPT_TEMPLATE = """Extract Splitwise expense info from the sentence below.

Sentence: "{text}"
Current user: {user}
Known friends: {friends}

Return a JSON object with these keys:
- "amount"       : number  (required — the dollar amount)
- "description"  : string  (1-3 words: what the expense was for)
- "payer"        : string  ("me" if the current user paid, otherwise the friend's name)
- "split_with"   : array   (names of the people who OWE money, not including the payer)
- "split_equally": boolean (true = split evenly among everyone including payer; false = split_with people owe the full amount)

Rules:
- "I paid $60 for dinner with John and Sarah" → payer="me", split_with=["John","Sarah"], split_equally=true
- "I paid $60 for John" → payer="me", split_with=["John"], split_equally=false  (John owes the full $60)
- "John owes me $50"    → payer="me", split_with=["John"], split_equally=false, amount=50
- Match friend names loosely to the known friends list.
- description should be short (e.g. "dinner", "groceries", "uber").

JSON:"""


def _llm_parse(text: str, friend_names: List[str], current_user_name: str) -> Optional[Dict]:
    friends_str = ", ".join(friend_names) if friend_names else "none"
    prompt = _PROMPT_TEMPLATE.format(
        text=text,
        user=current_user_name,
        friends=friends_str,
    )

    response = _get_client().chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[
            {"role": "system", "content": _SYSTEM},
            {"role": "user", "content": prompt},
        ],
        temperature=0.1,
        max_tokens=200,
    )

    raw = response.choices[0].message.content.strip()
    # Strip accidental markdown fences
    raw = re.sub(r"^```[a-z]*\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)

    data = json.loads(raw)

    # Normalise
    amount = float(data.get("amount", 0))
    if not amount:
        return None

    return {
        "amount": amount,
        "description": str(data.get("description") or "expense").strip(),
        "payer": str(data.get("payer") or "me").strip(),
        "split_with": [str(n).strip() for n in (data.get("split_with") or [])],
        "split_equally": bool(data.get("split_equally", True)),
    }


# ---------------------------------------------------------------------------
# Regex fallback
# ---------------------------------------------------------------------------

def _regex_parse(text: str) -> Optional[Dict]:
    """Minimal regex parser used when Groq is unavailable."""
    amount_m = re.search(r"\$?(\d+(?:\.\d+)?)", text)
    if not amount_m:
        return None

    amount = float(amount_m.group(1))
    description = "expense"
    for kw in ("dinner", "lunch", "breakfast", "coffee", "groceries",
                "uber", "taxi", "lyft", "rent", "utilities", "gas"):
        if kw in text.lower():
            description = kw
            break

    return {
        "amount": amount,
        "description": description,
        "payer": "me",
        "split_with": [],
        "split_equally": True,
    }
