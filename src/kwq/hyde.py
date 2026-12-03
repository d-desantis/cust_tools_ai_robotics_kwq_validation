"""Hypothetical Document Expansion (HyDE) of the embedding topic definition.

Each positive-only anchor in the YAML is expanded by Gemini into N hypothetical abstracts. The abstracts are embedded
(Encode API, same model as the stored vectors), averaged into ONE topic centroid, and every embedded doc gets
`cos_to_hyde_centroid` = cosine to that centroid. It sits next to `cos_to_definition` (max cosine over the raw anchors);
neither replaces the other.

Generated text is cached in data/interim/<search>/hyde.parquet, keyed by a hash of (model, prompt, n, anchors), so reruns
and every version reuse the same abstracts and the centroid does not move between versions. Edit an anchor or the prompt and
the abstracts are regenerated.

CAVEAT: the abstracts reflect Gemini's idea of the topic, and Gemini is also the relevance judge, so their errors can correlate.
Check the AUC card on the Precision tab (hyde vs definition vs centroid) before trusting the score.

Backfill existing versions without refetching anything:  uv run python -m kwq.hyde kwq_test/ai_robotics.yaml [--version v5a]
"""
import argparse
import hashlib
import os
import time

import numpy as np
import pandas as pd
from dotenv import load_dotenv
from pydantic import BaseModel

from kwq.compare import root
from kwq.config import load_search
from kwq.embed import _unit, cosine_summary, encode_texts
from kwq.judge import _describe

load_dotenv(".env")

HYDE_MODEL = "gemini-2.5-flash"
N_PER_ANCHOR = 5
RETRIES = 3

PROMPT = """You are helping define a research topic for embedding-based matching.

TOPIC ANCHOR:
{anchor}

Write {n} different hypothetical abstracts (150-200 words each) of research papers that fall squarely inside this topic.
Vary the sub-area, the method, the robot or system studied and the application, so together they cover the topic and do
not repeat each other. Write plain abstract text only: no titles, no headings, no lists, no mention of this prompt."""


class HydeError(RuntimeError):
    """HyDE failure with no keys or URLs in the message."""


class _Abstracts(BaseModel):
    abstracts: list[str]


def _generator(model: str = HYDE_MODEL):
    from google import genai
    from google.genai import types

    key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not key:  # the key's value is never printed; only whether it exists
        raise HydeError("No Gemini key found: set GEMINI_API_KEY or GOOGLE_API_KEY in .env")
    client = genai.Client(api_key=key, http_options=types.HttpOptions(api_version="v1beta"))

    def generate(prompt: str) -> list[str]:
        resp = client.models.generate_content(model=model, contents=prompt, config=types.GenerateContentConfig(
            temperature=1.0, response_mime_type="application/json", response_schema=_Abstracts))
        return list(resp.parsed.abstracts)

    return generate


def hyde_id(anchors: list[str], n: int = N_PER_ANCHOR, model: str = HYDE_MODEL) -> str:
    return hashlib.sha1("\n".join([model, str(n), PROMPT, *anchors]).encode()).hexdigest()[:10]


def hyde_texts(search_name: str, anchors: list[str], n: int = N_PER_ANCHOR, generate=None) -> list[str]:
    """Generated abstracts for the anchors, from cache when the anchors/prompt/model are unchanged."""
    anchors = [" ".join(a.split()) for a in anchors]
    hid = hyde_id(anchors, n)
    path = root() / "interim" / search_name / "hyde.parquet"
    if path.exists():
        cached = pd.read_parquet(path)
        if (cached["hyde_id"] == hid).all():
            return cached["text"].tolist()
    generate = generate or _generator()
    rows = []
    for i, a in enumerate(anchors):
        for attempt in range(1, RETRIES + 1):
            try:
                texts = [t.strip() for t in generate(PROMPT.format(anchor=a, n=n)) if t.strip()]
            except Exception as e:  # sanitised: never echo the key
                if attempt == RETRIES:
                    raise HydeError(f"Gemini failed for anchor {i}: {_describe(e)}") from None
                time.sleep(2 ** attempt)
                continue
            if texts:
                break
        else:
            raise HydeError(f"Gemini returned no abstracts for anchor {i}")
        rows += [{"hyde_id": hid, "anchor": i, "text": t} for t in texts]
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_parquet(path, index=False)
    return [r["text"] for r in rows]


def hyde_centroid(search_name: str, anchors: list[str], n: int = N_PER_ANCHOR, generate=None) -> np.ndarray:
    """Unit-length mean of the embedded hypothetical abstracts."""
    return _unit(encode_texts(hyde_texts(search_name, anchors, n, generate)).mean(axis=0))


def add_hyde_scores(search_name: str, version: str, anchors: list[str], centroid: np.ndarray | None = None) -> dict:
    """Add/replace cos_to_hyde_centroid in the version's cosine_scores.parquet; returns summary metrics for metrics.json."""
    d = root() / "interim" / search_name / version
    emb = pd.read_parquet(d / "embeddings.parquet")
    scores = pd.read_parquet(d / "cosine_scores.parquet").drop(columns="cos_to_hyde_centroid", errors="ignore")
    c = hyde_centroid(search_name, anchors) if centroid is None else centroid
    X = _unit(emb.drop(columns="id").to_numpy(dtype="float32"))
    hy = pd.DataFrame({"id": emb["id"].values, "cos_to_hyde_centroid": X @ c})
    scores.merge(hy, on="id", validate="1:1").to_parquet(d / "cosine_scores.parquet", index=False)
    return {k.replace("cos_centroid", "cos_hyde"): v for k, v in cosine_summary(hy["cos_to_hyde_centroid"]).items()}


def main() -> None:
    ap = argparse.ArgumentParser(description="Add cos_to_hyde_centroid to versions that already have embeddings.")
    ap.add_argument("yaml_path")
    ap.add_argument("--version", action="append", help="repeatable; default = every version with embeddings")
    a = ap.parse_args()
    search = load_search(a.yaml_path)
    anchors = search.embedding_topic_definition
    if not anchors:
        raise SystemExit("No embedding_topic_definition in the YAML.")
    anchors = [anchors] if isinstance(anchors, str) else anchors
    c = hyde_centroid(search.search_name, anchors)
    for v in a.version or [x.version for x in search.versions]:
        d = root() / "interim" / search.search_name / v
        if not (d / "embeddings.parquet").exists() or not (d / "cosine_scores.parquet").exists():
            print(f"{v}: no embeddings, skipped")
            continue
        m = add_hyde_scores(search.search_name, v, anchors, c)
        mp = d / "metrics.json"
        if mp.exists():
            import json
            mp.write_text(json.dumps(json.loads(mp.read_text()) | m, indent=2, default=str))
        print(f"{v}: cos_to_hyde_centroid added (mean {m['cos_hyde_mean']:.3f})")


if __name__ == "__main__":
    main()
