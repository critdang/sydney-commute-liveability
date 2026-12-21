"""
Google Drive Data Lake Connector (using pre-authenticated `gdrive` CLI).

Organizes large raw & analytics files outside Git:
- Root: Sydney-Commute-Liveability-Data-Lake/
  - 01_bronze_tfnsw_realtime/
  - 02_bronze_nsw_fair_trading/
  - 03_bronze_abs_census_weather/
  - 04_gold_ml_training/
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

ROOT_FOLDER_NAME = "Sydney-Commute-Liveability-Data-Lake"
SUBFOLDERS = (
    "01_bronze_tfnsw_realtime",
    "02_bronze_nsw_fair_trading",
    "03_bronze_abs_census_weather",
    "04_gold_ml_training",
)


def _run_gdrive(args: list[str]) -> Any:
    cmd = ["gdrive", *args, "--json"]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        raise RuntimeError(f"gdrive command failed ({' '.join(args)}): {res.stderr.strip() or res.stdout.strip()}")
    raw = res.stdout.strip()
    if not raw:
        return {}
    return json.loads(raw)


def _find_folder(name: str, parent_id: str | None = None) -> str | None:
    data = _run_gdrive(["readonly", "search", "--name-contains", name])
    items = data if isinstance(data, list) else data.get("files", [])
    for item in items:
        if item.get("name") == name and item.get("mimeType") == "application/vnd.google-apps.folder":
            if parent_id is None:
                return item.get("id")
            parents = item.get("parents") or []
            if not parents or parent_id in parents:
                return item.get("id")
    return None


def ensure_lake_folders() -> dict[str, Any]:
    """Ensure root Data Lake folder and all Medallion subfolders exist in Google Drive."""
    root_id = _find_folder(ROOT_FOLDER_NAME)
    if not root_id:
        created = _run_gdrive(["mutate", "mkdir", ROOT_FOLDER_NAME])
        root_id = created.get("id")
    if not root_id:
        raise RuntimeError("Could not obtain Google Drive root folder ID.")

    sub_ids: dict[str, str] = {}
    for sf in SUBFOLDERS:
        sf_id = _find_folder(sf, parent_id=root_id)
        if not sf_id:
            created = _run_gdrive(["mutate", "mkdir", sf, "--parent", root_id])
            sf_id = created.get("id")
        sub_ids[sf] = str(sf_id)

    return {
        "root_folder_name": ROOT_FOLDER_NAME,
        "root_folder_id": root_id,
        "root_folder_url": f"https://drive.google.com/drive/folders/{root_id}",
        "subfolders": sub_ids,
    }


def upload_to_lake(
    local_path: str | Path,
    folder_id: str,
    layer: str,
    source_agency: str,
    row_count: int = 0,
    mime_type: str | None = None,
) -> dict[str, Any]:
    """Upload a local file to a Google Drive Data Lake subfolder and return manifest metadata."""
    p = Path(local_path)
    if not p.exists():
        raise FileNotFoundError(f"Missing file for Drive upload: {p}")

    args = ["mutate", "upload", str(p), "--parent", folder_id]
    if mime_type:
        args.extend(["--mime-type", mime_type])

    uploaded = _run_gdrive(args)
    file_id = uploaded.get("id")
    if not file_id:
        raise RuntimeError(f"Drive upload did not return file ID for {p.name}: {uploaded}")

    size_bytes = p.stat().st_size
    return {
        "file_id": file_id,
        "file_name": p.name,
        "layer": layer,
        "source_agency": source_agency,
        "row_count": int(row_count),
        "size_bytes": int(size_bytes),
        "drive_url": f"https://drive.google.com/file/d/{file_id}/view",
    }
