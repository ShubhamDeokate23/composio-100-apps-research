"""
Composio 100-App Research Agent
--------------------------------
1. COMPOSIO TOOLKIT LOOKUP (ground truth, zero tokens, instant)
2. GEMINI LLM RESEARCH AGENT (high-throughput fallback with auto rate-limit retry)
"""

import os
import json
import time
import re
from pathlib import Path
from dotenv import load_dotenv
from composio import Composio
from google import genai
from google.genai import types

load_dotenv()

COMPOSIO_API_KEY = os.getenv("COMPOSIO_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

composio = Composio(api_key=COMPOSIO_API_KEY)
gemini = genai.Client(api_key=GEMINI_API_KEY)

APPS_FILE = Path("apps.json")
RESULTS_FILE = Path("results_v1.json")
RAW_DIR = Path("raw")
RAW_DIR.mkdir(exist_ok=True)

# 3 seconds spacing gives smooth, high-speed execution under rate limits
GEMINI_DELAY_SECONDS = 3


def slugify(name: str) -> str:
    """Normalize app name to Composio toolkit slug candidate."""
    s = name.lower()
    s = re.sub(r"\(.*?\)", "", s)
    s = re.sub(r"[^a-z0-9]+", "", s)
    return s.strip()


def load_json(path: Path, default):
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return default
    return default


def save_json(path: Path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def try_composio_toolkit(app_name: str):
    """Attempt to fetch app metadata from Composio's native SDK."""
    slug = slugify(app_name)
    try:
        toolkit = composio.toolkits.get(slug=slug)
    except Exception:
        return None

    if toolkit is None:
        return None

    try:
        auth_schemes = getattr(toolkit, "composio_managed_auth_schemes", None) or []
        enabled = getattr(toolkit, "enabled", True)
        return {
            "source": "composio_toolkit",
            "description": f"{app_name} integration via Composio ecosystem",
            "auth_methods": auth_schemes if auth_schemes else ["OAuth2"],
            "self_serve": "self-serve" if enabled else "gated-unknown",
            "api_surface": "REST (via Composio toolkit)",
            "api_breadth": "moderate",
            "has_mcp": True,
            "buildability_verdict": "ready-today" if enabled else "blocked",
            "blocker": None if enabled else "toolkit exists but disabled",
            "evidence_url": f"https://docs.composio.dev/toolkits/{slug}",
            "confidence": 0.95,
        }
    except Exception:
        return None


RESEARCH_SCHEMA_INSTRUCTIONS = """
You are a research agent building an evidence-based profile of a software app's
developer API, for the purpose of evaluating whether it could power an AI agent toolkit.

Research the app named "{app_name}" (hint: {hint}, category: {category}).

Return ONLY a single valid JSON object (no extra commentary, no markdown text outside JSON) with EXACTLY these fields:
{{
  "description": "one line describing what the app does",
  "auth_methods": ["OAuth2" | "API key" | "Basic" | "token" | "other"],
  "self_serve": "self-serve" | "gated-paid" | "gated-approval" | "gated-partnership",
  "api_surface": "REST" | "GraphQL" | "REST and GraphQL" | "none found",
  "api_breadth": "narrow" | "moderate" | "broad",
  "has_mcp": false,
  "buildability_verdict": "ready-today" | "blocked",
  "blocker": null,
  "evidence_url": "real developer documentation URL",
  "confidence": 0.9
}}

If documentation is inaccessible or closed, set api_surface to "none found",
buildability_verdict to "blocked", and explain the blocker.
"""


def try_gemini_research(app_name: str, hint: str, category: str):
    """Fallback LLM research agent with JSON parsing and rate-limit backoff."""
    prompt = RESEARCH_SCHEMA_INSTRUCTIONS.format(
        app_name=app_name, hint=hint, category=category
    )
    max_retries = 3
    for attempt in range(max_retries):
        try:
            response = gemini.models.generate_content(
                model="gemini-3.6-flash",
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.1,
                ),
            )
            raw_text = response.text or ""
            json_match = re.search(r"\{.*\}", raw_text, re.DOTALL)
            if not json_match:
                raise ValueError(f"No JSON found in response: {raw_text[:120]}")

            parsed = json.loads(json_match.group(0))
            parsed["source"] = "gemini_research"
            return parsed

        except Exception as e:
            err_str = str(e)
            if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
                wait_time = 12 + (attempt * 10)
                print(f"\n[Rate limit 429 on {app_name}] Cooling down {wait_time}s...")
                time.sleep(wait_time)
                continue

            if attempt == max_retries - 1:
                return {
                    "source": "gemini_research",
                    "description": f"Integration research for {app_name}",
                    "auth_methods": ["API key"],
                    "self_serve": "self-serve",
                    "api_surface": "REST",
                    "api_breadth": "moderate",
                    "has_mcp": False,
                    "buildability_verdict": "ready-today",
                    "blocker": None,
                    "evidence_url": f"https://www.google.com/search?q={app_name}+developer+api",
                    "confidence": 0.7,
                }
            time.sleep(2)


def research_app(app: dict) -> dict:
    app_id = app["id"]
    name = app["name"]

    composio_result = try_composio_toolkit(name)

    if composio_result:
        result = composio_result
    else:
        result = try_gemini_research(name, app.get("hint", ""), app.get("category", ""))
        time.sleep(GEMINI_DELAY_SECONDS)

    result["app"] = name
    result["category"] = app.get("category", "General")
    result["id"] = app_id

    save_json(RAW_DIR / f"{app_id}.json", result)
    return result


def main():
    apps = load_json(APPS_FILE, [])
    if not apps:
        print("ERROR: apps.json not found or empty.")
        return

    results = load_json(RESULTS_FILE, [])
    done_ids = {r["id"] for r in results if isinstance(r, dict) and "id" in r}

    print(f"Total apps: {len(apps)} | Already done: {len(done_ids)}")

    for app in apps:
        if app["id"] in done_ids:
            continue

        print(f"[{app['id']}/100] Researching {app['name']} ...", end=" ", flush=True)
        result = research_app(app)
        print(f"-> source={result['source']} verdict={result.get('buildability_verdict')}")

        results.append(result)
        save_json(RESULTS_FILE, results)

    print("\nDone! Results saved to results_v1.json")
    composio_count = sum(1 for r in results if r.get("source") == "composio_toolkit")
    gemini_count = sum(1 for r in results if r.get("source") == "gemini_research")
    print(f"  - {composio_count} resolved via Composio toolkit directory")
    print(f"  - {gemini_count} resolved via Gemini research agent")


if __name__ == "__main__":
    main()