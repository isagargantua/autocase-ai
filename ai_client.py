"""
AI Client — Multi-provider support: Gemini, Groq, OpenAI, Mistral, Cohere
All providers have free tiers.
"""

import time
import json

# ─────────────────────────────────────────────────────────────────────────────
# PROVIDER REGISTRY
# ─────────────────────────────────────────────────────────────────────────────
AVAILABLE_MODELS = {
    # ── GEMINI (Google) ── free, no credit card ──────────────────────────────
    "⚡ Gemini 2.0 Flash  [Gemini · Free]":       {"provider": "gemini", "model": "gemini-2.0-flash",        "free": True},
    "🧠 Gemini 1.5 Pro    [Gemini · Free]":        {"provider": "gemini", "model": "gemini-1.5-pro-latest",   "free": True},
    "🚀 Gemini 1.5 Flash  [Gemini · Free]":        {"provider": "gemini", "model": "gemini-1.5-flash-latest", "free": True},

    # ── GROQ ── fastest inference, free tier ──────────────────────────────────
    "🦙 Llama 3.3 70B     [Groq · Free]":          {"provider": "groq",   "model": "llama-3.3-70b-versatile","free": True},
    "🦙 Llama 3.1 8B      [Groq · Free]":          {"provider": "groq",   "model": "llama-3.1-8b-instant",   "free": True},
    "🌀 Mixtral 8x7B      [Groq · Free]":          {"provider": "groq",   "model": "mixtral-8x7b-32768",     "free": True},
    "💎 Gemma 2 9B        [Groq · Free]":          {"provider": "groq",   "model": "gemma2-9b-it",           "free": True},

    # ── OPENAI ── paid but most popular ───────────────────────────────────────
    "🤖 GPT-4o            [OpenAI · Paid]":        {"provider": "openai", "model": "gpt-4o",                 "free": False},
    "🤖 GPT-4o Mini       [OpenAI · Paid]":        {"provider": "openai", "model": "gpt-4o-mini",            "free": False},
    "🤖 GPT-3.5 Turbo     [OpenAI · Paid]":        {"provider": "openai", "model": "gpt-3.5-turbo",          "free": False},

    # ── MISTRAL ── free tier available ────────────────────────────────────────
    "🌊 Mistral Large     [Mistral · Free tier]":  {"provider": "mistral","model": "mistral-large-latest",   "free": True},
    "🌊 Mistral Small     [Mistral · Free tier]":  {"provider": "mistral","model": "mistral-small-latest",   "free": True},

    # ── COHERE ── free trial ───────────────────────────────────────────────────
    "🔷 Command R+        [Cohere · Free trial]":  {"provider": "cohere", "model": "command-r-plus",         "free": True},
    "🔷 Command R         [Cohere · Free trial]":  {"provider": "cohere", "model": "command-r",              "free": True},
}

PROVIDER_API_URLS = {
    "groq":    "https://api.groq.com/openai/v1",
    "openai":  "https://api.openai.com/v1",
    "mistral": "https://api.mistral.ai/v1",
}

PROVIDER_KEY_LINKS = {
    "gemini":  "https://aistudio.google.com/app/apikey",
    "groq":    "https://console.groq.com/keys",
    "openai":  "https://platform.openai.com/api-keys",
    "mistral": "https://console.mistral.ai/api-keys",
    "cohere":  "https://dashboard.cohere.com/api-keys",
}


class AIClient:
    def __init__(self, api_key: str, model_display_name: str):
        meta = AVAILABLE_MODELS.get(model_display_name, list(AVAILABLE_MODELS.values())[0])
        self.provider  = meta["provider"]
        self.model_id  = meta["model"]
        self.api_key   = api_key.strip()
        self._client   = None
        self._setup_client()

    def _setup_client(self):
        if self.provider == "gemini":
            import google.generativeai as genai
            genai.configure(api_key=self.api_key)
            self._gemini_model = genai.GenerativeModel(
                model_name=self.model_id,
                generation_config={"temperature": 0.3, "top_p": 0.95, "max_output_tokens": 8192},
            )

        elif self.provider in ("groq", "openai", "mistral"):
            try:
                from openai import OpenAI
                base_url = PROVIDER_API_URLS.get(self.provider)
                self._client = OpenAI(api_key=self.api_key, base_url=base_url)
            except ImportError:
                raise ImportError("Run: pip install openai")

        elif self.provider == "cohere":
            try:
                import cohere
                self._client = cohere.Client(api_key=self.api_key)
            except ImportError:
                raise ImportError("Run: pip install cohere")

    def generate(self, prompt: str, retries: int = 3, delay: float = 2.0) -> str:
        last_error = None
        for attempt in range(retries):
            try:
                return self._generate_once(prompt)
            except Exception as e:
                last_error = e
                if attempt < retries - 1:
                    time.sleep(delay * (attempt + 1))
        raise RuntimeError(f"Generation failed after {retries} attempts: {last_error}")

    def _generate_once(self, prompt: str) -> str:
        if self.provider == "gemini":
            response = self._gemini_model.generate_content(prompt)
            return response.text.strip()

        elif self.provider in ("groq", "openai", "mistral"):
            response = self._client.chat.completions.create(
                model=self.model_id,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=8192,
            )
            return response.choices[0].message.content.strip()

        elif self.provider == "cohere":
            response = self._client.chat(
                model=self.model_id,
                message=prompt,
                temperature=0.3,
            )
            return response.text.strip()
        return ""

    def stream_generate(self, prompt: str):
        if self.provider == "gemini":
            response = self._gemini_model.generate_content(prompt, stream=True)
            for chunk in response:
                if chunk.text:
                    yield chunk.text

        elif self.provider in ("groq", "openai", "mistral"):
            stream = self._client.chat.completions.create(
                model=self.model_id,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=8192,
                stream=True,
            )
            for chunk in stream:
                delta = chunk.choices[0].delta.content
                if delta:
                    yield delta

        elif self.provider == "cohere":
            for event in self._client.chat_stream(model=self.model_id, message=prompt, temperature=0.3):
                if hasattr(event, "text") and event.text:
                    yield event.text

    def generate_json(self, prompt: str) -> dict:
        raw = self.generate(prompt).strip()
        if raw.startswith("```"):
            raw = "\n".join(raw.split("\n")[1:])
        if raw.endswith("```"):
            raw = "\n".join(raw.split("\n")[:-1])
        try:
            return json.loads(raw.strip())
        except json.JSONDecodeError:
            return {}

    def validate_key(self) -> bool:
        try:
            result = self._generate_once("Reply with just the word: OK")
            return len(result) > 0
        except Exception as e:
            err = str(e).lower()
            if any(x in err for x in ["api key", "invalid", "unauthorized", "401", "403", "authentication"]):
                return False
            return True


def get_provider_name(model_display_name: str) -> str:
    return AVAILABLE_MODELS.get(model_display_name, {}).get("provider", "gemini")


def get_key_link(model_display_name: str) -> str:
    return PROVIDER_KEY_LINKS.get(get_provider_name(model_display_name), "")


def is_free_model(model_display_name: str) -> bool:
    return AVAILABLE_MODELS.get(model_display_name, {}).get("free", True)
