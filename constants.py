APP_TITLE = "MetaHarmonizer Review Dashboard"
APP_SUBTITLE = (
    "High-fidelity Streamlit prototype for cBioPortal metadata review with "
    "real upload validation, simulated async mapping progress, durable local "
    "state, and preview-safe bulk actions."
)
APP_TAGLINE = "Human-in-the-loop metadata harmonization for clinical studies"
PROTOTYPE_POLICY_NOTE = (
    "Clean export is blocked until every unresolved row is reviewed. "
    "The explicit warning export writes only resolved mappings plus a warning artifact."
)

AUTO_APPROVE_THRESHOLD = 90
PAGE_SIZE = 10
PREVIEW_ROW_COUNT = 6
SAMPLE_VALUE_LIMIT = 3
REVIEWER_NAME = "Clinical Curator"
REVIEWER_TEAM = "Metadata QA"

RECORD_ID_COLUMN = "Record ID"
SELECTION_COLUMN = "Select"
ORIGINAL_COLUMN = "Original Column"
AI_RECOMMENDATION_COLUMN = "AI Recommendation"
MAPPED_ONTOLOGY_COLUMN = "Mapped Ontology"
CONFIDENCE_COLUMN = "Confidence Score"
STATUS_COLUMN = "Status"
REVIEW_STATE_COLUMN = "Review State"
MATCH_SOURCE_COLUMN = "Match Source"
DOMAIN_COLUMN = "Domain"
ONTOLOGY_ID_COLUMN = "Ontology ID"
LEVEL_COLUMN = "cBioPortal Level"
REQUIRED_COLUMN = "Required"
SAMPLE_VALUES_COLUMN = "Sample Values"
SIMILARITY_GROUP_COLUMN = "Similarity Group"
SIMILARITY_GROUP_COUNT_COLUMN = "Similar Group Count"
EXPLANATION_COLUMN = "Explanation"
ALTERNATIVES_COLUMN = "Alternatives"
REVIEW_NOTES_COLUMN = "Review Notes"
DECISION_SOURCE_COLUMN = "Decision Source"
LAST_UPDATED_COLUMN = "Last Updated"
REVIEWER_COLUMN = "Reviewer"
AUDIT_HISTORY_COLUMN = "Audit History"

REVIEW_STATES = [
    "Needs Review",
    "Rejected",
    "Auto-approved",
    "Approved",
    "Overridden",
]
SIMPLE_STATUSES = ["Pending", "Approved", "Rejected"]
UNRESOLVED_STATES = ("Needs Review", "Rejected")
RESOLVED_STATES = ("Auto-approved", "Approved", "Overridden")
REVIEW_STATE_TO_STATUS = {
    "Needs Review": "Pending",
    "Rejected": "Rejected",
    "Auto-approved": "Approved",
    "Approved": "Approved",
    "Overridden": "Approved",
}

MATCH_SOURCE_OPTIONS = [
    "Dictionary",
    "Value Matching",
    "Semantic Model",
    "Ontology Retrieval",
    "LLM Review",
]

SHORTCUT_MAP = {
    "shortcut_approve_current": "a",
    "shortcut_reject_current": "r",
    "shortcut_override_current": "o",
    "shortcut_bulk_preview_current": "b",
    "shortcut_next_unresolved": "n",
    "shortcut_previous_unresolved": "p",
    "shortcut_undo_last_action": "u",
}

MAPPING_PHASES = [
    {
        "code": "queued",
        "label": "Queued",
        "duration": 0.35,
        "progress": 5,
        "event": "Mapping request accepted by the logical API boundary.",
    },
    {
        "code": "loading_models",
        "label": "Loading MetaHarmonizer assets",
        "duration": 0.55,
        "progress": 22,
        "event": "Adapter prepared the mock ontology and review scoring assets.",
    },
    {
        "code": "parsing_input",
        "label": "Parsing validated upload",
        "duration": 0.55,
        "progress": 43,
        "event": "Upload columns and sample values were normalized for review.",
    },
    {
        "code": "schema_mapping",
        "label": "Ranking ontology matches",
        "duration": 0.9,
        "progress": 74,
        "event": "The adapter generated ranked ontology matches for each source field.",
    },
    {
        "code": "building_review_rows",
        "label": "Persisting review rows",
        "duration": 0.75,
        "progress": 92,
        "event": "Review rows were serialized into the prototype persistence layer.",
    },
    {
        "code": "completed",
        "label": "Ready for curator review",
        "duration": 0.0,
        "progress": 100,
        "event": "The mapping job completed and the review workspace is now ready.",
    },
]

EXPORT_REQUIRED_FIELDS = ("PATIENT_ID", "SAMPLE_ID")

ONTOLOGY_LIBRARY = {
    "PATIENT_ID": {
        "id": "CBIO:ID_0001",
        "display": "Patient Identifier",
        "description": "Unique patient identifier for the study participant",
        "level": "patient",
        "datatype": "STRING",
        "priority": "1",
        "required": True,
        "domain": "Identifier",
        "group": "Core Identifiers",
        "keywords": ["patient", "patient id", "patient barcode", "subject", "participant", "case"],
    },
    "SAMPLE_ID": {
        "id": "CBIO:ID_0002",
        "display": "Sample Identifier",
        "description": "Unique sample identifier for the sequenced specimen",
        "level": "sample",
        "datatype": "STRING",
        "priority": "1",
        "required": True,
        "domain": "Identifier",
        "group": "Core Identifiers",
        "keywords": ["sample", "sample id", "sample barcode", "aliquot", "specimen"],
    },
    "AGE_AT_DIAGNOSIS": {
        "id": "CBIO:DEM_0001",
        "display": "Age at Diagnosis",
        "description": "Age at initial diagnosis in years",
        "level": "patient",
        "datatype": "NUMBER",
        "priority": "2",
        "required": False,
        "domain": "Diagnosis",
        "group": "Diagnosis Timing",
        "keywords": ["age", "age_dx", "diag age", "diagnosis age", "age at diagnosis"],
    },
    "AJCC_PATH_STAGE": {
        "id": "CBIO:STAGE_0001",
        "display": "Pathologic AJCC Stage",
        "description": "Pathologic AJCC summary stage",
        "level": "sample",
        "datatype": "STRING",
        "priority": "2",
        "required": False,
        "domain": "Staging",
        "group": "AJCC Summary Stage",
        "keywords": ["path stage", "stage", "stage desc", "ajcc stage", "pathologic stage"],
    },
    "AJCC_PATH_T_STAGE": {
        "id": "CBIO:STAGE_0002",
        "display": "Pathologic T Stage",
        "description": "Pathologic AJCC T stage",
        "level": "sample",
        "datatype": "STRING",
        "priority": "3",
        "required": False,
        "domain": "Staging",
        "group": "AJCC T Stage",
        "keywords": ["t stage", "t_stage", "tumor t", "path t", "pathologic t"],
    },
    "AJCC_PATH_N_STAGE": {
        "id": "CBIO:STAGE_0003",
        "display": "Pathologic N Stage",
        "description": "Pathologic AJCC N stage",
        "level": "sample",
        "datatype": "STRING",
        "priority": "3",
        "required": False,
        "domain": "Staging",
        "group": "AJCC N Stage",
        "keywords": ["n stage", "n_stage", "nodal stage", "path n", "pathologic n"],
    },
    "AJCC_PATH_M_STAGE": {
        "id": "CBIO:STAGE_0004",
        "display": "Pathologic M Stage",
        "description": "Pathologic AJCC M stage",
        "level": "sample",
        "datatype": "STRING",
        "priority": "3",
        "required": False,
        "domain": "Staging",
        "group": "AJCC M Stage",
        "keywords": ["m stage", "m_stage", "met stage", "path m", "pathologic m"],
    },
    "AJCC_CLIN_N_STAGE": {
        "id": "CBIO:STAGE_0005",
        "display": "Clinical N Stage",
        "description": "Clinical AJCC N stage",
        "level": "sample",
        "datatype": "STRING",
        "priority": "3",
        "required": False,
        "domain": "Staging",
        "group": "AJCC N Stage",
        "keywords": ["clin n", "clinical n", "cn", "ajcc clin n"],
    },
    "IHC_ER_STATUS": {
        "id": "CBIO:BIO_0001",
        "display": "ER Status",
        "description": "Estrogen receptor status by immunohistochemistry",
        "level": "sample",
        "datatype": "STRING",
        "priority": "2",
        "required": False,
        "domain": "Biomarker",
        "group": "Hormone Receptor Status",
        "keywords": ["er", "estrogen receptor", "er status", "ihc er"],
    },
    "IHC_PR_STATUS": {
        "id": "CBIO:BIO_0002",
        "display": "PR Status",
        "description": "Progesterone receptor status by immunohistochemistry",
        "level": "sample",
        "datatype": "STRING",
        "priority": "2",
        "required": False,
        "domain": "Biomarker",
        "group": "Hormone Receptor Status",
        "keywords": ["pr", "progesterone receptor", "pr status", "ihc pr"],
    },
    "IHC_HER2_STATUS": {
        "id": "CBIO:BIO_0003",
        "display": "HER2 IHC Status",
        "description": "HER2 status by immunohistochemistry",
        "level": "sample",
        "datatype": "STRING",
        "priority": "2",
        "required": False,
        "domain": "Biomarker",
        "group": "HER2 Status",
        "keywords": ["her2", "her2 ihc", "ihc her2", "her2 status"],
    },
    "HER2_FISH_STATUS": {
        "id": "CBIO:BIO_0004",
        "display": "HER2 FISH Status",
        "description": "HER2 amplification status by fluorescence in situ hybridization",
        "level": "sample",
        "datatype": "STRING",
        "priority": "2",
        "required": False,
        "domain": "Biomarker",
        "group": "HER2 Status",
        "keywords": ["fish", "her2 fish", "fish ratio", "amplification"],
    },
    "SEX": {
        "id": "CBIO:DEM_0002",
        "display": "Sex",
        "description": "Biological sex recorded for the patient",
        "level": "patient",
        "datatype": "STRING",
        "priority": "2",
        "required": False,
        "domain": "Demographics",
        "group": "Sex and Gender",
        "keywords": ["sex", "biological sex", "patient sex"],
    },
    "GENDER_IDENTITY": {
        "id": "CBIO:DEM_0003",
        "display": "Gender Identity",
        "description": "Self-reported gender identity",
        "level": "patient",
        "datatype": "STRING",
        "priority": "3",
        "required": False,
        "domain": "Demographics",
        "group": "Sex and Gender",
        "keywords": ["gender", "gender identity", "self reported gender"],
    },
    "RACE": {
        "id": "CBIO:DEM_0004",
        "display": "Race",
        "description": "Race category for the patient",
        "level": "patient",
        "datatype": "STRING",
        "priority": "3",
        "required": False,
        "domain": "Demographics",
        "group": "Race and Ethnicity",
        "keywords": ["race", "race_cat", "race category"],
    },
    "ETHNICITY": {
        "id": "CBIO:DEM_0005",
        "display": "Ethnicity",
        "description": "Ethnicity category for the patient",
        "level": "patient",
        "datatype": "STRING",
        "priority": "3",
        "required": False,
        "domain": "Demographics",
        "group": "Race and Ethnicity",
        "keywords": ["ethnicity", "ethnic", "ethnicity group"],
    },
    "TOBACCO_SMOKING_HISTORY": {
        "id": "CBIO:LIFE_0001",
        "display": "Smoking History",
        "description": "Tobacco smoking history category",
        "level": "patient",
        "datatype": "STRING",
        "priority": "3",
        "required": False,
        "domain": "Lifestyle",
        "group": "Lifestyle Factors",
        "keywords": ["smoking", "smoker", "tobacco", "pack years"],
    },
    "MENOPAUSAL_STATUS": {
        "id": "CBIO:LIFE_0002",
        "display": "Menopausal Status",
        "description": "Menopausal status category",
        "level": "patient",
        "datatype": "STRING",
        "priority": "3",
        "required": False,
        "domain": "Lifestyle",
        "group": "Lifestyle Factors",
        "keywords": ["menopausal", "menopause", "menopausal state"],
    },
    "OS_MONTHS": {
        "id": "CBIO:OUT_0001",
        "display": "Overall Survival Months",
        "description": "Overall survival time in months",
        "level": "patient",
        "datatype": "NUMBER",
        "priority": "2",
        "required": False,
        "domain": "Outcome",
        "group": "Overall Survival",
        "keywords": ["os months", "overall survival", "survival months", "time to death"],
    },
    "OS_STATUS": {
        "id": "CBIO:OUT_0002",
        "display": "Overall Survival Status",
        "description": "Overall survival status such as living or deceased",
        "level": "patient",
        "datatype": "STRING",
        "priority": "2",
        "required": False,
        "domain": "Outcome",
        "group": "Overall Survival",
        "keywords": ["os status", "vital status", "overall survival status", "status at followup"],
    },
    "DFS_STATUS": {
        "id": "CBIO:OUT_0003",
        "display": "Disease Free Survival Status",
        "description": "Disease-free survival status",
        "level": "patient",
        "datatype": "STRING",
        "priority": "2",
        "required": False,
        "domain": "Outcome",
        "group": "Disease Free Survival",
        "keywords": ["dfs", "disease free", "recurrence status", "disease free status"],
    },
    "PRIMARY_SITE": {
        "id": "CBIO:SITE_0001",
        "display": "Primary Site",
        "description": "Primary disease site",
        "level": "patient",
        "datatype": "STRING",
        "priority": "2",
        "required": False,
        "domain": "Site",
        "group": "Anatomical Site",
        "keywords": ["primary site", "anatomical site", "tumor site", "primary_site"],
    },
    "BIOPSY_SITE": {
        "id": "CBIO:SITE_0002",
        "display": "Biopsy Site",
        "description": "Biopsy or collection site",
        "level": "sample",
        "datatype": "STRING",
        "priority": "3",
        "required": False,
        "domain": "Site",
        "group": "Anatomical Site",
        "keywords": ["biopsy site", "collection site", "specimen site"],
    },
    "HISTOLOGY": {
        "id": "CBIO:PATH_0001",
        "display": "Histology",
        "description": "Histology or tumor type label",
        "level": "patient",
        "datatype": "STRING",
        "priority": "2",
        "required": False,
        "domain": "Pathology",
        "group": "Pathology Summary",
        "keywords": ["histology", "tumor type", "oncotree", "histology text"],
    },
    "TUMOR_GRADE": {
        "id": "CBIO:PATH_0002",
        "display": "Tumor Grade",
        "description": "Tumor grade or differentiation level",
        "level": "sample",
        "datatype": "STRING",
        "priority": "3",
        "required": False,
        "domain": "Pathology",
        "group": "Pathology Summary",
        "keywords": ["grade", "tumor grade", "grade value", "grade group"],
    },
    "TREATMENT_RESPONSE": {
        "id": "CBIO:THER_0001",
        "display": "Treatment Response",
        "description": "Best recorded treatment response",
        "level": "sample",
        "datatype": "STRING",
        "priority": "3",
        "required": False,
        "domain": "Response",
        "group": "Treatment Response",
        "keywords": ["response", "best response", "therapy response", "response_best"],
    },
}

ONTOLOGY_OPTIONS = list(ONTOLOGY_LIBRARY)
DOMAIN_OPTIONS = sorted({meta["domain"] for meta in ONTOLOGY_LIBRARY.values()})

DEFAULT_FILTER_STATE = {
    "search_text": "",
    "confidence_range": (0, 100),
    "review_states": list(REVIEW_STATES),
    "match_sources": list(MATCH_SOURCE_OPTIONS),
    "domains": list(DOMAIN_OPTIONS),
    "similarity_only": False,
    "unresolved_only": True,
    "resume_last_row": True,
}

SERVICE_BOUNDARY_NOTES = (
    "app.py remains a slim Streamlit entrypoint and does not mutate review rows directly.",
    "data_logic.py owns upload validation, delimiter detection, and preview generation from parsed input.",
    "metaharmonizer_adapter.py converts uploaded columns into AI review rows using deterministic mock scoring.",
    "progress_service.py simulates a FastAPI plus worker job timeline without hiding the mocked boundary.",
    "state_manager.py persists uploads, jobs, filters, and review state to local JSON plus Streamlit session state.",
    "review_service.py applies curator decisions, undo snapshots, queue ordering, and preview-first bulk flows.",
    "export_service.py blocks clean export by default and writes explicit warning exports through cbioportal_formatter.py.",
)

STATUS_BADGE_COLORS = {
    "Pending": {"text": "#8F4B10", "bg": "#FFF2DC", "border": "#F0D3A4"},
    "Approved": {"text": "#0D4C61", "bg": "#E5F2F9", "border": "#A6CADC"},
    "Rejected": {"text": "#9B1C32", "bg": "#FFE6EA", "border": "#EFB2BF"},
}

REVIEW_STATE_COLORS = {
    "Needs Review": {"text": "#8F4B10", "bg": "#FFF2DC", "border": "#F0D3A4"},
    "Rejected": {"text": "#9B1C32", "bg": "#FFE6EA", "border": "#EFB2BF"},
    "Auto-approved": {"text": "#135B41", "bg": "#E6F6EF", "border": "#A8D9BF"},
    "Approved": {"text": "#0D4C61", "bg": "#E5F2F9", "border": "#A6CADC"},
    "Overridden": {"text": "#5B3D0A", "bg": "#F8EDD8", "border": "#DEC48D"},
}

STYLE_BLOCK = """
<style>
.stApp {
    background:
        radial-gradient(circle at top left, rgba(13, 73, 95, 0.18), transparent 30%),
        radial-gradient(circle at top right, rgba(176, 83, 33, 0.12), transparent 25%),
        linear-gradient(180deg, #f6f4ef 0%, #eef3f5 52%, #e5edf0 100%);
    color: #19323c;
    font-family: "Trebuchet MS", "Segoe UI", sans-serif;
}
.block-container {
    max-width: 1520px;
    padding-top: 1.1rem;
    padding-bottom: 2rem;
}
h1, h2, h3 {
    font-family: Georgia, "Times New Roman", serif;
    letter-spacing: 0.01em;
}
.mh-hero {
    border-radius: 24px;
    padding: 1.35rem 1.5rem 1.1rem;
    color: #f8fbfc;
    background: linear-gradient(135deg, #153b4a 0%, #266a6f 48%, #b05b22 100%);
    box-shadow: 0 18px 40px rgba(21, 59, 74, 0.18);
    border: 1px solid rgba(255, 255, 255, 0.16);
    margin-bottom: 1rem;
}
.mh-hero h1 {
    margin: 0.15rem 0 0;
    font-size: 2rem;
}
.mh-hero p {
    margin: 0.55rem 0 0;
    max-width: 74rem;
    line-height: 1.45;
    opacity: 0.96;
}
.mh-eyebrow {
    text-transform: uppercase;
    letter-spacing: 0.09em;
    font-size: 0.76rem;
    opacity: 0.8;
}
.mh-chip-row {
    margin-top: 0.9rem;
}
.mh-chip {
    display: inline-block;
    padding: 0.28rem 0.62rem;
    border-radius: 999px;
    margin: 0 0.35rem 0.35rem 0;
    background: rgba(255, 255, 255, 0.14);
    border: 1px solid rgba(255, 255, 255, 0.18);
    font-size: 0.82rem;
}
.mh-card {
    background: rgba(255, 255, 255, 0.84);
    border: 1px solid rgba(21, 59, 74, 0.08);
    border-radius: 18px;
    padding: 0.9rem 1rem;
    box-shadow: 0 10px 22px rgba(21, 59, 74, 0.06);
    min-height: 110px;
}
.mh-card-label {
    color: #5d7179;
    font-size: 0.78rem;
    text-transform: uppercase;
    letter-spacing: 0.07em;
}
.mh-card-value {
    font-size: 1.48rem;
    color: #153b4a;
    font-weight: 700;
    margin-top: 0.12rem;
}
.mh-card-subtext {
    color: #556971;
    font-size: 0.88rem;
    margin-top: 0.28rem;
    line-height: 1.35;
}
.mh-section {
    background: rgba(255, 255, 255, 0.84);
    border: 1px solid rgba(21, 59, 74, 0.08);
    border-radius: 18px;
    padding: 1rem;
    box-shadow: 0 10px 24px rgba(21, 59, 74, 0.06);
}
.mh-section-title {
    color: #153b4a;
    font-size: 0.85rem;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin-bottom: 0.45rem;
}
.mh-state-pill {
    display: inline-block;
    border-radius: 999px;
    padding: 0.24rem 0.62rem;
    font-size: 0.8rem;
    font-weight: 700;
    margin-right: 0.25rem;
    margin-bottom: 0.25rem;
    border: 1px solid transparent;
}
.mh-callout {
    border-radius: 16px;
    padding: 0.8rem 0.9rem;
    background: rgba(255, 255, 255, 0.78);
    border: 1px solid rgba(21, 59, 74, 0.08);
    box-shadow: 0 8px 18px rgba(21, 59, 74, 0.05);
}
.mh-row {
    background: rgba(255, 255, 255, 0.82);
    border: 1px solid rgba(21, 59, 74, 0.08);
    border-radius: 16px;
    padding: 0.7rem 0.8rem 0.55rem;
    margin-bottom: 0.6rem;
    box-shadow: 0 8px 16px rgba(21, 59, 74, 0.05);
}
.mh-row-active {
    border-color: rgba(38, 106, 111, 0.45);
    box-shadow: 0 12px 22px rgba(38, 106, 111, 0.12);
}
.mh-row-label {
    color: #61757d;
    font-size: 0.72rem;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin-bottom: 0.18rem;
}
.mh-row-value {
    color: #19323c;
    font-size: 0.94rem;
    line-height: 1.35;
}
.mh-row-value code {
    color: #153b4a;
    font-size: 0.88rem;
}
.mh-shortcuts {
    padding: 0.55rem 0.7rem;
    border-radius: 14px;
    border: 1px dashed rgba(21, 59, 74, 0.18);
    background: rgba(255, 255, 255, 0.65);
    color: #3d545d;
    font-size: 0.86rem;
    margin-bottom: 0.65rem;
}
.mh-key {
    display: inline-block;
    min-width: 1.7rem;
    text-align: center;
    padding: 0.1rem 0.35rem;
    margin: 0 0.18rem;
    border-radius: 7px;
    border: 1px solid rgba(21, 59, 74, 0.16);
    background: rgba(255, 255, 255, 0.92);
    font-family: "Courier New", monospace;
    font-size: 0.8rem;
    font-weight: 700;
    color: #153b4a;
}
.mh-history-item {
    padding-left: 0.8rem;
    border-left: 3px solid #266a6f;
    margin-bottom: 0.8rem;
}
.mh-history-meta {
    color: #61757d;
    font-size: 0.8rem;
}
.mh-history-text {
    color: #19323c;
    font-size: 0.92rem;
    margin-top: 0.12rem;
}
.mh-timeline-item {
    padding: 0.7rem 0.8rem;
    border-radius: 14px;
    border: 1px solid rgba(21, 59, 74, 0.08);
    background: rgba(255, 255, 255, 0.82);
    min-height: 92px;
}
.mh-timeline-label {
    font-size: 0.76rem;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #60727a;
}
.mh-timeline-state {
    font-size: 0.82rem;
    font-weight: 700;
    margin-top: 0.3rem;
    color: #153b4a;
}
</style>
"""
