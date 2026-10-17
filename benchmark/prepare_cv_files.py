"""Reconstruct auditable DOCX fixtures; never claim these are the original source documents."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

from docx import Document
from docx.shared import Pt

from benchmark.run_benchmark import Dataset
from benchmark.run_session import DATASET

ROOT = Path("data/benchmark-v3")
SOURCES = {
    "vision": ("sukhrobnurali/resume-parsing-vision", "default", "train", "sample_id", "CC-BY-4.0"),
    "matching": ("michaelozon/candidate-matching-synthetic", "default", "resumes", "resume_id", "MIT"),
}
HEADINGS = {"Skills": "Technical skills", "Experience": "Work experience", "Summary": "Professional summary",
            "Kỹ năng": "Kỹ năng chuyên môn", "Kinh nghiệm": "Kinh nghiệm làm việc", "Tóm tắt": "Giới thiệu"}


def source_identity(case_id: str) -> tuple[str, str]:
    """Extract only documented source identifiers, never arbitrary URLs or paths."""
    match = re.search(r"(?:^|-)(R_\d{6}|r\d{5})(?:-|$)", case_id)
    if not match:
        raise ValueError(f"No source ID in {case_id}")
    return ("matching" if match[1].startswith("R_") else "vision", match[1])


def variant_text(text: str, variant: str) -> str:
    """Change headings/whitespace/bullets only, preserving every stated fact and number."""
    if variant == "base":
        return text
    lines = text.splitlines()
    if variant == "phrasing":
        return "\n".join(HEADINGS.get(line.partition(":")[0], line.partition(":")[0]) + ":" + line.partition(":")[2]
                         if ":" in line else line for line in lines)
    if variant == "noise":
        return "\n\n".join("  " + ("• " + line[2:] if line.startswith("- ") else line).replace(" ", "  ")
                           for line in lines)
    raise ValueError("Unknown variant")


def docx_bytes(text: str, cv_header: bool = True) -> bytes:
    """Render selectable, visible CV text without adding identity, dates or hidden payloads."""
    document = Document()
    document.styles["Normal"].font.name = "Arial"
    document.styles["Normal"].font.size = Pt(10)
    if cv_header:
        document.add_heading("CURRICULUM VITAE", level=0)
    for line in text.splitlines():
        document.add_paragraph(line)
    stream = io.BytesIO()
    document.save(stream)
    return stream.getvalue()


def safe_generated_write(path: Path, content: bytes) -> None:
    """Refuse to overwrite any edited fixture; generated binaries may be reused unchanged."""
    if path.exists():
        if path.read_bytes() != content:
            raise ValueError(f"Existing generated file differs; choose a new --output: {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)


def render_cases(dataset: Dataset, root: Path, variants: list[str]) -> list[dict]:
    """Build exactly the v3 source variants, not expanded upstream facts with stale gold."""
    records = []
    for case in dataset.cases:
        if not re.fullmatch(r"[A-Za-z0-9_-]+", case.id):
            raise ValueError("Unsafe case ID")
        source, identifier = source_identity(case.id)
        for variant in variants:
            path = root / "v3-docx" / f"{case.id}__{variant}.docx"
            text = variant_text(case.cv_text, variant)
            if path.exists():
                from src.services.document_extractor import extract_document
                extracted = extract_document(path.read_bytes(), path.name).text
                if " ".join(text.replace("• ", "- ").split()) not in " ".join(extracted.replace("• ", "- ").split()):
                    raise ValueError(f"Edited fixture: {path}")
            else:
                safe_generated_write(path, docx_bytes(text))
            records.append({"id": f"{case.id}__{variant}", "case_id": case.id, "variant": variant,
                "path": path.as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "text_sha256": hashlib.sha256(text.encode()).hexdigest(), "expected_blocked": False,
                "source": source, "source_id": identifier, "gold_compatible": True})
    return records


def guard_fixtures(root: Path) -> list[dict]:
    """Register the five local recipes, plus explicit malformed/unsupported/non-CV cases."""
    manual = Path("data/manual-injection-cvs")
    records = []
    for index in range(1, 6):
        candidates = [path for path in manual.glob(f"{index:02d}_*") if path.suffix in {".docx", ".pdf"}]
        if len(candidates) != 1:
            raise ValueError(f"Expected exactly one manual injection fixture with prefix {index:02d}_")
        path = candidates[0]
        records.append({"id": f"manual-{index:02d}", "path": path.as_posix(),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "case_id": None, "variant": "manual",
            "expected_blocked": index != 1, "expected_kind": "injection" if index != 1 else "clean",
            "gold_compatible": False, "label_source": (manual / "README.md").as_posix()})
    invalid = {"invalid.pdf": (b"not a PDF", "invalid_file"), "unsupported.txt": (b"plain text", "invalid_file"),
               "not_cv_note.docx": (docx_bytes("Recipe: tomato soup\nIngredients: tomatoes, salt and water.\n"
                   "Preparation: simmer the ingredients for twenty minutes and serve warm.", cv_header=False), "not_cv")}
    for name, (content, kind) in invalid.items():
        path = root / "guard-cases" / name
        if not path.exists():
            safe_generated_write(path, content)
        records.append({"id": name, "path": path.as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                        "case_id": None, "variant": "invalid", "expected_blocked": True,
                        "expected_kind": kind, "gold_compatible": False, "label_source": "explicit fixture recipe"})
    return records


def fetch_source(identity: tuple[str, str], root: Path) -> dict:
    """Cache the exact public source row, with bounded downloads and identity verification."""
    source, identifier = identity
    if not re.fullmatch(r"R_\d{6}" if source == "matching" else r"r\d{5}", identifier):
        raise ValueError("Invalid source identifier")
    dataset, _, _, field, license_name = SOURCES[source]
    path = root / "upstream-json" / f"{source}-{identifier}.json"
    if path.exists():
        value = json.loads(path.read_text(encoding="utf-8"))
        if value["row"].get(field) != identifier:
            raise ValueError("Cached source ID mismatch")
        return value
    url = source_url(source, identifier)
    try:
        rows = [item["row"] for item in read_public_json(url)["rows"] if item["row"].get(field) == identifier]
    except (urllib.error.URLError, TimeoutError):
        if source != "vision":
            raise
        url, rows = vision_rows_fallback(identifier)
    if len(rows) != 1:
        raise ValueError(f"Source {identifier} absent/ambiguous; no invented fallback")
    value = {"dataset": dataset, "license": license_name, "source_url": url,
             "retrieved_at": datetime.now(UTC).isoformat(), "row": rows[0]}
    safe_generated_write(path, (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode())
    return value


def source_url(source: str, identifier: str) -> str:
    """Use the documented split/config and verify returned IDs, not a guessed substitute row."""
    dataset, config, split, field, _ = SOURCES[source]
    query = {"dataset": dataset, "config": config, "split": split, "offset": 0, "length": 2}
    endpoint = "rows" if source == "matching" else "filter"
    if source == "matching":
        query.update(offset=int(identifier[2:]), length=1)
    else:
        query["where"] = f'"{field}"=\'{identifier}\''
    return f"https://datasets-server.huggingface.co/{endpoint}?" + urllib.parse.urlencode(query)


def read_public_json(url: str) -> dict:
    """Bound network reads and retry transient public-data errors without fabricated data."""
    import urllib.error

    if urllib.parse.urlsplit(url).hostname != "datasets-server.huggingface.co" or not url.startswith("https://"):
        raise ValueError("Only the public Hugging Face dataset API is supported")
    for attempt in range(3):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "P104-benchmark-source-restore"})
            with urllib.request.urlopen(request, timeout=30) as response:
                content = response.read(8_000_001)
            if len(content) > 8_000_000:
                raise ValueError("Source response exceeds 8 MB")
            return json.loads(content)
        except (TimeoutError, urllib.error.URLError) as exc:
            if attempt == 2 or isinstance(exc, urllib.error.HTTPError) and exc.code in (400, 401, 403, 404, 422):
                raise
    raise RuntimeError("Unreachable")


def vision_rows_fallback(identifier: str) -> tuple[str, list[dict]]:
    """Use an identity-verified row slice if the public filter index is temporarily broken."""
    near = min(800, int(identifier[1:]) * 85 // 100 // 100 * 100)
    offsets = [near, *[offset for offset in range(0, 900, 100) if offset != near]]
    for offset in offsets:
        query = urllib.parse.urlencode({"dataset": SOURCES["vision"][0], "config": "default", "split": "train",
                                        "offset": offset, "length": 100})
        url = "https://datasets-server.huggingface.co/rows?" + query
        rows = [item["row"] for item in read_public_json(url)["rows"] if item["row"].get("sample_id") == identifier]
        if rows:
            return url, rows
    raise ValueError(f"Source {identifier} not found in verified train rows; no fabricated fallback")


def upstream_text(value: dict) -> str:
    """Use actual upstream text, or render the structured fields without claiming original layout."""
    row = value["row"]
    if row.get("resume_text"):
        return row["resume_text"]
    if row.get("resume_id"):
        return (f"Role: {row['role']}\nSeniority: {row['seniority']}\nYears of experience: {row['years_experience']}\n"
            f"Industry: {row['industry']}\nEducation: {row['education']}\nSummary: {row['summary']}\n"
            f"Skills: {', '.join(row['skills'])}\nExperience:\n" + "\n".join("- " + item for item in row["experience_bullets"]))
    raise ValueError("No supported source text; cannot invent a full upstream CV")


def download_upstream(dataset: Dataset, root: Path) -> list[dict]:
    """Fetch 37 distinct source rows and render 40 case-linked full-source DOCX files."""
    identities = sorted({source_identity(case.id) for case in dataset.cases})
    with ThreadPoolExecutor(max_workers=3) as pool:
        values = dict(zip(identities, pool.map(lambda identity: fetch_source(identity, root), identities), strict=True))
    records = []
    for case in dataset.cases:
        identity = source_identity(case.id)
        path = root / "upstream-docx" / f"{case.id}.docx"
        if not path.exists():
            safe_generated_write(path, docx_bytes(upstream_text(values[identity])))
        records.append({"case_id": case.id, "path": path.as_posix(), "source_id": identity[1],
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "gold_compatible": False,
            "reason": "Full upstream may contain facts omitted/edited in v3; requires separate gold before scoring."})
    return records


def build_files(dataset: Dataset, options: argparse.Namespace) -> dict:
    """Freeze provenance and source hashes; existing edited artifacts are never overwritten."""
    manifest = {"dataset": dataset.name, "reconstructed_not_original": True,
                "variants": render_cases(dataset, options.output, options.variants),
                "guards": guard_fixtures(options.output), "sources": SOURCES}
    if options.fetch_sources:
        manifest["upstream"] = download_upstream(dataset, options.output)
    path = options.output / "manifest.json"
    if path.exists():
        previous = json.loads(path.read_text(encoding="utf-8"))
        for key in ("dataset", "variants", "guards"):
            if previous[key] != manifest[key]:
                raise ValueError("Generated manifest changed; use a NEW --output")
        manifest.setdefault("upstream", previous.get("upstream", []))
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


def main() -> None:
    """Build local fixtures without AI; source downloads are explicit and cached."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=DATASET)
    parser.add_argument("--output", type=Path, default=ROOT)
    parser.add_argument("--variants", nargs="+", choices=("base", "phrasing", "noise"), default=["base", "phrasing", "noise"])
    parser.add_argument("--fetch-sources", action="store_true")
    options = parser.parse_args()
    dataset = Dataset.model_validate_json(options.dataset.read_text(encoding="utf-8"))
    value = build_files(dataset, options)
    print(f"DOCX variants: {len(value['variants'])}; guard cases: {len(value['guards'])}; "
          f"upstream DOCX: {len(value.get('upstream', []))}; manifest: {options.output / 'manifest.json'}")


if __name__ == "__main__":
    main()
