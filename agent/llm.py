"""The chat model, configured from .env (any OpenAI-compatible endpoint: Groq, Gemini, OpenAI, Ollama)."""

import os

from langchain_openai import ChatOpenAI

import config  # noqa: F401  (importing config loads .env)


def get_llm(temperature: float | None = None) -> ChatOpenAI:
    api_key = os.getenv("LLM_API_KEY", "").strip()
    model = os.getenv("LLM_MODEL", "").strip()
    base_url = os.getenv("LLM_BASE_URL", "").strip()
    if not api_key:
        raise RuntimeError("LLM_API_KEY is empty. Copy .env.example to .env and paste your key.")
    if not model or not base_url:
        raise RuntimeError("LLM_MODEL and LLM_BASE_URL must be set in .env.")
    if temperature is None:
        temperature = float(os.getenv("LLM_TEMPERATURE", "0.2"))
    return ChatOpenAI(
        model=model,
        base_url=base_url,
        api_key=api_key,
        temperature=temperature,
        timeout=90,
        max_retries=3,     # free tiers rate-limit; the client waits and retries on 429
    )


def describe_llm() -> str:
    """For the GUI sidebar: which model and provider are in use (never the key)."""
    return f"{os.getenv('LLM_MODEL', '?')} @ {os.getenv('LLM_BASE_URL', '?')}"
