"""Load and validate kwq YAML search files."""
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict

SearchField = Literal["text_search", "full_search", "title_abstract", "keywords_search"]


class Version(BaseModel):
    model_config = ConfigDict(extra="ignore")
    version: str
    kwq: str
    first_year: int | None = None
    last_year: int | None = None
    search_field: SearchField | None = None
    doc_types: list[str] | None = None
    # Document types to keep (SOLR pub_class): article, preprint, proceeding, chapter, book, monograph, seminar.
    # None / [] = keep every type. Applied inside SOLR, so it shrinks the pull and the BigQuery cost too.
    pub_classes: list[str] | None = None
    max_docs: int | None = None
    for_level1: list[str] = []
    for_level2: list[str] = []
    notes: str = ""


class Search(BaseModel):
    model_config = ConfigDict(extra="ignore")
    search_name: str
    relevance_definition: str = ""  # labeling rubric (may contain exclusions); shown in dashboard / sent to LLM
    scoring_guide: str | None = None  # what each 1-5 score means; shown next to the spot-check table
    embedding_topic_definition: str | list[str] | None = None  # positive-only text(s) to embed; no negation
    defaults: dict = {}
    versions: list[Version]

    def get(self, version: str) -> Version:
        """Return the version with search-level defaults filled in."""
        v = next(v for v in self.versions if v.version == version)
        d = self.defaults
        return v.model_copy(update={
            "first_year": v.first_year if v.first_year is not None else d.get("first_year", 2000),
            "last_year": v.last_year if v.last_year is not None else d.get("last_year"),
            "search_field": v.search_field or d.get("search_field", "text_search"),
            "doc_types": v.doc_types or d.get("doc_types", ["publication"]),
            "pub_classes": v.pub_classes if v.pub_classes is not None else d.get("pub_classes"),
            "max_docs": v.max_docs if v.max_docs is not None else d.get("max_docs", 500_000),
        })


def load_search(path: str | Path) -> Search:
    return Search(**yaml.safe_load(Path(path).read_text()))
