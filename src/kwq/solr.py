"""Run a kwq against the Dimensions SOLR publications core. Returns id + score only.

SOLR_CORE_URL_CRED holds the full core URL with embedded credentials. Credentials are
split out into basic auth and never logged; errors are re-raised without the URL.
"""
import os
import random
import re
from time import sleep
from urllib.parse import urlparse

import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv(".env")


class SolrError(RuntimeError):
    """Sanitised SOLR failure (no URL or credentials in the message)."""


def _core() -> tuple[str, tuple[str, str]]:
    raw = os.getenv("SOLR_CORE_URL_CRED")
    if not raw:
        raise SolrError("SOLR_CORE_URL_CRED is not set")
    p = urlparse(raw)
    url = f"{p.scheme}://{p.hostname}{f':{p.port}' if p.port else ''}{p.path.rstrip('/')}/select"
    return url, (p.username or "", p.password or "")


_TOKEN = re.compile(r'"[^"]*"|\(|\)|\bAND\b|\bOR\b|\bNOT\b|[^\s()"]+')
_OPS = {"(", ")", "AND", "OR", "NOT"}


def expand_terms(q: str, fields: tuple[str, ...]) -> str:
    """Rewrite every term/phrase T as (f1:T OR f2:T), keeping operators and parentheses.

    This gives true multi-field semantics: an AND can be satisfied by one term in the title and the other in the
    abstract, which `title:(...) OR abstract:(...)` cannot do.
    """
    return " ".join(t if t in _OPS else "(" + " OR ".join(f"{f}:{t}" for f in fields) + ")" for t in _TOKEN.findall(q))


def build_q(kwq: str, search_field: str = "text_search") -> str:
    """Build the SOLR query for a kwq.

    text_search / full_search / keywords_search: wrap the whole kwq as field:( ... ) (applies to every clause).
    title_abstract: expand every term over the title and abstract fields only (see expand_terms).
    NOTE: text_search is a merged field that also includes sn_jats_keywords (Springer keyword lists), subtitles and MeSH
    terms, which can match unrelated papers with generic keyword lists; title_abstract avoids that.
    """
    q = kwq.replace("“", '"').replace("”", '"').strip()
    if search_field == "title_abstract":
        return expand_terms(q, ("title", "abstract"))
    return f"{search_field}:({q})"


PUB_CLASSES = ("article", "preprint", "proceeding", "chapter", "book", "monograph", "seminar")  # SOLR `pub_class` values


def build_fq(first_year: int | None, last_year: int | None, pub_classes: list[str] | None = None) -> list[str]:
    """Filter queries applied inside SOLR: publication year range and (optionally) document type (`pub_class`)."""
    fq = []
    if first_year is not None or last_year is not None:
        fq.append(f"pub_year:[{first_year if first_year is not None else '*'} TO {last_year if last_year is not None else '*'}]")
    if pub_classes:
        bad = [c for c in pub_classes if c not in PUB_CLASSES]
        if bad:
            raise SolrError(f"Unknown pub_classes {bad}; valid values: {list(PUB_CLASSES)}")
        fq.append(f"pub_class:({' OR '.join(pub_classes)})")
    return fq


def _post(params: dict) -> dict:
    url, auth = _core()
    try:
        r = requests.post(url, data={**params, "wt": "json"}, auth=auth, timeout=600)
        r.raise_for_status()
    except requests.RequestException as e:  # str(e) can contain the URL, so do not include it
        status = getattr(getattr(e, "response", None), "status_code", None)
        raise SolrError(f"SOLR request failed: {type(e).__name__}, http_status={status}") from None
    return r.json()


def count_kwq(kwq: str, search_field: str = "text_search", first_year: int | None = None,
              last_year: int | None = None, pub_classes: list[str] | None = None) -> int:
    """Number of matching publications, without pulling any rows."""
    res = _post({"q": build_q(kwq, search_field), "fq": build_fq(first_year, last_year, pub_classes), "rows": 0})
    return int(res["response"]["numFound"])


def run_kwq(kwq: str, doc_type: str = "publication", search_field: str = "text_search",
            first_year: int | None = None, last_year: int | None = None, pub_classes: list[str] | None = None,
            rows: int = 10_000_000, pause: float = 2.0) -> pd.DataFrame:
    if doc_type != "publication":
        raise SolrError(f"Only the publications core is configured (got {doc_type!r})")
    res = _post({"q": build_q(kwq, search_field), "fq": build_fq(first_year, last_year, pub_classes),
                 "fl": "id,score,pub_class", "rows": rows})
    sleep(random.uniform(pause, pause * 2))  # be polite to the server
    docs = res["response"]["docs"]
    df = pd.DataFrame.from_records(docs) if docs else pd.DataFrame(columns=["id", "score", "pub_class"])
    return df.assign(doc_type=doc_type)


def fetch_text(ids: list[str], chunk: int = 100) -> pd.DataFrame:
    """Title and abstract for specific publication ids, straight from SOLR (no BigQuery cost). Used by the relevance judge.

    Returns columns id, title, abstract ('' when missing). Ids SOLR does not return are simply absent.
    """
    out = []
    for i in range(0, len(ids), chunk):
        part = ids[i:i + chunk]
        res = _post({"q": "id:(" + " OR ".join(part) + ")", "fl": "id,title,abstract", "rows": len(part)})
        out += [{"id": d["id"], "title": d.get("title") or "", "abstract": d.get("abstract") or ""} for d in res["response"]["docs"]]
    return pd.DataFrame(out, columns=["id", "title", "abstract"])
