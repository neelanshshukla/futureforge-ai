"""Optional LLM layer.

The platform works fully without it. When LLM_PROVIDER and an API key are set,
selected features (admissions answers, resume feedback) get AI-generated text.
Any network or API failure falls back silently to the rule-based result.
"""
import requests
from flask import current_app

TIMEOUT_SECONDS = 20


def is_enabled():
    cfg = current_app.config
    if cfg["LLM_PROVIDER"] == "anthropic":
        return bool(cfg["ANTHROPIC_API_KEY"])
    if cfg["LLM_PROVIDER"] == "openai":
        return bool(cfg["OPENAI_API_KEY"])
    return False


def generate(system, prompt, max_tokens=700):
    """Return generated text, or None if the LLM is disabled or the call fails."""
    if not is_enabled():
        return None
    cfg = current_app.config
    try:
        if cfg["LLM_PROVIDER"] == "anthropic":
            resp = requests.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": cfg["ANTHROPIC_API_KEY"],
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": cfg["LLM_MODEL"],
                    "max_tokens": max_tokens,
                    "system": system,
                    "messages": [{"role": "user", "content": prompt}],
                },
                timeout=TIMEOUT_SECONDS,
            )
            resp.raise_for_status()
            text = "".join(b.get("text", "") for b in resp.json()["content"] if b.get("type") == "text")
            return text.strip() or None

        resp = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {cfg['OPENAI_API_KEY']}"},
            json={
                "model": cfg["LLM_MODEL"],
                "max_tokens": max_tokens,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt},
                ],
            },
            timeout=TIMEOUT_SECONDS,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()
    except (requests.RequestException, KeyError, IndexError, ValueError):
        current_app.logger.warning("LLM call failed; using rule-based fallback")
        return None
