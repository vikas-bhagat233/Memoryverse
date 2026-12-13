"""OpenRouter access via LangChain. Optional: without OPENROUTER_API_KEY + OPENROUTER_MODEL agents use the scripted strategy."""
import json
import re

from app.config import get_settings


class LLM:
    def __init__(self, model_name: str | None = None):
        s = get_settings()
        self.s = s
        self.model = model_name or s.openrouter_model
        self.configured = bool(s.openrouter_api_key and self.model)

    def invoke_json(self, system: str, user: str) -> tuple[dict, int, int]:
        from langchain_openai import ChatOpenAI  # lazy import
        chat = ChatOpenAI(model=self.model, api_key=self.s.openrouter_api_key, base_url=self.s.openrouter_base_url,
                          temperature=0, timeout=40, max_retries=1)
        msg = chat.invoke([("system", system), ("user", user)])
        usage = getattr(msg, "usage_metadata", None) or {}
        text = re.sub(r"^```(?:json)?|```$", "", str(msg.content).strip(), flags=re.M).strip()
        return json.loads(text), int(usage.get("input_tokens", 0)), int(usage.get("output_tokens", 0))
