"""Live API probe runner and benchmark dataset generator for TrueCostAI."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import time
from typing import Dict, List, Optional
import urllib.error
import urllib.request

from .models import AIModel, CATEGORIES, MODELS


def _probe_gemini_text(api_key: str, model_id: str) -> Dict[str, object]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent?key={api_key}"
    body = json.dumps({
        "contents": [{"parts": [{"text": "Reply with exactly one word: OK"}]}],
        "generationConfig": {"maxOutputTokens": 16, "temperature": 0},
    }).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json", "User-Agent": "TrueCostAI-Bench/1.0"},
        method="POST",
    )
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            ms = round((time.perf_counter() - t0) * 1000.0, 1)
            payload = json.loads(resp.read().decode("utf-8", errors="replace"))
            usage = payload.get("usageMetadata") or {}
            return {
                "ok": True,
                "status": int(resp.status),
                "latency_ms": ms,
                "prompt_tokens": usage.get("promptTokenCount"),
                "output_tokens": usage.get("candidatesTokenCount"),
                "thinking_tokens": usage.get("thoughtsTokenCount", 0),
            }
    except urllib.error.HTTPError as exc:
        ms = round((time.perf_counter() - t0) * 1000.0, 1)
        return {"ok": False, "status": int(exc.code), "latency_ms": ms, "error": f"HTTP {exc.code}"}
    except Exception as exc:
        ms = round((time.perf_counter() - t0) * 1000.0, 1)
        return {"ok": False, "status": 0, "latency_ms": ms, "error": str(exc)[:120]}


def _probe_openai_text(api_key: str, model_id: str) -> Dict[str, object]:
    body = json.dumps({
        "model": model_id,
        "messages": [{"role": "user", "content": "Reply with exactly one word: OK"}],
        "max_tokens": 10,
        "temperature": 0,
    }).encode("utf-8")
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "TrueCostAI-Bench/1.0",
        },
        method="POST",
    )
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            ms = round((time.perf_counter() - t0) * 1000.0, 1)
            payload = json.loads(resp.read().decode("utf-8", errors="replace"))
            usage = payload.get("usage") or {}
            return {
                "ok": True,
                "status": int(resp.status),
                "latency_ms": ms,
                "prompt_tokens": usage.get("prompt_tokens"),
                "output_tokens": usage.get("completion_tokens"),
            }
    except urllib.error.HTTPError as exc:
        ms = round((time.perf_counter() - t0) * 1000.0, 1)
        return {"ok": False, "status": int(exc.code), "latency_ms": ms, "error": f"HTTP {exc.code}"}
    except Exception as exc:
        ms = round((time.perf_counter() - t0) * 1000.0, 1)
        return {"ok": False, "status": 0, "latency_ms": ms, "error": str(exc)[:120]}


def _probe_elevenlabs_models(api_key: str) -> Dict[str, object]:
    req = urllib.request.Request(
        "https://api.elevenlabs.io/v1/user/subscription",
        headers={"xi-api-key": api_key, "User-Agent": "TrueCostAI-Bench/1.0"},
    )
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            ms = round((time.perf_counter() - t0) * 1000.0, 1)
            return {"ok": True, "status": int(resp.status), "latency_ms": ms}
    except urllib.error.HTTPError as exc:
        ms = round((time.perf_counter() - t0) * 1000.0, 1)
        return {"ok": False, "status": int(exc.code), "latency_ms": ms, "error": f"HTTP {exc.code}"}
    except Exception as exc:
        ms = round((time.perf_counter() - t0) * 1000.0, 1)
        return {"ok": False, "status": 0, "latency_ms": ms, "error": str(exc)[:120]}


def _run_live_probe(model: AIModel) -> Optional[Dict[str, object]]:
    api_key = os.environ.get(model.env_key, "").strip()
    if not api_key:
        return None
    if model.slug == "gemini-2-5-flash-lite":
        return _probe_gemini_text(api_key, "gemini-2.5-flash-lite")
    if model.slug == "gemini-2-5-flash":
        return _probe_gemini_text(api_key, "gemini-2.5-flash")
    if model.slug == "gemini-2-5-pro":
        return _probe_gemini_text(api_key, "gemini-2.5-pro")
    if model.slug == "gpt-4o-mini":
        return _probe_openai_text(api_key, "gpt-4o-mini")
    if model.slug == "gpt-4o":
        return _probe_openai_text(api_key, "gpt-4o")
    if model.slug in ("elevenlabs-flash", "elevenlabs-multilingual"):
        return _probe_elevenlabs_models(api_key)
    return None


def run_benchmark(*, live: bool = False) -> Dict[str, object]:
    now = datetime.now(timezone.utc)
    records: List[Dict[str, object]] = []
    live_count = 0

    for model in MODELS:
        rec = model.to_dict()
        probe = _run_live_probe(model) if live else None
        if probe is not None:
            rec["source"] = "live"
            rec["probe"] = probe
            rec["latency_ms"] = probe.get("latency_ms")
            rec["probe_ok"] = bool(probe.get("ok"))
            live_count += 1
        else:
            rec["source"] = "published_model"
            rec["probe"] = None
            rec["latency_ms"] = None
            rec["probe_ok"] = None
        records.append(rec)

    records.sort(key=lambda r: (str(r["category"]), float(r["effective_unit_usd"])))

    return {
        "site": "TrueCostAI",
        "site_url": "https://truecostai.io",
        "generated_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "tested_date": now.strftime("%Y-%m-%d"),
        "mode": "hybrid" if live_count > 0 else "published_model",
        "live_probe_count": live_count,
        "total_models": len(records),
        "categories": CATEGORIES,
        "models": records,
    }


def save_benchmark(data: Dict[str, object], data_dir: Path) -> Path:
    data_dir.mkdir(parents=True, exist_ok=True)
    latest_path = data_dir / "latest.json"
    latest_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    history_path = data_dir / "history.jsonl"
    summary = {
        "generated_at": data["generated_at"],
        "mode": data["mode"],
        "live_probe_count": data["live_probe_count"],
        "models": [
            {
                "slug": m["slug"],
                "category": m["category"],
                "source": m["source"],
                "sticker_usd": m["sticker_usd"],
                "effective_unit_usd": m["effective_unit_usd"],
                "latency_ms": m["latency_ms"],
            }
            for m in data["models"]
        ],
    }
    with history_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(summary) + "\n")
    return latest_path
