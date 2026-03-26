from __future__ import annotations

import hashlib
import random
import re

import pandas as pd

from constants import (
    AI_RECOMMENDATION_COLUMN,
    ALTERNATIVES_COLUMN,
    AUDIT_HISTORY_COLUMN,
    AUTO_APPROVE_THRESHOLD,
    CONFIDENCE_COLUMN,
    DECISION_SOURCE_COLUMN,
    DOMAIN_COLUMN,
    EXPLANATION_COLUMN,
    LAST_UPDATED_COLUMN,
    LEVEL_COLUMN,
    MAPPED_ONTOLOGY_COLUMN,
    MATCH_SOURCE_COLUMN,
    ONTOLOGY_ID_COLUMN,
    ONTOLOGY_LIBRARY,
    ORIGINAL_COLUMN,
    RECORD_ID_COLUMN,
    REQUIRED_COLUMN,
    REVIEWER_COLUMN,
    REVIEWER_NAME,
    REVIEW_NOTES_COLUMN,
    REVIEW_STATE_COLUMN,
    REVIEW_STATE_TO_STATUS,
    SAMPLE_VALUES_COLUMN,
    SELECTION_COLUMN,
    SIMILARITY_GROUP_COLUMN,
    SIMILARITY_GROUP_COUNT_COLUMN,
    STATUS_COLUMN,
)
from data_logic import sample_values_for_series


def _normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(text).lower()).strip()


def _tokens(text: str) -> set[str]:
    return {token for token in _normalize(text).split() if token}


def _rng_for_column(column_name: str) -> random.Random:
    seed = int(hashlib.sha1(column_name.encode("utf-8")).hexdigest()[:8], 16)
    return random.Random(seed)


def _sample_score(ontology: str, sample_values: list[str], column_name: str) -> int:
    values = [str(value).strip().lower() for value in sample_values if str(value).strip()]
    joined = " ".join(values)
    normalized_name = _normalize(column_name)

    def has(pattern: str) -> bool:
        return any(re.search(pattern, value) for value in values)

    if ontology == "PATIENT_ID" and has(r"^p[-_ ]?\d+"):
        return 28
    if ontology == "SAMPLE_ID" and has(r"^s[-_ ]?\d+"):
        return 28
    if ontology == "AGE_AT_DIAGNOSIS" and values and all(re.fullmatch(r"\d{1,3}", value) for value in values):
        return 16
    if ontology == "AJCC_PATH_STAGE" and (has(r"^(stage )?(i|ii|iii|iv)[ab]?$") or "stage" in joined):
        return 22
    if ontology == "AJCC_PATH_T_STAGE" and has(r"^[cp]?t[0-4x]"):
        return 24
    if ontology == "AJCC_PATH_N_STAGE" and has(r"^[cp]?n[0-3x]"):
        return 24
    if ontology == "AJCC_PATH_M_STAGE" and has(r"^[cp]?m[01x]"):
        return 24
    if ontology == "AJCC_CLIN_N_STAGE" and has(r"^cn[0-3x]"):
        return 26
    if ontology in {"IHC_ER_STATUS", "IHC_PR_STATUS"} and set(values) & {
        "positive",
        "negative",
        "equivocal",
        "pos",
        "neg",
    }:
        return 20
    if ontology == "IHC_HER2_STATUS" and set(values) & {"0", "1+", "2+", "3+"}:
        return 22
    if ontology == "HER2_FISH_STATUS" and (
        has(r"^\d+(\.\d+)?$") or "ratio" in normalized_name or "fish" in normalized_name
    ):
        return 20
    if ontology == "SEX" and set(values) & {"male", "female", "m", "f"}:
        return 20
    if ontology == "GENDER_IDENTITY" and set(values) & {"woman", "man", "non-binary"}:
        return 18
    if ontology == "RACE" and set(values) & {"white", "asian", "black"}:
        return 18
    if ontology == "ETHNICITY" and set(values) & {"hispanic", "non-hispanic", "unknown"}:
        return 18
    if ontology == "TOBACCO_SMOKING_HISTORY" and set(values) & {"never", "former", "current"}:
        return 20
    if ontology == "MENOPAUSAL_STATUS" and set(values) & {"pre", "post", "unknown"}:
        return 20
    if ontology == "OS_MONTHS" and values and all(re.fullmatch(r"\d+(\.\d+)?", value) for value in values):
        return 16
    if ontology == "OS_STATUS" and set(values) & {"living", "deceased", "0:alive", "1:deceased"}:
        return 22
    if ontology == "DFS_STATUS" and set(values) & {"diseasefree", "recurred", "ned", "progressed"}:
        return 18
    if ontology == "PRIMARY_SITE" and set(values) & {"breast", "lung", "liver", "lymph node"}:
        return 16
    if ontology == "BIOPSY_SITE" and ("node" in joined or "mass" in joined or "bone" in joined):
        return 16
    if ontology == "HISTOLOGY" and ("carcinoma" in joined or "oncotree" in normalized_name):
        return 18
    if ontology == "TUMOR_GRADE" and set(values) & {"g1", "g2", "g3", "gx"}:
        return 20
    if ontology == "TREATMENT_RESPONSE" and set(values) & {"pr", "sd", "cr", "unknown", "pd"}:
        return 16
    return 0


def _rank_candidates(column_name: str, sample_values: list[str]) -> list[dict[str, object]]:
    rng = _rng_for_column(column_name)
    normalized_name = _normalize(column_name)
    name_tokens = _tokens(column_name)
    ranked = []

    for ontology, meta in ONTOLOGY_LIBRARY.items():
        keyword_hits = 0
        exact_hit = False
        for keyword in meta["keywords"]:
            normalized_keyword = _normalize(keyword)
            if normalized_keyword == normalized_name:
                keyword_hits += 38
                exact_hit = True
            elif normalized_keyword and normalized_keyword in normalized_name:
                keyword_hits += 17
        overlap = len(name_tokens & (_tokens(" ".join(meta["keywords"])) | _tokens(meta["description"])))
        name_score = keyword_hits + overlap * 8
        sample_score = _sample_score(ontology, sample_values, column_name)
        score = min(99, 24 + name_score + sample_score + rng.randint(0, 6))
        if exact_hit and sample_score:
            score = min(99, score + 8)
        ranked.append(
            {
                "ontology": ontology,
                "score": int(score),
                "exact_hit": exact_hit,
                "name_score": int(name_score),
                "sample_score": int(sample_score),
                "meta": meta,
            }
        )

    ranked.sort(key=lambda item: (-int(item["score"]), item["ontology"]))
    return ranked


def _match_source(candidate: dict[str, object]) -> str:
    if candidate["exact_hit"]:
        return "Dictionary"
    if int(candidate["sample_score"]) >= 22 and int(candidate["name_score"]) < 34:
        return "Value Matching"
    if int(candidate["name_score"]) >= 52 and int(candidate["sample_score"]) >= 8:
        return "Ontology Retrieval"
    if int(candidate["name_score"]) >= 30:
        return "Semantic Model"
    return "LLM Review"


def _initial_audit_history(
    column_name: str,
    ontology: str,
    confidence: int,
    review_state: str,
    timestamp: str,
) -> list[dict[str, str]]:
    history = [
        {
            "timestamp": timestamp,
            "actor": "MetaHarmonizer Engine",
            "action": "Suggested",
            "detail": f"Suggested {ontology} for {column_name} at {confidence}% review confidence.",
            "bulk_scope": "",
        }
    ]
    if review_state == "Auto-approved":
        history.append(
            {
                "timestamp": timestamp,
                "actor": "Review Service",
                "action": "Auto-approved",
                "detail": "Confidence exceeded the > 90 auto-approve threshold.",
                "bulk_scope": "",
            }
        )
    return history


def _explanation(column_name: str, candidate: dict[str, object], sample_values: list[str]) -> str:
    return (
        f"Mapped {column_name} to {candidate['ontology']} using "
        f"{_match_source(candidate).lower()} evidence from header tokens and sample values "
        f"such as {', '.join(sample_values)}."
    )


def build_review_rows(source_df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    base_timestamp = pd.Timestamp.utcnow().floor("s")

    for index, column_name in enumerate(source_df.columns, start=1):
        sample_values = sample_values_for_series(source_df[column_name])
        ranked = _rank_candidates(column_name, sample_values)
        primary = ranked[0]
        ontology = primary["ontology"]
        meta = ONTOLOGY_LIBRARY[ontology]
        confidence = int(primary["score"])
        review_state = "Auto-approved" if confidence > AUTO_APPROVE_THRESHOLD else "Needs Review"
        timestamp = (base_timestamp + pd.Timedelta(seconds=index)).strftime("%Y-%m-%d %H:%M:%S UTC")
        alternatives = [
            {
                "ontology": item["ontology"],
                "score": int(item["score"]),
                "id": item["meta"]["id"],
                "description": item["meta"]["description"],
                "domain": item["meta"]["domain"],
            }
            for item in ranked[:4]
        ]
        rows.append(
            {
                RECORD_ID_COLUMN: index,
                SELECTION_COLUMN: False,
                ORIGINAL_COLUMN: column_name,
                AI_RECOMMENDATION_COLUMN: ontology,
                MAPPED_ONTOLOGY_COLUMN: ontology,
                CONFIDENCE_COLUMN: confidence,
                STATUS_COLUMN: REVIEW_STATE_TO_STATUS[review_state],
                REVIEW_STATE_COLUMN: review_state,
                MATCH_SOURCE_COLUMN: _match_source(primary),
                DOMAIN_COLUMN: meta["domain"],
                ONTOLOGY_ID_COLUMN: meta["id"],
                LEVEL_COLUMN: meta["level"],
                REQUIRED_COLUMN: bool(meta["required"]),
                SAMPLE_VALUES_COLUMN: " | ".join(sample_values),
                SIMILARITY_GROUP_COLUMN: meta["group"],
                SIMILARITY_GROUP_COUNT_COLUMN: 0,
                EXPLANATION_COLUMN: _explanation(column_name, primary, sample_values),
                ALTERNATIVES_COLUMN: alternatives,
                REVIEW_NOTES_COLUMN: "",
                DECISION_SOURCE_COLUMN: (
                    "Auto-approved" if review_state == "Auto-approved" else "Awaiting curator review"
                ),
                LAST_UPDATED_COLUMN: timestamp,
                REVIEWER_COLUMN: "Unassigned" if review_state == "Needs Review" else REVIEWER_NAME,
                AUDIT_HISTORY_COLUMN: _initial_audit_history(
                    column_name,
                    ontology,
                    confidence,
                    review_state,
                    timestamp,
                ),
            }
        )

    frame = pd.DataFrame(rows)
    if frame.empty:
        return frame
    frame[SIMILARITY_GROUP_COUNT_COLUMN] = (
        frame.groupby(SIMILARITY_GROUP_COLUMN)[RECORD_ID_COLUMN].transform("count").astype(int)
    )
    return frame


def search_ontology_catalog(query: str, limit: int = 10) -> list[dict[str, str]]:
    normalized_query = _normalize(query)
    results = []
    for ontology, meta in ONTOLOGY_LIBRARY.items():
        haystack = " ".join(
            [
                ontology,
                meta["id"],
                meta["display"],
                meta["description"],
                meta["domain"],
                meta["group"],
                " ".join(meta["keywords"]),
            ]
        ).lower()
        if normalized_query and normalized_query not in haystack:
            continue
        results.append(
            {
                "ontology": ontology,
                "id": meta["id"],
                "domain": meta["domain"],
                "level": meta["level"],
                "description": meta["description"],
            }
        )
    return results[:limit]
