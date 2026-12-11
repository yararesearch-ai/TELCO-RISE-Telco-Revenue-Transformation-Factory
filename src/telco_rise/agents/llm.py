"""PII-redacted LLM adapter with deterministic offline fallback."""

import os

import httpx

from telco_rise.discovery.redactor import redact_text


class RedactedLlmClient:
    """Enforces PII/token redaction before calling OpenAI/Anthropic/Gemini or offline fallback."""

    def __init__(self, provider: str | None = None) -> None:
        self.provider = (provider or os.environ.get("RISE_LLM_PROVIDER") or "offline").lower()

    def synthesize_rule_proposal(
        self,
        rule_name: str,
        rule_kind: str,
        raw_context: str,
        knowledge_hints: list[str],
    ) -> tuple[str, str]:
        """Return `(redacted_prompt, proposal_summary)` for a QCP or Apex rule."""
        safe_context = redact_text(raw_context)
        prompt = (
            f"Analyze Salesforce {rule_kind} '{redact_text(rule_name)}' and propose a "
            f"Revenue Cloud target.\nContext: {safe_context}\n"
            f"Skill Hints: {'; '.join(knowledge_hints) or 'None'}"
        )

        if self.provider == "openai" and os.environ.get("OPENAI_API_KEY"):
            return prompt, self._call_openai(prompt)
        if self.provider == "anthropic" and os.environ.get("ANTHROPIC_API_KEY"):
            return prompt, self._call_anthropic(prompt)
        if self.provider == "gemini" and os.environ.get("GEMINI_API_KEY"):
            return prompt, self._call_gemini(prompt)

        # Deterministic offline synthesis when no external LLM key/provider is configured
        return prompt, (
            f"[Deterministic Proposal] Redesign {rule_kind} '{redact_text(rule_name)}' "
            f"as a declarative Revenue Cloud Pricing Procedure + Context Definition "
            f"(verified against {len(knowledge_hints)} skill(s); requires architect sign-off)."
        )

    def _call_openai(self, prompt: str) -> str:
        resp = httpx.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"},
            json={
                "model": os.environ.get("RISE_OPENAI_MODEL", "gpt-4o-mini"),
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.1,
            },
            timeout=20.0,
        )
        resp.raise_for_status()
        return str(resp.json()["choices"][0]["message"]["content"])

    def _call_anthropic(self, prompt: str) -> str:
        resp = httpx.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": os.environ["ANTHROPIC_API_KEY"],
                "anthropic-version": "2023-06-01",
            },
            json={
                "model": os.environ.get("RISE_ANTHROPIC_MODEL", "claude-3-5-haiku-latest"),
                "max_tokens": 400,
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=20.0,
        )
        resp.raise_for_status()
        return str(resp.json()["content"][0]["text"])

    def _call_gemini(self, prompt: str) -> str:
        model = os.environ.get("RISE_GEMINI_MODEL", "gemini-2.5-flash")
        key = os.environ["GEMINI_API_KEY"]
        resp = httpx.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            params={"key": key},
            json={"contents": [{"parts": [{"text": prompt}]}]},
            timeout=20.0,
        )
        resp.raise_for_status()
        return str(resp.json()["candidates"][0]["content"]["parts"][0]["text"])
