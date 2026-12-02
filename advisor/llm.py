"""Thin Groq wrapper that always returns parsed JSON. Safe to construct without an API key."""
import json
import re
import time

from . import config


def extract_json(text: str) -> dict:
    """Parse a JSON object from model output (tolerates code fences / surrounding text)."""
    text = (text or "").strip()
    if not text:
        raise ValueError("Empty LLM response")
    candidates = [text]
    fenced = re.sub(r"^```(?:json)?|```$", "", text, flags=re.MULTILINE).strip()
    candidates.append(fenced)
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end > start:
        candidates.append(text[start:end + 1])
    for cand in candidates:
        try:
            data = json.loads(cand)
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict):
            return data
    raise ValueError("LLM response did not contain a valid JSON object")


class LLMClient:
    """Groq chat client. `available` is False when no API key is configured (-> DEMO mode)."""

    def __init__(self, api_key=None, model=None, timeout: float = 60.0):
        self.api_key = config.clean_key(api_key if api_key is not None else config.get_api_key())
        self.model = model or config.DEFAULT_MODEL
        self.timeout = timeout
        self.backoff = 1.0
        self._client = None

    @property
    def available(self) -> bool:
        return bool(self.api_key)

    def _get_client(self):
        if self._client is None:
            from groq import Groq  # imported lazily so demo mode never needs the SDK

            self._client = Groq(api_key=self.api_key, timeout=self.timeout)
        return self._client

    def complete_json(self, system: str, user: str, agent: str = "", temperature: float = 0.3,
                      max_tokens: int = 3500, retries: int = 2) -> dict:
        if not self.available:
            raise RuntimeError("No Groq API key configured")
        last_exc = None
        for attempt in range(retries + 1):
            try:
                resp = self._get_client().chat.completions.create(
                    model=self.model,
                    messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                    temperature=temperature,
                    max_tokens=max_tokens,
                    response_format={"type": "json_object"},
                )
                return extract_json(resp.choices[0].message.content)
            except Exception as exc:  # network, rate-limit, bad JSON ... retry then give up
                last_exc = exc
                if attempt < retries and self.backoff:
                    time.sleep(self.backoff * (attempt + 1))
        raise RuntimeError(f"Groq request failed after {retries + 1} attempts: {last_exc}")

    def test_connection(self) -> tuple[bool, str]:
        try:
            self.complete_json("Reply with JSON only.", 'Return {"ok": true}', retries=0)
            return True, "Connection successful"
        except Exception as exc:
            return False, str(exc)
