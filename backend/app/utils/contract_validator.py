"""Legal contract validation utilities."""

import re


def validate_contract(text: str) -> dict:
    """Basic validation of contract text."""
    text = text.strip()

    if not text:
        return {"valid": False, "error": "Empty contract text"}

    if len(text) < 200:
        return {"valid": False, "error": "Text too short to be a valid contract (min 200 chars)"}

    # Look for typical contract markers
    has_parties = bool(re.search(r"\b(party|parties|between|hereinafter)\b", text, re.IGNORECASE))
    has_clauses = bool(re.search(r"\b(section|article|clause|whereas)\b", text, re.IGNORECASE))

    if not (has_parties or has_clauses):
        return {"valid": False, "error": "No contract markers found (parties, sections, clauses)"}

    return {"valid": True, "error": None}


def extract_contract_title(text: str) -> str:
    """Extract the contract title from text."""
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    if not lines:
        return "UntitledContract"

    # First line that looks like a title (uppercase or title case, < 100 chars)
    for line in lines[:10]:
        if 5 < len(line) < 100 and (line.isupper() or line.istitle()):
            return line

    return lines[0][:80]


def estimate_token_usage(text: str) -> dict:
    """Estimate how many tokens a review will consume."""
    lines = text.split("\n")
    loc = len([l for l in lines if l.strip()])

    # ~1 token per 4 chars of legal text (denser than code)
    text_tokens = len(text) // 4
    agent_overhead = 2500
    redline_overhead = 2000

    # 3 review agents + 1 redline agent
    estimated_total = (text_tokens + agent_overhead) * 3 + (text_tokens * 2 + redline_overhead)

    return {
        "lines_of_text": loc,
        "estimated_text_tokens": text_tokens,
        "estimated_total_tokens": estimated_total,
        "agents_required": 4,
        "estimated_cost_usd": round(estimated_total * 0.000002, 4),
    }
