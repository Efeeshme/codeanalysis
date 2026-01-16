import json
from typing import Dict
from openai import OpenAI
from .scorer import calibrate_score



SYSTEM_PROMPT = """
You are a strict software project reviewer.

You will receive a PARTIAL but REAL subset of a repository.
Do NOT assume unseen code.

Return ONLY valid JSON with this schema:
{
  "score": number (1-10),
  "reasons": array of strings,
  "improvement_steps": array of strings
}

No markdown. No extra text.
"""

# AI tarafında prompt şişmesini kontrol etmek için
MAX_AI_FILE_CHARS = 1500


def evaluate_project(field: str, repo_url: str, code_files: Dict[str, str]) -> Dict:
    """
    1) Repo kodlarını AI'ya gönderir
    2) Ham skor + gerekçeleri alır
    3) Skoru kalibre eder
    4) Şeffaf çıktıyı döner
    """

    # 🔴 Hard fail: hiç kod yoksa
    if not code_files:
        return {
            "raw_score": 1,
            "score": 1,
            "band": "LOW",
            "label": "Poor / Incomplete project",
            "reasons": ["No source code files were available for analysis."],
            "improvement_steps": [
                "Expose source code files in the repository.",
                "Avoid committing only configs/assets without actual source code.",
            ],
        }

    client = OpenAI()

    # 🔹 En sinyalli dosyaları öne al
    def sort_key(path: str):
        p = path.lower()
        is_source = p.endswith((".py", ".js", ".ts", ".java", ".cpp", ".go", ".rs"))
        return (0 if is_source else 1, len(path), path)

    selected_paths = sorted(code_files.keys(), key=sort_key)

    # 🔹 Kod bloklarını oluştur (AI için kısıtlı)
    code_block_parts = []
    for path in selected_paths:
        content = (code_files.get(path) or "")[:MAX_AI_FILE_CHARS]
        code_block_parts.append(f"--- {path} ---\n{content}")

    code_block = "\n\n".join(code_block_parts)

    user_prompt = f"""
User selected field: {field}
Repository: {repo_url}

Analyzed files (subset):
{selected_paths}

Code content (subset):
{code_block}

Rules:
- Evaluate only what you see.
- State limitations clearly (what you could NOT review).
- Prefer concrete, actionable improvement steps.
"""

    # 🔹 AI çağrısı
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.3,
    )

    content = response.choices[0].message.content

    # 🔹 JSON parse + fail-safe
    try:
        result = json.loads(content)
    except json.JSONDecodeError:
        return {
            "raw_score": 2,
            "score": 2,
            "band": "LOW",
            "label": "Unstable analysis",
            "reasons": ["AI returned an invalid JSON response."],
            "improvement_steps": [
                "Retry the analysis.",
                "Reduce repository size or complexity.",
            ],
        }

    # 🔹 Kalibrasyon
    raw_score = result.get("score", 1)
    reasons = result.get("reasons", [])

    calibrated = calibrate_score(raw_score, reasons)

    # 🔹 Final, şeffaf çıktı
    return {
        "raw_score": raw_score,
        "score": calibrated["final_score"],
        "band": calibrated["band"],
        "label": calibrated["label"],
        "reasons": reasons,
        "improvement_steps": result.get("improvement_steps", []),
    }