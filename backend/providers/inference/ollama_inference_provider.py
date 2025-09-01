from typing import Optional, Any, List, Dict
from ollama import Client, ResponseError
from backend.providers.inference.base_inference_provider import BaseInferenceProvider


class OllamaInferenceProvider(BaseInferenceProvider):
    def __init__(self, base_url: str, timeout_seconds: int = 60, system_prompt: Optional[str] = None):
        super().__init__(self.__class__.__name__)
        if not base_url:
            raise ValueError("base_url is required")
        self.client = Client(host=base_url.rstrip("/"))
        self.timeout_seconds = timeout_seconds
        self.system_prompt = system_prompt and system_prompt.strip()
        self.logger.info("OllamaInferenceProvider ready host=%s", base_url)

    def _build_messages(self, query: str, context: Optional[List[dict]]) -> List[Dict[str, str]]:
        messages: List[Dict[str, str]] = []
        if self.system_prompt:
            messages.append({"role": "system", "content": self.system_prompt})
        user_parts: List[str] = []
        if context:
            user_parts.append("Context:\n" + "\n".join([str(c) for c in context]))
        user_parts.append("Question:\n" + query.strip())
        user_content = "\n\n".join(user_parts)
        messages.append({"role": "user", "content": user_content})
        return messages

    def _extract_text(self, resp: Any) -> str:
        if resp is None:
            return ""
        try:
            if isinstance(resp, dict):
                msg = resp.get("message")
                if isinstance(msg, dict) and msg.get("content"):
                    return str(msg["content"])
                for k in ("response", "text", "output", "generated_text"):
                    if k in resp and resp[k]:
                        return str(resp[k])
                if "generated" in resp and isinstance(resp["generated"], list) and resp["generated"]:
                    first = resp["generated"][0]
                    if isinstance(first, dict) and "text" in first:
                        return str(first["text"])
            if hasattr(resp, "message"):
                message = getattr(resp, "message")
                if isinstance(message, dict) and message.get("content"):
                    return str(message["content"])
                if hasattr(message, "content") and getattr(message, "content") is not None:
                    return str(message.content)
            return str(resp)
        except Exception:
            try:
                return str(resp)
            except Exception:
                return ""

    def generate(self, query: str, model: str, context: Optional[list[dict]] = None) -> str:
        messages = self._build_messages(query=query, context=context)

        self.logger.info("Ollama chat request (model=%s)", model)
        self.logger.debug("Ollama chat request messages: %s", messages)
        try:
            resp = self.client.chat(
                model=model,
                messages=messages,
                keep_alive=self.timeout_seconds,
            )
            text = self._extract_text(resp)
            self.logger.info("Ollama response extracted (len=%d)", len(text))
            return text
        except ResponseError as re:
            self.logger.exception("Ollama ResponseError: %s", re)
            raise
        except Exception as e:
            self.logger.exception("Ollama chat generation failed: %s", e)
            raise
