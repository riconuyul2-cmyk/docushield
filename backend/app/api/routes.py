"""API Routes — Contract review, batch processing, and stats."""

import asyncio
import time
from typing import Optional

from fastapi import APIRouter, HTTPException, UploadFile, File, Form, Request
from pydantic import BaseModel

from app.services.review_pipeline import ReviewPipeline
from app.services.mimo_client import MiMoClient
from app.core.token_tracker import TokenTracker
from app.utils.contract_validator import validate_contract, extract_contract_title

router = APIRouter()


class ReviewRequest(BaseModel):
    text: str
    contract_name: Optional[str] = None
    jurisdiction_hint: Optional[str] = "US"


class BatchReviewRequest(BaseModel):
    contracts: list[ReviewRequest]
    parallel: bool = True
    max_concurrent: int = 3


class ChatRequest(BaseModel):
    message: str
    context: Optional[str] = None


def _get_pipeline(request: Request) -> ReviewPipeline:
    mimo: MiMoClient = request.app.state.mimo_client
    tracker: TokenTracker = request.app.state.token_tracker
    return ReviewPipeline(mimo, tracker)


@router.post("/review")
async def review_contract(req: ReviewRequest, request: Request):
    """Review a single contract with multi-agent pipeline."""
    if not req.text.strip():
        raise HTTPException(400, "Contract text is empty")

    validation = validate_contract(req.text)
    if not validation["valid"]:
        raise HTTPException(400, f"Invalid contract text: {validation['error']}")

    contract_name = req.contract_name or extract_contract_title(req.text)
    pipeline = _get_pipeline(request)

    result = await pipeline.review(req.text, contract_name)
    return result


@router.post("/batch-review")
async def batch_review(req: BatchReviewRequest, request: Request):
    """Review multiple contracts in batch for high-throughput legal ops."""
    if len(req.contracts) > 10:
        raise HTTPException(400, "Maximum 10 contracts per batch")

    pipeline = _get_pipeline(request)

    if req.parallel:
        semaphore = asyncio.Semaphore(req.max_concurrent)

        async def limited_review(contract):
            async with semaphore:
                name = contract.contract_name or extract_contract_title(contract.text)
                return await pipeline.review(contract.text, name)

        tasks = [limited_review(c) for c in req.contracts]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        return {
            "batch_id": str(int(time.time())),
            "total_contracts": len(req.contracts),
            "completed": len([r for r in results if not isinstance(r, Exception)]),
            "results": [r if not isinstance(r, Exception) else {"error": str(r)} for r in results],
        }
    else:
        results = []
        for contract in req.contracts:
            name = contract.contract_name or extract_contract_title(contract.text)
            results.append(await pipeline.review(contract.text, name))
        return {
            "batch_id": str(int(time.time())),
            "total_contracts": len(req.contracts),
            "completed": len(results),
            "results": results,
        }


@router.post("/upload")
async def upload_contract(file: UploadFile = File(...), request: Request = None):
    """Upload a .txt or .md contract file for review."""
    if not file.filename.lower().endswith((".txt", ".md", ".docx")):
        raise HTTPException(400, "Only .txt, .md, or .docx files supported")

    content = await file.read()
    if len(content) > 800 * 1024:
        raise HTTPException(400, "File too large (max 800KB)")

    text = content.decode("utf-8", errors="replace")
    pipeline = _get_pipeline(request)
    contract_name = extract_contract_title(text) or file.filename.rsplit(".", 1)[0]

    result = await pipeline.review(text, contract_name)
    return result


@router.post("/chat")
async def legal_chat(req: ChatRequest, request: Request):
    """Interactive legal Q&A with optional contract context."""
    mimo: MiMoClient = request.app.state.mimo_client
    tracker: TokenTracker = request.app.state.token_tracker

    system = (
        "You are a senior legal AI assistant specializing in contract law. "
        "Provide clear, plain-language guidance. When unsure, recommend "
        "consulting a licensed attorney. Cite specific clauses when context provided."
    )
    user_msg = req.message
    if req.context:
        user_msg = f"Contract context:\n{req.context[:4000]}\n\nQuestion: {req.message}"

    result = await mimo.chat(
        messages=[{"role": "user", "content": user_msg}],
        system=system,
        temperature=0.4,
    )

    if result.get("tokens"):
        tracker.record_usage(
            tokens=result["tokens"]["total"],
            agent="legal_chat",
        )

    return result


@router.get("/stats")
async def get_stats(request: Request):
    """Get current token usage statistics."""
    tracker: TokenTracker = request.app.state.token_tracker
    return tracker.get_stats()


@router.get("/stats/history")
async def get_history(request: Request, limit: int = 50):
    """Get recent API call history."""
    tracker: TokenTracker = request.app.state.token_tracker
    return {"history": tracker.get_history(limit)}


@router.get("/stats/trend")
async def get_trend(request: Request, days: int = 7):
    """Get daily token usage trend."""
    tracker: TokenTracker = request.app.state.token_tracker
    return {"trend": tracker.get_daily_trend(days)}


@router.get("/health")
async def health_check(request: Request):
    """Health check endpoint."""
    tracker: TokenTracker = request.app.state.token_tracker
    return {
        "status": "healthy",
        "uptime_seconds": tracker.get_stats()["uptime_seconds"],
    }
