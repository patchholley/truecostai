"""IndexNow URL submission helper for TrueCostAI."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Dict, List, Optional
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET


DEFAULT_INDEXNOW_ENDPOINT = "https://api.indexnow.org/indexnow"
MAX_URLS_PER_BATCH = 10000


def extract_sitemap_urls(sitemap_path: Path) -> List[str]:
    if not sitemap_path.exists():
        return []
    tree = ET.parse(sitemap_path)
    root = tree.getroot()
    urls: List[str] = []
    for elem in root.iter():
        if elem.tag.endswith("loc") and elem.text:
            url = elem.text.strip()
            if url:
                urls.append(url)
    return urls


def load_indexnow_config(config_path: Path) -> Dict[str, str]:
    cfg = json.loads(config_path.read_text(encoding="utf-8")) if config_path.exists() else {}
    site_url = str(cfg.get("site_url") or "https://truecostai.io").strip().rstrip("/")
    key = str(os.environ.get("INDEXNOW_KEY") or cfg.get("indexnow_key") or "").strip()
    return {"site_url": site_url, "key": key}


def submit_indexnow(
    *,
    site_url: str,
    key: str,
    urls: List[str],
    endpoint: str = DEFAULT_INDEXNOW_ENDPOINT,
    dry_run: bool = False,
    timeout: int = 20,
) -> Dict[str, object]:
    key = key.strip()
    site_url = site_url.strip().rstrip("/")
    if not key:
        return {"submitted": False, "reason": "missing_key", "count": 0}
    if not urls:
        return {"submitted": False, "reason": "no_urls", "count": 0}

    host = urllib.parse.urlparse(site_url).netloc
    if not host:
        return {"submitted": False, "reason": "invalid_site_url", "count": 0}

    batch = urls[:MAX_URLS_PER_BATCH]
    payload = {
        "host": host,
        "key": key,
        "keyLocation": f"{site_url}/{key}.txt",
        "urlList": batch,
    }
    if dry_run:
        return {"submitted": False, "dry_run": True, "endpoint": endpoint, "count": len(batch), "payload": payload}

    req = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "User-Agent": "TrueCostAI-IndexNow/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = int(resp.status)
            return {
                "submitted": status in (200, 202),
                "status": status,
                "count": len(batch),
                "body": resp.read().decode("utf-8", errors="replace").strip(),
            }
    except urllib.error.HTTPError as exc:
        return {
            "submitted": False,
            "status": int(exc.code),
            "count": len(batch),
            "reason": f"http_{exc.code}",
            "body": exc.read().decode("utf-8", errors="replace").strip(),
        }
    except Exception as exc:
        return {"submitted": False, "count": len(batch), "reason": str(exc)}


def ping_indexnow_from_dist(
    *,
    config_path: Path,
    sitemap_path: Path,
    endpoint: str = DEFAULT_INDEXNOW_ENDPOINT,
    dry_run: bool = False,
    key_override: Optional[str] = None,
) -> Dict[str, object]:
    cfg = load_indexnow_config(config_path)
    key = (key_override if key_override is not None else cfg["key"]).strip()
    urls = extract_sitemap_urls(sitemap_path)
    return submit_indexnow(site_url=cfg["site_url"], key=key, urls=urls, endpoint=endpoint, dry_run=dry_run)
