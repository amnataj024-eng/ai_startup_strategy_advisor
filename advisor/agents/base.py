"""Base class shared by all agents: AI call with schema-guided JSON, validation, merge, demo fallback."""
import json
import time

from pydantic import BaseModel

from ..models import AdvisorState

CONTEXT_KEYS = ["idea", "market", "competitors", "business_model", "financial", "risk", "growth"]


def _empty(v) -> bool:
    if v is None or v == "" or v == [] or v == {}:
        return True
    if isinstance(v, bool):
        return False
    if isinstance(v, (int, float)):
        return v == 0
    if isinstance(v, BaseModel):
        return all(_empty(getattr(v, f)) for f in type(v).model_fields)
    return False


def merge_with_demo(out: BaseModel, base: BaseModel) -> BaseModel:
    """Fill any empty field of the LLM output with the rule-based value, so results are always complete."""
    data = {}
    for name in type(out).model_fields:
        v = getattr(out, name)
        data[name] = getattr(base, name) if _empty(v) else v
    return type(out).model_validate(data)


class BaseAgent:
    key = ""
    title = ""
    role = ""
    task = ""
    output_model = BaseModel
    schema_model = None  # model used for the JSON schema in the prompt (defaults to output_model)

    def __init__(self, llm=None):
        self.llm = llm

    # ----- prompts ------------------------------------------------------------------
    def system(self) -> str:
        return (
            f"You are the {self.title} in a multi-agent startup advisory system. {self.role}\n"
            "Rules: respond with ONE valid JSON object only (no markdown, no commentary). "
            "Never invent statistics, sources, or company facts; label every estimate as an assumption. "
            "Be specific, practical and concise."
        )

    def context(self, state: AdvisorState) -> str:
        parts = [f"STARTUP INPUT:\n{state.startup.model_dump_json()}"]
        for k in CONTEXT_KEYS:
            v = getattr(state, k, None)
            if v is not None and k != self.key:
                parts.append(f"{k.upper()} (from earlier agent):\n{v.model_dump_json()[:2500]}")
        return "\n\n".join(parts)

    def build_prompt(self, state: AdvisorState) -> str:
        schema = json.dumps((self.schema_model or self.output_model).model_json_schema())
        return f"{self.context(state)}\n\nTASK:\n{self.task}\n\nReturn a JSON object matching this JSON schema:\n{schema}"

    # ----- to be implemented by agents ------------------------------------------------
    def demo(self, state: AdvisorState) -> BaseModel:  # pragma: no cover - abstract
        raise NotImplementedError

    def parse_llm(self, data: dict, base: BaseModel, state: AdvisorState) -> BaseModel:
        return merge_with_demo(self.output_model.model_validate(data), base)

    def postprocess(self, out: BaseModel, state: AdvisorState) -> BaseModel:
        return out

    # ----- execution -----------------------------------------------------------------
    def run(self, state: AdvisorState) -> dict:
        t0 = time.perf_counter()
        base = self.demo(state)
        out, mode, errors = base, "demo", []
        if state.mode == "ai" and self.llm is not None and getattr(self.llm, "available", False):
            try:
                data = self.llm.complete_json(self.system(), self.build_prompt(state), agent=self.key)
                out, mode = self.parse_llm(data, base, state), "ai"
            except Exception as exc:
                out = base
                errors.append(f"{self.title}: AI call failed ({type(exc).__name__}: {exc}). Used rule-based fallback.")
        out = self.postprocess(out, state)
        log = f"{self.title} completed [{mode}] in {time.perf_counter() - t0:.2f}s"
        return {self.key: out, "log": [log], "errors": errors}
