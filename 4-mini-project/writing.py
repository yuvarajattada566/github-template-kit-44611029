import json
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent
MODEL = "openai/gpt-oss-20b"


def generate(kind, facts, key):
    prompt = (ROOT / "prompts" / f"{kind}.txt").read_text(encoding="utf8")
    response = requests.post("https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {key}"},
        json={"model": MODEL, "response_format": {"type": "json_object"},
              "messages": [{"role": "system", "content": prompt},
                           {"role": "user", "content": json.dumps(facts, allow_nan=False)}]},
        timeout=40)
    response.raise_for_status()
    try:
        raw = response.json()["choices"][0]["message"]["content"]
        note = json.loads(raw)["text"]
        if not isinstance(note, str) or not note.strip():
            raise ValueError
    except (KeyError, IndexError, ValueError, TypeError) as exc:
        raise ValueError("Groq returned an empty or invalid draft. Try again.") from exc
    return note.strip()


def build_report(scores, quarter, key):
    reviews = []
    metrics = ["delivery_pct","reject_pct","avg_price","score","rank"]
    records = json.loads(scores[metrics].round(2).to_json(orient="records"))
    for supplier, record in zip(scores.index, records):
        reviews.append(f"{supplier}\n" + generate("review", {"quarter":quarter, **record}, key))
    eligible = scores.dropna(subset=["score"])
    email = ""
    if not eligible.empty:
        lowest = eligible[eligible.score == eligible.score.min()].index[0]
        facts = records[scores.index.get_loc(lowest)]
        email = f"Supplier: {lowest}\n\n" + generate("email", {"quarter":quarter, **facts}, key)
    summary = generate("summary", {"quarter":quarter, "suppliers":records}, key)
    return "\n\n".join(reviews), email, summary
