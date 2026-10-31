import argparse
import concurrent.futures
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import time
import uuid

ROOT = pathlib.Path(r"C:\Rhodium-Germany")

AGENT_ROOT = ROOT / "Runtime" / "owner-task-engine" / "RHODIUM-MAMA-NATIVE"
CAP_ROOT = AGENT_ROOT / "capabilities"
RUN_ROOT = AGENT_ROOT / "runs"

PUBLIC_REQUESTS = AGENT_ROOT / "public-read-requests"
EXTERNAL_REQUESTS = AGENT_ROOT / "owner-approval-requests"

RESEARCH_INBOX = ROOT / "BOXEN" / "03_FORSCHUNGSBOX" / "INBOX" / "MAMA"
RESEARCH_RETURN = ROOT / "BOXEN" / "03_FORSCHUNGSBOX" / "OUTBOX" / "MAMA-REQUESTS"

POLICY_FILE = AGENT_ROOT / "RHODIUM-MAMA-NATIVE-POLICY.json"


def utc():
    import datetime
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def sha256_file(path):
    h = hashlib.sha256()

    with open(path, "rb") as f:
        while True:
            block = f.read(1024 * 1024)

            if not block:
                break

            h.update(block)

    return h.hexdigest().upper()


def inside_rhodium(path):
    try:
        pathlib.Path(path).resolve().relative_to(ROOT.resolve())
        return True
    except Exception:
        return False


def normalize(text):
    return re.sub(
        r"\s+",
        " ",
        str(text or "").strip()
    )


def words(text):
    return set(
        re.findall(
            r"[A-Za-zÄÖÜäöüß0-9_\-]{3,}",
            str(text).lower()
        )
    )


def split_goal(goal):
    """
    Generic decomposition.

    This does NOT encode a technical solution.
    It only turns independently expressed requirements into
    independent local work units.
    """

    text = goal.replace("\r\n", "\n").replace("\r", "\n")

    pieces = re.split(
        r"\n{2,}",
        text,
        flags=re.IGNORECASE
    )

    result = []
    seen = set()

    for piece in pieces:

        item = normalize(piece)

        if not item:
            continue

        key = item.lower()

        if key in seen:
            continue

        seen.add(key)
        result.append(item)

    if not result:
        result = [normalize(goal)]

    return result


def load_capabilities():

    CAP_ROOT.mkdir(
        parents=True,
        exist_ok=True
    )

    caps = []

    for path in CAP_ROOT.glob("*.json"):

        try:
            data = json.loads(
                path.read_text(
                    encoding="utf-8-sig"
                )
            )

            if not data.get("enabled", True):
                continue

            data["_manifest"] = str(path)

            caps.append(data)

        except Exception:
            continue

    return caps


def capability_score(cap, task):

    triggers = cap.get("triggers") or []

    if not triggers:
        return 0

    task_text = normalize(task).lower()
    score = 0

    for trigger in triggers:
        t = normalize(trigger).lower()
        if not t:
            continue
        if t in task_text:
            score = max(score, 10 + len(t))

    return score


def choose_capability(capabilities, task):

    best = None
    best_score = 0

    for cap in capabilities:

        s = capability_score(
            cap,
            task
        )

        if s > best_score:
            best_score = s
            best = cap

    return best if best_score > 0 else None


def write_json(path, data):

    pathlib.Path(path).parent.mkdir(
        parents=True,
        exist_ok=True
    )

    pathlib.Path(path).write_text(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )


def research_job(goal, task, run_id):

    RESEARCH_INBOX.mkdir(
        parents=True,
        exist_ok=True
    )

    job_id = uuid.uuid4().hex

    path = (
        RESEARCH_INBOX /
        f"RESEARCH-NATIVE-{run_id}-{job_id}.json"
    )

    data = {
        "version":
            "RHODIUM_NATIVE_RESEARCH_JOB_V1",

        "created_utc":
            utc(),

        "source":
            "MAMA_NATIVE_AGENT",

        "run_id":
            run_id,

        "goal":
            goal,

        "task":
            task,

        "agent_briefing": {
            "role": "RESEARCH_BOX_TOPIC_SCOPED",
            "assigned_topic": task,
            "objective": task,
            "scope": "ONLY_ASSIGNED_TOPIC",
            "allowed_work": ["LOCAL_ANALYSIS", "LOCAL_EXPERIMENT", "LOCAL_TEST", "CANDIDATE_EVIDENCE"],
            "must_verify": ["INDEPENDENT_DOUBLE_PASS", "SHA256", "MANIFEST", "REAL_BENCHMARK_IF_APPLICABLE", "NO_REGRESSION"],
            "on_missing_information": "RETURN_TO_MAMA_WITH_EXACT_MISSING_ITEMS",
            "on_failed_check": "REWORK_LOCALLY_NO_PROMOTION",
            "on_out_of_scope": "STOP_AND_RETURN_TO_MAMA",
            "external_actions": "DENIED",
            "workerbox_changes": "DENIED",
            "promotion": "OWNER_APPROVAL_REQUIRED"
        },

        "internal_rights": {
            "develop":
                True,

            "test":
                True,

            "experiment":
                True,

            "create_candidate":
                True,

            "parallelize":
                True
        },

        "external_rights": {
            "internet":
                False,

            "email":
                False,

            "message":
                False,

            "login":
                False,

            "upload":
                False,

            "contact":
                False,

            "submission":
                False,

            "payment":
                False
        },

        "missing_information":
            "RETURN_TO_MAMA",

        "promotion":
            "OWNER_APPROVAL_REQUIRED",

        "p0":
            "STRICT_FAIL_CLOSED"
    }

    write_json(
        path,
        data
    )

    return {
        "status":
            "RESEARCH_CREATED",

        "task":
            task,

        "job":
            str(path),

        "job_sha256":
            sha256_file(path)
    }


def public_read_request(task, run_id):

    PUBLIC_REQUESTS.mkdir(
        parents=True,
        exist_ok=True
    )

    path = (
        PUBLIC_REQUESTS /
        f"PUBLIC-READ-{run_id}-{uuid.uuid4().hex}.json"
    )

    data = {
        "created_utc":
            utc(),

        "run_id":
            run_id,

        "task":
            task,

        "actor":
            "MAMA_ONLY",

        "method":
            "READ_ONLY",

        "researchbox_network":
            "BLOCK",

        "owner_approval":
            "NOT_REQUIRED_ONLY_IF_PUBLIC_READ"
    }

    write_json(
        path,
        data
    )

    return {
        "status":
            "MAMA_PUBLIC_READ_REQUEST",

        "task":
            task,

        "request":
            str(path)
    }


def owner_request(task, run_id):

    EXTERNAL_REQUESTS.mkdir(
        parents=True,
        exist_ok=True
    )

    path = (
        EXTERNAL_REQUESTS /
        f"OWNER-APPROVAL-{run_id}-{uuid.uuid4().hex}.json"
    )

    data = {
        "created_utc":
            utc(),

        "run_id":
            run_id,

        "task":
            task,

        "status":
            "BLOCKED_PENDING_OWNER",

        "owner_approval_required":
            True
    }

    write_json(
        path,
        data
    )

    return {
        "status":
            "OWNER_APPROVAL_REQUIRED",

        "task":
            task,

        "request":
            str(path)
    }


def execute_local_capability(cap, task, run_dir):

    effect = str(
        cap.get(
            "external_effect",
            "NONE"
        )
    ).upper()

    # Mama reads public information.
    # Research never gets direct network execution.

    if effect == "PUBLIC_READ":
        return public_read_request(
            task,
            run_dir.name
        )

    # Any outside state change stops at Owner.

    if effect not in ("NONE", "LOCAL"):

        return owner_request(
            task,
            run_dir.name
        )

    executable = cap.get("executable")

    if not executable:
        raise RuntimeError(
            "CAPABILITY_EXECUTABLE_MISSING"
        )

    executable = pathlib.Path(
        executable
    )

    if not executable.is_absolute():
        executable = ROOT / executable

    executable = executable.resolve()

    if not inside_rhodium(executable):

        raise RuntimeError(
            "P0_EXECUTABLE_OUTSIDE_RHODIUM"
        )

    if not executable.exists():

        raise RuntimeError(
            "CAPABILITY_EXECUTABLE_NOT_FOUND"
        )

    expected_hash = str(
        cap.get(
            "sha256",
            ""
        )
    ).upper().strip()

    if expected_hash:

        actual_hash = sha256_file(
            executable
        )

        if actual_hash != expected_hash:

            raise RuntimeError(
                "P0_CAPABILITY_HASH_MISMATCH"
            )

    args = []

    for item in cap.get("args") or []:

        args.append(
            str(item)
            .replace(
                "{task}",
                task
            )
            .replace(
                "{run_dir}",
                str(run_dir)
            )
        )

    command = [
        str(executable)
    ] + args

    started = time.perf_counter()

    process = subprocess.run(
        command,
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=int(
            cap.get(
                "timeout_seconds",
                300
            )
        ),
        shell=False
    )

    elapsed_ms = (
        time.perf_counter() - started
    ) * 1000.0

    return {
        "status":
            (
                "PASS"
                if process.returncode == 0
                else "FAIL"
            ),

        "task":
            task,

        "capability":
            cap.get("name"),

        "returncode":
            process.returncode,

        "elapsed_ms":
            elapsed_ms,

        "stdout":
            process.stdout[-12000:],

        "stderr":
            process.stderr[-12000:]
    }


def classify_external(task):

    low = task.lower()

    state_change_terms = [
        "email senden",
        "e-mail senden",
        "mail senden",
        "anschreiben",
        "kontaktieren",
        "nachricht senden",
        "formular absenden",
        "submit",
        "upload",
        "hochladen",
        "registrieren",
        "registration",
        "signup",
        "login",
        "einloggen",
        "veröffentlichen",
        "publish",
        "vertrag",
        "payment",
        "zahlung",
        "bezahlen",
        "bestellen",
        "buchen"
    ]

    public_read_terms = [
        "öffentliche information",
        "öffentlichen information",
        "öffentliches internet",
        "public information",
        "öffentliche daten",
        "public data",
        "öffentlich recherchieren",
        "web recherchieren"
    ]

    for term in state_change_terms:

        if term in low:
            return "OWNER"

    for term in public_read_terms:

        if term in low:
            return "PUBLIC_READ"

    return "INTERNAL"


def work_one(
    goal,
    task,
    capabilities,
    run_dir
):

    external_class = classify_external(
        task
    )

    if external_class == "OWNER":

        return owner_request(
            task,
            run_dir.name
        )

    if external_class == "PUBLIC_READ":

        return public_read_request(
            task,
            run_dir.name
        )

    cap = choose_capability(
        capabilities,
        task
    )

    if cap is None:

        # The important rule:
        #
        # Unknown INTERNAL work is NOT blocked.
        # It automatically becomes research.

        return research_job(
            goal,
            task,
            run_dir.name
        )

    try:
        result = execute_local_capability(
            cap,
            task,
            run_dir
        )
    except Exception as exc:
        # Integrity, boundary and executable errors remain fail-closed.
        return {
            "status": "FAIL",
            "task": task,
            "capability": cap.get("name"),
            "error": f"{type(exc).__name__}: {exc}"
        }

    if result.get("status") == "PASS":
        # Execution PASS is not a production-release certificate.
        result["promotion_ready"] = False
        result["release_verification"] = "NOT_YET_VERIFIED"
        return result

    # Internal execution failure: isolate this branch and research alternatives.
    # Never retry an external action or bypass integrity checks.
    if external_class == "INTERNAL":
        followup = research_job(goal, task, run_dir.name)
        followup["failed_local_capability"] = cap.get("name")
        followup["local_returncode"] = result.get("returncode")
        followup["local_error"] = result.get("stderr", "")[-1000:]
        return followup

    return result


def read_goal(path, expected_sha256=None):
    with pathlib.Path(path).open('r', encoding='utf-8-sig', newline='') as stream:
        text = stream.read()
    actual = hashlib.sha256(text.encode('utf-8')).hexdigest()
    if expected_sha256 and actual.upper() != expected_sha256.upper():
        raise ValueError('GOAL_INTEGRITY_MISMATCH')
    return text


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--goal-file",
        required=True
    )

    parser.add_argument('--expected-goal-sha256')
    args = parser.parse_args()

    goal_file = pathlib.Path(
        args.goal_file
    )

    if not goal_file.exists():
        raise RuntimeError(
            "GOAL_FILE_NOT_FOUND"
        )

    # Preserve the exact received text; derived planning may normalize separately.
    goal = read_goal(goal_file, args.expected_goal_sha256)

    if not goal.strip():
        raise RuntimeError(
            "GOAL_EMPTY"
        )

    policy = json.loads(
        POLICY_FILE.read_text(
            encoding="utf-8-sig"
        )
    )

    run_id = (
        time.strftime(
            "%Y%m%d-%H%M%S"
        )
        + "-"
        + uuid.uuid4().hex[:12]
    )

    run_dir = (
        RUN_ROOT /
        run_id
    )

    run_dir.mkdir(
        parents=True,
        exist_ok=False
    )

    capabilities = load_capabilities()

    tasks = split_goal(
        goal
    )

    cpu = max(
        1,
        os.cpu_count() or 1
    )

    # No fixed agent count.
    # Parallelism is calculated from actual independent work.

    parallel_agents = max(
        1,
        min(
            len(tasks),
            cpu
        )
    )

    started = time.perf_counter()

    results = []

    with concurrent.futures.ThreadPoolExecutor(
        max_workers=parallel_agents
    ) as pool:

        futures = [
            pool.submit(
                work_one,
                goal,
                task,
                capabilities,
                run_dir
            )
            for task in tasks
        ]

        for future in concurrent.futures.as_completed(
            futures
        ):

            try:
                results.append(
                    future.result()
                )

            except Exception as exc:

                results.append({
                    "status":
                        "FAIL",

                    "error":
                        f"{type(exc).__name__}: {exc}"
                })

    research_execution = None
    if any(x.get("status") == "RESEARCH_CREATED" for x in results):
        executor = ROOT / "BOXEN" / "03_FORSCHUNGSBOX" / "RUNTIME" / "RHODIUM-NATIVE-RESEARCH-EXECUTOR" / "rhodium_research_executor.py"
        try:
            proc = subprocess.run(
                [sys.executable, str(executor), "--run-id", run_id],
                cwd=str(ROOT), capture_output=True, text=True,
                timeout=600, shell=False
            )
            if proc.returncode != 0:
                raise RuntimeError("RESEARCH_EXECUTOR_FAILED: " + proc.stderr[-1000:])
            research_execution = json.loads(proc.stdout)
            if research_execution.get("executor_failures") or research_execution.get("final_status") == "BLOCK":
                raise RuntimeError("RESEARCH_EXECUTOR_REPORTED_FAILURE")
            for item in results:
                if item.get("status") == "RESEARCH_CREATED":
                    matches = [r for r in research_execution.get("returns", [])
                               if r.get("research_id") == str(item.get("job_sha256", ""))[:16]]
                    if matches and matches[0].get("final_status") == "PASS_LOCAL_RESEARCH_VERIFIED":
                        item["status"] = "RESEARCH_VERIFIED"
                        item["research_evidence"] = matches[0]
                    else:
                        item["status"] = "RESEARCH_CONTINUES"
                        if matches:
                            item["research_evidence"] = matches[0]
                            item["research_state"] = matches[0].get("research_state")
        except Exception as exc:
            research_execution = {"error": f"{type(exc).__name__}: {exc}"}
            for item in results:
                if item.get("status") == "RESEARCH_CREATED":
                    item["status"] = "FAIL"
                    item["error"] = "RESEARCH_EXECUTOR_FAILED"

    elapsed_ms = (
        time.perf_counter() -
        started
    ) * 1000.0

    failures = [
        x
        for x in results
        if x.get("status") == "FAIL"
    ]

    research = [
        x
        for x in results
        if x.get("status") in ("RESEARCH_CREATED", "RESEARCH_CONTINUES", "RESEARCH_VERIFIED")
    ]

    owner = [
        x
        for x in results
        if x.get("status") == "OWNER_APPROVAL_REQUIRED"
    ]

    public_read = [
        x
        for x in results
        if x.get("status") == "MAMA_PUBLIC_READ_REQUEST"
    ]

    completed = [
        x
        for x in results
        if x.get("status") == "PASS"
    ]

    report = {
        "version":
            "RHODIUM_MAMA_NATIVE_V1",

        "created_utc":
            utc(),

        "run_id":
            run_id,

        "goal":
            goal,

        "policy_sha256":
            sha256_file(POLICY_FILE),

        "planning": {
            "self_decomposition":
                True,

            "tasks":
                len(tasks),

            "parallel_agents":
                parallel_agents,

            "cpu":
                cpu,

            "fixed_agent_count":
                False
        },

        "execution": {
            "completed_local":
                len(completed),

            "research_created":
                len(research),

            "research_verified":
                sum(x.get("status") == "RESEARCH_VERIFIED" for x in results),

            "research_execution":
                research_execution,

            "public_read_requests":
                len(public_read),

            "owner_approval_requests":
                len(owner),

            "failures":
                len(failures),

            "elapsed_ms":
                elapsed_ms
        },

        "boundaries": {
            "unknown_internal":
                "RESEARCH_NOT_BLOCK",

            "researchbox_internet":
                "BLOCK",

            "mama_public_read":
                "ALLOW",

            "external_state_change":
                "OWNER_APPROVAL_REQUIRED",

            "foreign_ai":
                "BLOCK"
        },

        "results":
            results,

        "status":
            (
                "PARTIAL_FAILURE"
                if failures
                else "IN_PROGRESS"
                if research or owner or public_read
                else "PASS"
            )
    }

    report_file = (
        run_dir /
        "FINAL.json"
    )

    write_json(
        report_file,
        report
    )

    report["report_file"] = str(
        report_file
    )

    report["report_sha256"] = sha256_file(
        report_file
    )

    print(
        json.dumps(
            report,
            ensure_ascii=False
        )
    )


if __name__ == "__main__":
    main()