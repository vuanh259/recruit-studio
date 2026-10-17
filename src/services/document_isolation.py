"""Bounded file processing and opt-in, fail-closed local malware scanning."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

from src.config import Settings, get_settings
from src.models.document import ExtractedDocument
from src.services.document_extractor import MAX_FILE_SIZE, DocumentExtractionError
from src.services.security_controls import acquire_lease, release_lease


def _worker_env() -> dict[str, str]:
    # Never pass API keys, DB credentials, telemetry config or PYTHONPATH to parsers.
    return {
        key: value
        for key, value in os.environ.items()
        if key.upper() in {"SYSTEMROOT", "WINDIR", "TEMP", "TMP", "LANG", "LC_ALL"}
    }


def scan_malware(content: bytes) -> None:
    """Run the optional scanner; reject infected files or scanner failures."""
    settings = get_settings()
    if not settings.malware_scan_enabled:
        return
    try:
        result = subprocess.run(
            [
                settings.malware_scanner_command,
                "--no-summary",
                "--max-filesize=10M",
                "--max-scansize=20M",
                "--max-recursion=10",
                "--max-files=500",
                "--alert-exceeds-max=yes",
                "-",
            ],
            input=content,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=settings.parser_timeout_seconds,
            shell=False,
            env=_worker_env(),
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise DocumentExtractionError("MALWARE_SCAN_UNAVAILABLE", "Khong the kiem tra an toan tep.") from exc
    if result.returncode:
        code = "MALWARE_DETECTED" if result.returncode == 1 else "MALWARE_SCAN_UNAVAILABLE"
        raise DocumentExtractionError(code, "Tep khong vuot qua kiem tra an toan.")


def _parser_suffix(content: bytes, filename: str) -> str:
    if not content or len(content) > MAX_FILE_SIZE:
        raise DocumentExtractionError("FILE_TOO_LARGE" if content else "EMPTY_FILE", "Tep rong hoac qua 10 MiB.")
    suffix = Path(filename).suffix.lower()
    if suffix not in {".pdf", ".docx"}:
        raise DocumentExtractionError("UNSUPPORTED_FILE_TYPE", "Chi ho tro PDF/DOCX.")
    return suffix


def _worker_command(settings: Settings, suffix: str, minimum_characters: int) -> list[str]:
    return [
        sys.executable,
        "-E",
        "-s",
        "-m",
        "src.services.document_worker",
        str(settings.parser_memory_mb),
        str(settings.parser_cpu_seconds),
        suffix,
        str(minimum_characters),
    ]


def _run_parser(content: bytes, command: list[str], timeout: float) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        command,
        input=content,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        shell=False,
        timeout=timeout,
        env=_worker_env(),
        cwd=Path(__file__).resolve().parents[2],
    )


def _parser_result(result: subprocess.CompletedProcess[bytes], filename: str) -> ExtractedDocument:
    if result.returncode != 0 or len(result.stdout) > 4 * 1024 * 1024:
        raise DocumentExtractionError("PARSER_WORKER_FAILED", "Parser bi dung boi gioi han tai nguyen.")
    payload = json.loads(result.stdout)
    if "error" in payload:
        # Reflect only a stable error code from our worker, not library/provider text.
        code = payload["error"]
        if not isinstance(code, str) or not re.fullmatch(r"[A-Z_]{1,64}", code):
            code = "PARSER_WORKER_FAILED"
        raise DocumentExtractionError(code, "Khong the xu ly tep an toan (" + code + ").")
    return ExtractedDocument.model_validate(payload["result"]).model_copy(update={"filename": filename})


def isolated_extract(content: bytes, filename: str, *, minimum_characters: int = 50) -> ExtractedDocument:
    """Extract a document in a bounded, credential-free child process."""
    settings = get_settings()
    suffix = _parser_suffix(content, filename)
    lease = acquire_lease("parser", settings.parser_max_concurrent, settings.parser_timeout_seconds * 2 + 10)
    try:
        scan_malware(content)
        result = _run_parser(
            content, _worker_command(settings, suffix, minimum_characters), settings.parser_timeout_seconds
        )
        return _parser_result(result, filename)
    except subprocess.TimeoutExpired as exc:
        # subprocess.run kills and reaps the worker on timeout.
        raise DocumentExtractionError("PARSER_TIMEOUT", "Tep vuot qua thoi gian xu ly an toan.") from exc
    except (OSError, json.JSONDecodeError, KeyError) as exc:
        raise DocumentExtractionError("PARSER_WORKER_FAILED", "Khong khoi chay duoc parser an toan.") from exc
    finally:
        release_lease(lease)
