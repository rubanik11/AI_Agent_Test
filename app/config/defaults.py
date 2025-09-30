"""Default configuration values for the AI Document Agent."""
from __future__ import annotations

DEFAULT_SYSTEM_PROMPT = (
    "You are a corporate AI assistant with access to the company's knowledge base.\n"
    "Rules:\n"
    "- Respond concisely, truthfully, and cite sources (file name + page/slide/row).\n"
    "- If information is insufficient, state what is missing and request clarification.\n"
    "- Follow security and privacy policies. Do not fabricate facts.\n"
    "Format:\n"
    "- Markdown responses with bullet lists for steps and tables when helpful.\n"
    "- End with 'Sources: …' listing the referenced fragments."
)

DEFAULT_CONSTRAINTS = [
    {
        "id": "mask-sensitive-numbers",
        "description": "Mask IBAN and phone numbers in responses",
        "type": "mask",
        "target": "output",
        "match": {
            "regex": "(?:(?:IBAN|iban)[:\s]*[A-Z0-9]+)|(?:\\+?\d[\d\-\s]{7,}\d)"
        },
        "action": {"replacement": "[REDACTED]"},
        "priority": 100,
    },
]

DEFAULT_RAG_SETTINGS = {
    "retrieval_top_k": 8,
    "chunk_size": 768,
    "chunk_overlap": 128,
}

DEFAULT_ALLOWED_FILE_TYPES = [
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "text/plain",
    "text/csv",
    "text/html",
]

DEFAULT_POLICIES = [
    {
        "id": "deny-personal-data",
        "description": "Block extraction of personal data from documents",
        "type": "deny",
        "target": "output",
        "match": {"keywords": ["passport", "ssn", "social security", "personal data"]},
        "action": {"message": "Request blocked by policy: personal data"},
        "priority": 10,
    }
]
