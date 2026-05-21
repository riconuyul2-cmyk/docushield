"""Multi-Agent Legal Contract Review Pipeline.

This is the core engine that orchestrates multiple AI agents to perform
comprehensive legal contract reviews. Each agent specializes in a different
aspect of contract analysis, consuming significant API tokens per run.

Pipeline stages:
1. Preprocessing — parse, chunk, and prepare contract text
2. Clause Extraction — agent identifies all clauses, parties, definitions
3. Risk Scoring — agent scores each clause for risk (0-10)
4. Jurisdiction Check — agent reviews governing law, dispute resolution
5. Redline Synthesis — agent compiles findings into professional redline
"""

import asyncio
import hashlib
import time
import uuid
from typing import Optional

from app.services.mimo_client import MiMoClient
from app.core.token_tracker import TokenTracker


class ReviewPipeline:
    """Orchestrates multi-agent legal contract review."""

    AGENTS = [
        {"id": "clause_extract", "role": "clause_extractor", "priority": 1},
        {"id": "risk_score", "role": "risk_scorer", "priority": 2},
        {"id": "juris_check", "role": "jurisdiction_checker", "priority": 2},
        {"id": "redline_gen", "role": "redline_writer", "priority": 3},
    ]

    def __init__(self, mimo_client: MiMoClient, token_tracker: TokenTracker):
        self.client = mimo_client
        self.tracker = token_tracker

    def _chunk_text(self, text: str, chunk_size: int = 300, overlap: int = 30) -> list[str]:
        """Split text into overlapping chunks for analysis."""
        lines = text.split("\n")
        chunks = []
        i = 0
        while i < len(lines):
            end = min(i + chunk_size, len(lines))
            chunk = "\n".join(lines[i:end])
            if chunk.strip():
                chunks.append(chunk)
            i += chunk_size - overlap
        return chunks

    def _estimate_complexity(self, text: str) -> dict:
        """Estimate contract complexity for resource allocation."""
        lines = text.split("\n")
        loc = len([l for l in lines if l.strip()])
        sections = text.lower().count("section ") + text.lower().count("article ")
        defined_terms = text.count('"') // 2
        cross_refs = text.lower().count("pursuant to") + text.lower().count("subject to")
        liabilities = text.lower().count("liab") + text.lower().count("indemnif")
        terminations = text.lower().count("terminat")
        has_arbitration = "arbitration" in text.lower()
        has_choice_of_law = "governing law" in text.lower() or "governed by" in text.lower()

        complexity_score = (
            (sections / 10) +
            (defined_terms / 50) +
            (cross_refs / 20) +
            (liabilities / 5) +
            (terminations / 5) +
            (3 if has_arbitration else 0) +
            (2 if has_choice_of_law else 0)
        )

        return {
            "lines_of_text": loc,
            "sections": sections,
            "defined_terms": defined_terms,
            "cross_references": cross_refs,
            "liability_mentions": liabilities,
            "termination_mentions": terminations,
            "has_arbitration_clause": has_arbitration,
            "has_choice_of_law": has_choice_of_law,
            "complexity_score": round(complexity_score, 2),
            "tier": "high" if complexity_score > 15 else "medium" if complexity_score > 7 else "low",
        }

    async def _run_agent(
        self,
        agent: dict,
        text: str,
        context: str,
        review_id: str,
    ) -> dict:
        """Run a single agent on the contract text."""
        result = await self.client.review_clause(
            text=text,
            agent_role=agent["role"],
            context=context,
        )

        if result.get("tokens"):
            self.tracker.record_usage(
                tokens=result["tokens"]["total"],
                agent=agent["id"],
                review_id=review_id,
            )

        return {
            "agent_id": agent["id"],
            "role": agent["role"],
            "priority": agent["priority"],
            "findings": result.get("content", ""),
            "tokens": result.get("tokens", {}),
            "elapsed_seconds": result.get("elapsed_seconds", 0),
            "error": result.get("error"),
        }

    async def review(self, text: str, contract_name: str = "Untitled") -> dict:
        """Execute the full multi-agent review pipeline."""
        review_id = str(uuid.uuid4())[:8]
        start = time.time()

        complexity = self._estimate_complexity(text)
        chunks = self._chunk_text(text)

        # Phase 1: Run priority-1 agents on each chunk
        clause_tasks = []
        for chunk in chunks:
            for agent in self.AGENTS:
                if agent["priority"] == 1:
                    clause_tasks.append(
                        self._run_agent(agent, chunk, f"Contract: {contract_name}", review_id)
                    )
        phase1 = await asyncio.gather(*clause_tasks, return_exceptions=True)

        # Phase 2: Run priority-2 agents (risk + jurisdiction) on full text + phase1 context
        phase1_context = "\n".join(
            r.get("findings", "")[:500] for r in phase1 if isinstance(r, dict)
        )
        phase2_tasks = []
        for agent in self.AGENTS:
            if agent["priority"] == 2:
                phase2_tasks.append(
                    self._run_agent(agent, text[:8000], phase1_context[:2000], review_id)
                )
        phase2 = await asyncio.gather(*phase2_tasks, return_exceptions=True)

        # Phase 3: Synthesis (redline writer with all prior findings)
        phase2_context = "\n".join(
            r.get("findings", "")[:1000] for r in phase2 if isinstance(r, dict)
        )
        synthesis_agent = next(a for a in self.AGENTS if a["priority"] == 3)
        synthesis = await self._run_agent(
            synthesis_agent,
            text[:6000],
            f"PHASE 1 FINDINGS:\n{phase1_context[:1500]}\n\nPHASE 2 FINDINGS:\n{phase2_context}",
            review_id,
        )

        self.tracker.record_review()

        total_tokens = sum(
            r.get("tokens", {}).get("total", 0)
            for r in (phase1 + phase2 + [synthesis])
            if isinstance(r, dict)
        )

        return {
            "review_id": review_id,
            "contract_name": contract_name,
            "complexity": complexity,
            "chunks_analyzed": len(chunks),
            "agents_run": len(self.AGENTS),
            "phase1_results": [r for r in phase1 if isinstance(r, dict)],
            "phase2_results": [r for r in phase2 if isinstance(r, dict)],
            "redline": synthesis,
            "total_tokens": total_tokens,
            "elapsed_seconds": round(time.time() - start, 2),
            "fingerprint": hashlib.sha256(text.encode()).hexdigest()[:16],
        }
