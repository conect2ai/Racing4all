"""Build the self-contained HTML labeling instrument (one file per batch).

Imported by 03_labeling_tool.ipynb. Every panel image is embedded as a base64
data URI, so the resulting .html works offline, without Python, on desktop and
mobile browsers. The per-rater shuffle, the ~10 % intra-rater repeats, autosave
(localStorage) and CSV export all happen client-side in template.html.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path

TEMPLATE_PATH = Path(__file__).with_name("template.html")

# Text markers that must never reach a real (non-test) build.
PLACEHOLDER_MARKERS = ("[PREENCHER", "[REVISAR", "PLACEHOLDER")


class PlaceholderError(ValueError):
    """Raised when a non-test build still carries placeholder / draft text."""


# --------------------------------------------------------------------------- guards
def find_placeholders(obj, path: str = "payload") -> list[tuple[str, str]]:
    """Walk a payload (dict/list/str) and return [(json_path, marker)] for every string
    containing a PLACEHOLDER_MARKERS entry. Image data URIs are skipped."""
    hits: list[tuple[str, str]] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "img":
                continue
            hits += find_placeholders(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            hits += find_placeholders(v, f"{path}[{i}]")
    elif isinstance(obj, str):
        hits += [(path, m) for m in PLACEHOLDER_MARKERS if m in obj]
    return hits


def assert_no_placeholders(payload: dict) -> None:
    """Abort a real build whose payload still contains placeholder text."""
    hits = find_placeholders(payload)
    if hits:
        lines = "\n".join(f"  - {p}: contains {m!r}" for p, m in hits)
        raise PlaceholderError(
            "Real build aborted (test_mode=False): the payload still contains placeholder/draft "
            f"text in {len(hits)} place(s):\n{lines}\n"
            "Replace the TCLE (consent_html), review the training comments (remove '[REVISAR]') "
            "and fill every '[PREENCHER' before building the files sent to raters.")


def extract_payload(html_path: Path) -> dict:
    """Read the JSON payload back from a built HTML file (used to diff instrument versions)."""
    html = Path(html_path).read_text(encoding="utf-8")
    m = re.search(r'<script id="payload" type="application/json">(.*?)</script>', html, flags=re.S)
    if not m:
        raise ValueError(f"{html_path}: payload <script> not found")
    return json.loads(m.group(1))   # "<\/" written by _render is a valid JSON escape for "</"


# --------------------------------------------------------------------------- images
def encode_panel(path: Path, max_kb: int = 120) -> tuple[str, int, str]:
    """Return (data_uri, n_bytes, format). Re-exports only when the PNG exceeds max_kb:
    first a 256-colour palette PNG (lossless-looking for line plots), then WebP."""
    raw = Path(path).read_bytes()
    best, fmt = raw, "png"
    if len(raw) > max_kb * 1024:
        from PIL import Image  # lazy: only needed when re-exporting
        img = Image.open(io.BytesIO(raw)).convert("RGB")
        buf = io.BytesIO()
        img.quantize(colors=256, method=Image.Quantize.MEDIANCUT).save(buf, format="PNG", optimize=True)
        if len(buf.getvalue()) < len(best):
            best, fmt = buf.getvalue(), "png"
        if len(best) > max_kb * 1024:
            for q in (90, 82, 75):
                buf = io.BytesIO()
                img.save(buf, format="WEBP", quality=q, method=6)
                if len(buf.getvalue()) < len(best):
                    best, fmt = buf.getvalue(), "webp"
                if len(best) <= max_kb * 1024:
                    break
    uri = f"data:image/{fmt};base64," + base64.b64encode(best).decode("ascii")
    return uri, len(best), fmt


# --------------------------------------------------------------------------- batching
def split_batches(hashes: list[str], per_batch: int) -> list[list[str]]:
    """Balanced batches of at most `per_batch` panels (e.g. 145 -> 37/36/36/36).
    Input order is kept; shuffle upstream with a fixed seed if needed."""
    n_batches = max(1, math.ceil(len(hashes) / per_batch))
    size, extra = divmod(len(hashes), n_batches)
    out, i = [], 0
    for b in range(n_batches):
        k = size + (1 if b < extra else 0)
        out.append(hashes[i:i + k])
        i += k
    return out


def deal_batches(hashes: list[str], strata: list, per_batch: int) -> list[list[str]]:
    """Like split_batches, but deals panels round-robin within each stratum so every
    batch gets a similar mix (e.g. self-controls, N_Act = 0). Order inside each stratum
    is kept, so shuffle upstream with a fixed seed."""
    n_batches = max(1, math.ceil(len(hashes) / per_batch))
    out: list[list[str]] = [[] for _ in range(n_batches)]
    by_stratum: dict = {}
    for h, s in zip(hashes, strata):
        by_stratum.setdefault(s, []).append(h)
    k = 0
    for s in sorted(by_stratum, key=str):
        for h in by_stratum[s]:
            out[k % n_batches].append(h)
            k += 1
    return out


# --------------------------------------------------------------------------- build
def _render(payload: dict, title: str, extra_js: str = "") -> str:
    tpl = TEMPLATE_PATH.read_text(encoding="utf-8")
    blob = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    html = tpl.replace("__TITLE__", title).replace("__PAYLOAD__", blob)
    return html.replace("__EXTRA_JS__", extra_js)


def build_labeling_html(*, panel_paths: dict[str, Path], batches: list[list[str]], training: list[dict],
                        items: list[dict], groups: list[dict], out_dir: Path, build_id: str, title: str,
                        consent_html: str, how_to_read_html: str, none_definition: str,
                        confidence_definition: str, file_prefix: str = "labeling",
                        repeat_frac: float = 0.10, min_repeat_gap: int = 8, sec_per_panel: int = 40,
                        max_kb: int = 120, max_mb: float = 25.0, test_mode: bool = False,
                        extra_js: str = "", instrument_version: str | None = None,
                        general_note_html: str = "", batch_ids: list[str] | None = None,
                        overwrite: bool = False) -> list[dict]:
    """Write one HTML per batch into out_dir and a manifest.json. Returns the manifest parts.

    panel_paths : hash -> PNG path (every hash in batches/training must be present)
    training    : [{"hash", "answer_items": [behavior ids or "none"], "comment": html}]
    items       : [{"id", "label", "definition" (html), "group"}]
    groups      : [{"id", "label"}] in display order
    instrument_version : written to every exported CSV row (defaults to build_id)
    general_note_html  : fixed note shown on top of the training/labeling screens ("" = none)
    batch_ids   : explicit batch ids (one per batch); default f"{build_id}-p{i}"
    overwrite   : False -> refuse to replace existing HTML/manifest files (protects shipped builds)
    A batch whose embedded size would exceed max_mb is split in two (recursively), except
    when batch_ids is given (ids must stay stable) -- then an oversize batch raises.
    With test_mode=False the build aborts (PlaceholderError) if any text still contains a
    PLACEHOLDER_MARKERS entry -- checked before any file is written.
    """
    out_dir = Path(out_dir)
    instrument_version = instrument_version or build_id
    if batch_ids is not None and len(batch_ids) != len(batches):
        raise ValueError(f"batch_ids has {len(batch_ids)} ids for {len(batches)} batches")

    # Placeholder guard on everything except the images (fail fast, nothing written yet).
    if not test_mode:
        assert_no_placeholders({"items": items, "groups": groups, "training": training,
                                "consent_html": consent_html, "how_to_read_html": how_to_read_html,
                                "none_definition": none_definition,
                                "confidence_definition": confidence_definition,
                                "general_note_html": general_note_html, "build_id": build_id,
                                "batch_ids": batch_ids or []})

    manifest_path = out_dir / f"{file_prefix}_manifest.json"
    if not overwrite and manifest_path.exists():
        raise FileExistsError(f"{manifest_path} already exists -- refusing to overwrite a previous build "
                              f"(pass overwrite=True only for preview/test builds).")
    out_dir.mkdir(parents=True, exist_ok=True)

    cache: dict[str, tuple[str, int, str]] = {}

    def enc(h):
        if h not in cache:
            cache[h] = encode_panel(panel_paths[h], max_kb=max_kb)
        return cache[h]

    training_payload = [{"hash": t["hash"], "img": enc(t["hash"])[0],
                         "answer_items": list(t.get("answer_items", [])), "comment": t.get("comment", "")}
                        for t in training]
    training_bytes = sum(len(t["img"]) for t in training_payload)

    # split any batch that would not fit the size budget
    sized: list[list[str]] = []
    stack = list(batches)
    while stack:
        b = stack.pop(0)
        est = training_bytes + sum(len(enc(h)[0]) for h in b) + 200_000
        if est > max_mb * 1024 * 1024 and len(b) > 1:
            if batch_ids is not None:
                raise ValueError(f"a batch of {len(b)} panels exceeds max_mb={max_mb} and explicit "
                                 f"batch_ids cannot be split; raise max_mb or pass smaller batches")
            mid = len(b) // 2
            stack[0:0] = [b[:mid], b[mid:]]
        else:
            sized.append(b)

    parts = []
    n_parts = len(sized)
    for i, b in enumerate(sized, start=1):
        batch_id = batch_ids[i - 1] if batch_ids is not None else f"{build_id}-p{i}"
        payload = {
            "title": title, "build_id": build_id, "batch_id": batch_id, "part": i, "n_parts": n_parts,
            "instrument_version": instrument_version, "general_note_html": general_note_html,
            "test_mode": bool(test_mode), "sec_per_panel": sec_per_panel,
            "n_repeats": int(round(len(b) * repeat_frac)), "min_repeat_gap": min_repeat_gap,
            "items": items, "groups": groups, "none_definition": none_definition,
            "confidence_definition": confidence_definition,
            "consent_html": consent_html, "how_to_read_html": how_to_read_html,
            "training": training_payload,
            "panels": [{"hash": h, "img": enc(h)[0]} for h in b],
        }
        if not test_mode:
            assert_no_placeholders(payload)   # final check on the exact payload shipped
        html = _render(payload, f"{title} — lote {i}/{n_parts}", extra_js)
        path = out_dir / f"{file_prefix}_part{i}.html"
        if not overwrite and path.exists():
            raise FileExistsError(f"{path} already exists -- refusing to overwrite a previous build.")
        data = html.encode("utf-8")
        path.write_bytes(data)   # exact bytes: the manifest sha256 matches the file (no CRLF translation)
        parts.append({"part": i, "batch_id": batch_id, "file": path.name, "n_panels": len(b),
                      "n_repeats": payload["n_repeats"], "size_mb": round(len(data) / 2**20, 2),
                      "sha256": hashlib.sha256(data).hexdigest(), "panel_hashes": b})

    fmt_counts: dict[str, int] = {}
    for _, nbytes, fmt in cache.values():
        fmt_counts[fmt] = fmt_counts.get(fmt, 0) + 1
    manifest = {
        "build_id": build_id, "instrument_version": instrument_version,
        "created_utc": datetime.now(timezone.utc).isoformat(), "test_mode": test_mode,
        "file_prefix": file_prefix, "training_hashes": [t["hash"] for t in training],
        "image_formats": fmt_counts,
        "max_image_kb": round(max(n for _, n, _ in cache.values()) / 1024, 1) if cache else 0,
        "parts": parts,
    }
    manifest_path.write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    return parts
