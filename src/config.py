"""
Configuration loading. Picks an LLM provider based on which API key is set.
"""
import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass
class Settings:
    provider: str  # "anthropic" | "openai"
    model: str
    anthropic_api_key: str | None
    openai_api_key: str | None
    max_agent_steps: int


def get_settings() -> Settings:
    anthropic_key = os.getenv("ANTHROPIC_API_KEY") or None
    openai_key = os.getenv("OPENAI_API_KEY") or None

    if anthropic_key:
        provider = "anthropic"
        default_model = "claude-sonnet-4-6"
    elif openai_key:
        provider = "openai"
        default_model = "gpt-4o-mini"
    else:
        raise RuntimeError(
            "No LLM API key found. Set ANTHROPIC_API_KEY or OPENAI_API_KEY "
            "in your environment or .env file."
        )

    model = os.getenv("LLM_MODEL") or default_model
    max_steps = int(os.getenv("MAX_AGENT_STEPS", "8"))

    return Settings(
        provider=provider,
        model=model,
        anthropic_api_key=anthropic_key,
        openai_api_key=openai_key,
        max_agent_steps=max_steps,
    )
