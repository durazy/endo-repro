"""Shared helpers: paths, data loading, and a retrying Gemini call."""
import os
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RESULTS = ROOT / "results"
QUESTIONS_CSV = DATA / "eshre_questions_tagged.csv"

# Paper's Table 1, ESHRE row (Yuksel Ozgor & Simavi 2024), for comparison.
PAPER = {"n": 40, "grade1": 27, "grade2": 7, "grade3": 6, "grade4": 0, "reproducibility": 0.70}

# Revision groups used in the analysis.
POST_2014 = {"changed", "partial", "new"}   # content a 2021-cutoff model could not have seen in its 2022 form
STABLE = {"unchanged"}


def load_questions() -> pd.DataFrame:
    df = pd.read_csv(QUESTIONS_CSV)
    df["group"] = df["revision_tag"].map(lambda t: "post-2014" if t in POST_2014 else "stable")
    return df


def gemini_client():
    try:
        from google import genai  # pip install google-genai
    except ImportError as e:
        raise SystemExit("Install the SDK first: pip install google-genai") from e
    use_vertex = os.environ.get("GOOGLE_GENAI_USE_VERTEXAI", "").lower() in ("true", "1")
    if not use_vertex and not (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")):
        raise SystemExit("Set GEMINI_API_KEY (free key: https://aistudio.google.com/apikey), "
                         "or use Vertex AI: GOOGLE_GENAI_USE_VERTEXAI=true, GOOGLE_CLOUD_PROJECT, GOOGLE_CLOUD_LOCATION.")
    return genai.Client()


def call_gemini(client, model: str, prompt: str, temperature=None, json_mode=False, retries=6) -> str:
    """Call Gemini with exponential backoff on rate limits / transient errors."""
    from google.genai import types
    cfg = {}
    if temperature is not None:
        cfg["temperature"] = temperature
    if json_mode:
        cfg["response_mime_type"] = "application/json"
    delay = 5
    for attempt in range(retries):
        try:
            resp = client.models.generate_content(
                model=model, contents=prompt,
                config=types.GenerateContentConfig(**cfg) if cfg else None,
            )
            return (resp.text or "").strip()
        except Exception as e:  # noqa: BLE001 - surface the error after retries
            if attempt == retries - 1:
                raise
            print(f"  retry {attempt + 1}/{retries} after error: {str(e)[:120]}")
            time.sleep(delay)
            delay = min(delay * 2, 90)
    return ""
