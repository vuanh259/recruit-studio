"""Benchmark overview parts 5/6 on a disposable DB; dry-run until explicit --execute."""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

from pydantic import BaseModel, Field

from benchmark.run_jd_parsing import write_json
from benchmark.run_session import DATASET
from benchmark.session import append_record, code_fingerprints, load_manifest, read_records, record_key, session_lock
from benchmark.workflow_adapters import manager_profile, score_profile
from benchmark.workflow_database import isolated_database, seed_application, seed_users
from benchmark.workflow_dataset import (
    DEFAULT_REFERENCE,
    WorkflowReference,
    digest,
    prepare_reference,
    select_contexts,
    validate_reference,
)
from benchmark.workflow_reports import export_results


class WorkflowSpec(BaseModel):
    """Freeze real code/migrations, reviewed scenarios and operator, without any DB credentials."""

    protocol: str = "overview-workflow-2-evidence-context"
    part: int = Field(ge=5, le=6)
    operator: str = Field(min_length=1)
    case_ids: list[str]
    repetitions: int = Field(ge=1, le=5)
    dataset_sha256: str
    reference_review: dict
    code_sha256: dict[str, str]


def arguments() -> argparse.Namespace:
    """Separate fixture preparation, planning, DB execution and saved-report regeneration."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--part", type=int, choices=(5, 6), required=True)
    parser.add_argument("--dataset", type=Path, default=DATASET)
    parser.add_argument("--reference", type=Path, default=DEFAULT_REFERENCE)
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--jd-batch", type=int)
    parser.add_argument("--repetitions", type=int, choices=range(1, 6), default=1)
    parser.add_argument("--operator", default="Dat")
    parser.add_argument("--session-dir", type=Path)
    parser.add_argument("--report-dir", type=Path, default=Path("benchmark"))
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--allow-provisional", action="store_true")
    parser.add_argument("--retry-failed", action="store_true")
    parser.add_argument("--report-only", type=Path)
    return parser.parse_args()


def plan(reference: WorkflowReference, options: argparse.Namespace) -> list[dict]:
    """One v3 case can have several independent workflow scenarios, not new candidate samples."""
    profiles = reference.score_profiles if options.part == 5 else reference.manager_profiles
    return [{"id": context["case_id"] + "::" + name, "context": context, "profile": name,
             "value": contextual_profile(context, value) if options.part == 6 else value}
            for context in select_contexts(reference, options) for name, value in profiles.items()]


def contextual_profile(context: dict, profile: dict) -> dict:
    """Use case-bound HR rationale without filling the intentionally missing-reason control."""
    note = context.get("manager_notes", {}).get(profile["decision"])
    return {**profile, "notes": note} if note and profile.get("notes") else dict(profile)


def specification(reference: WorkflowReference, tasks: list[dict], options: argparse.Namespace) -> WorkflowSpec:
    """A reference/scenario/code change requires a new session and fresh output reviews."""
    hashes = code_fingerprints()
    hashes.update({path.as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                   for path in sorted(Path("migrations").glob("*.sql"))})
    return WorkflowSpec(part=options.part, operator=options.operator.strip(),
        case_ids=[task["id"] for task in tasks], repetitions=options.repetitions,
        dataset_sha256=digest({"reference": reference.model_dump(mode="json"), "tasks": tasks}),
        reference_review={"status": reference.status, "reviewer": reference.reviewer, "date": reference.reviewed_on},
        code_sha256=hashes)


def evaluate(conn: object, task: dict, run: tuple) -> dict:
    """Isolate each scenario with a savepoint; preserve unexpected errors instead of turning them into passes."""
    spec, repetition, users = run
    started = perf_counter()
    row = {"case_id": task["id"], "source_case_id": task["context"]["case_id"], "profile": task["profile"],
           "method": f"part_{spec.part}", "repetition": repetition, "result": None, "success": False, "error_type": None}
    with conn.cursor() as cur:
        cur.execute("SAVEPOINT benchmark_case")
    try:
        application = seed_application(conn, task["context"], users)
        if spec.part == 5:
            result = score_profile(conn, application, (task["value"], task["context"], users))
        else:
            recruiter = seed_manager_scorecard(conn, application, (task, users))
            result = manager_profile(conn, application, (task["profile"], task["value"], users))
            result.update(recruiter_evidence=recruiter["evidence"], scorecard=recruiter["scorecard"])
        row.update(result=result, success=all(result["checks"].values()))
    except Exception as exc:
        row.update(error_type=type(exc).__name__, sqlstate=getattr(exc, "pgcode", None))
    finally:
        with conn.cursor() as cur:
            cur.execute("ROLLBACK TO SAVEPOINT benchmark_case")
            cur.execute("RELEASE SAVEPOINT benchmark_case")
    row.update(latency_seconds=round(perf_counter() - started, 4), recorded_at=datetime.now(UTC).isoformat(),
               actors=task["context"].get("actors", {}), simulated_interview=True)
    return row


def seed_manager_scorecard(conn: object, application: str, inputs: tuple) -> dict:
    """Provide explicit synthetic recruiter evidence before testing HR review, never derive hiring gold from matching."""
    task, users = inputs
    profiles = {"REJECTED": [1, 1, 1], "PENDING": [3, None, None], "ACCEPTED": [5, 5, 5]}
    result = score_profile(conn, application, (profiles[task["value"]["decision"]], task["context"], users))
    if not all(result["checks"].values()):
        raise ValueError("Recruiter precondition failed; HR benchmark cannot proceed")
    return result


def execute(tasks: list[dict], spec: WorkflowSpec, options: argparse.Namespace) -> Path:
    """Resume exact identities; all test data, schema and migrations roll back, even on Ctrl-C."""
    directory = options.session_dir or Path("benchmark/runs") / f"part{spec.part}_workflow_{digest(spec.model_dump())[:10]}"
    directory.mkdir(parents=True, exist_ok=True)
    with session_lock(directory):
        manifest = load_manifest(directory, spec)
        write_json(directory / "dataset_snapshot.json", tasks)
        write_json(directory / "v3_snapshot.json", json.loads(options.dataset.read_text(encoding="utf-8")))
        latest = {record_key(row): row for row in read_records(directory)}
        pending = [(task, rep) for rep in range(1, spec.repetitions + 1) for task in tasks
                   if (task["id"], f"part_{spec.part}", rep) not in latest or options.retry_failed
                   and not latest[(task["id"], f"part_{spec.part}", rep)]["success"]]
        try:
            if pending:
                with isolated_database() as conn:
                    users = seed_users(conn)
                    for index, (task, rep) in enumerate(pending, 1):
                        row = evaluate(conn, task, (spec, rep, users))
                        append_record(directory, row)
                        print(f"{index}/{len(pending)} {task['id']} rep={rep} success={row['success']}")
        finally:
            report = export_results(directory, manifest, options.report_dir)
            print(f"Results: {directory}\nReport: {report}")
    summary = json.loads((directory / "summary.json").read_text(encoding="utf-8"))
    if summary["passed"] != summary["planned"]:
        raise ValueError("Incomplete/failed workflow contracts retained; inspect results before retry")
    return directory


def main() -> None:
    """No provider keys needed; a matching approval does not approve interview/HR reference quality."""
    options = arguments()
    if options.report_only:
        manifest = json.loads((options.report_only / "session.json").read_text(encoding="utf-8"))
        if manifest["spec"].get("protocol") != "overview-workflow-1" or manifest["spec"]["part"] != options.part:
            raise ValueError("Report directory is not the requested workflow module")
        print(export_results(options.report_only, manifest, options.report_dir))
        return
    if options.prepare:
        prepare_reference(options.dataset, options.reference)
        print(f"Draft: {options.reference}; review synthetic rubric, answers, profiles before approval")
        return
    reference = WorkflowReference.model_validate_json(options.reference.read_text(encoding="utf-8"))
    validate_reference(reference, options.dataset)
    tasks = plan(reference, options)
    spec = specification(reference, tasks, options)
    print(f"Part {spec.part}: {len(tasks)} scenarios x {spec.repetitions}; AI=0; embedding=0; reference={reference.status}")
    if options.execute:
        if reference.status != "approved" and not options.allow_provisional:
            raise ValueError("Approve workflow reference first, or explicitly use --allow-provisional for engineering checks")
        execute(tasks, spec, options)
    else:
        print("Dry plan only. --execute requires BENCHMARK_DATABASE_URL (dedicated test DB); no production DB fallback.")


if __name__ == "__main__":
    main()
