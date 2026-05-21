"""MiMo API Client — OpenAI-compatible interface for Xiaomi MiMo models."""

import asyncio
import time
from typing import Optional
from openai import AsyncOpenAI


class MiMoClient:
    """Async client for Xiaomi MiMo API (OpenAI-compatible)."""

    def __init__(self, api_key: str, base_url: str, model: str):
        self.model = model
        self.client = AsyncOpenAI(
            api_key=api_key or "demo-key",
            base_url=base_url,
            timeout=120.0,
            max_retries=3,
        )

    async def chat(
        self,
        messages: list[dict],
        temperature: float = 0.3,
        max_tokens: int = 4096,
        system: Optional[str] = None,
    ) -> dict:
        """Single chat completion with token tracking."""
        if system:
            messages = [{"role": "system", "content": system}] + messages

        start = time.time()
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            elapsed = time.time() - start

            usage = response.usage
            return {
                "content": response.choices[0].message.content,
                "tokens": {
                    "prompt": usage.prompt_tokens if usage else 0,
                    "completion": usage.completion_tokens if usage else 0,
                    "total": usage.total_tokens if usage else 0,
                },
                "elapsed_seconds": round(elapsed, 2),
                "model": self.model,
            }
        except Exception as e:
            return {
                "content": None,
                "error": str(e),
                "tokens": {"prompt": 0, "completion": 0, "total": 0},
                "elapsed_seconds": round(time.time() - start, 2),
                "model": self.model,
            }

    async def review_clause(
        self,
        text: str,
        agent_role: str,
        context: str = "",
        temperature: float = 0.2,
    ) -> dict:
        """Review a contract clause with a specific agent role."""
        prompts = {
            "clause_extractor": (
                "You are a legal clause extraction specialist. Parse the following contract text "
                "and identify: (1) all numbered clauses and their headings, (2) defined terms, "
                "(3) parties and their roles, (4) effective dates and term durations. "
                "Output structured JSON with these fields."
            ),
            "risk_scorer": (
                "You are a contract risk analyst. Review the following clause(s) and score "
                "risk on a 0-10 scale. Focus on: liability caps, indemnity scope, termination "
                "triggers, exclusivity provisions, IP ownership, and assignment rights. "
                "Provide rationale for each score."
            ),
            "jurisdiction_checker": (
                "You are a legal jurisdiction expert. Analyze the following contract for: "
                "(1) governing law clause, (2) dispute resolution mechanism (arbitration vs "
                "litigation), (3) venue selection, (4) cross-border enforceability concerns, "
                "(5) regulatory conflicts. Flag any inconsistencies or unenforceable provisions."
            ),
            "redline_writer": (
                "You are a senior contracts attorney drafting a redline. Based on the prior "
                "agents' findings, produce: (1) a plain-language executive summary, (2) "
                "specific redline suggestions with severity (Critical/High/Medium/Low), "
                "(3) recommended counter-language for each problematic clause."
            ),
        }

        system = prompts.get(agent_role, "You are a legal contract review assistant.")
        messages = [{"role": "user", "content": f"Context: {context}\n\nClause text:\n{text}"}]

        return await self.chat(messages, temperature=temperature, max_tokens=4096, system=system)
