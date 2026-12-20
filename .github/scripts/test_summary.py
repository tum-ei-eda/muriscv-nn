"""Write a GitHub Actions step summary for a completed test matrix."""

import html
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

FAMILIES = {
    "unit": ("Test_x86", "Test_RISCV"),
    "integration": ("TFLM Built-In Tests", "TFLM Integration Tests", "TVM Integration Tests"),
}

# Match the test runner's result lines, excluding command echoes and CTest's
# second listing of failures. GoogleTest likewise repeats failed names at the end.
CTEST = re.compile(r"\s*\d+/\d+ Test\s+#\d+: (\S+)\s+\.+\s*(Passed|\*\*\*[^\n]+)")
UNITY = re.compile(r"\d+: .*?:\d+:(\w+):(PASS|FAIL|IGNORE)\b")
GTEST = re.compile(r"\[\s*(OK|FAILED|SKIPPED)\s*\]\s+([\w./-]+\.[\w./-]+)(?:\s|$)")
STAMP = re.compile(r"^\d{4}-\d\d-\d\dT\S+ ")


def test_results(lines):
    results = []
    active = set()
    for line in lines:
        line = STAMP.sub("", line).strip()
        match = CTEST.match(line)
        if match:
            name, result = match.groups()
            status = "passed" if result == "Passed" else "failed"
            if result.startswith(("***Not Run", "***Skipped")):
                status = "not run"
            results.append(("CTest", name, status))
        elif match := UNITY.match(line):
            name, result = match.groups()
            results.append(("Unity", name, {"PASS": "passed", "FAIL": "failed", "IGNORE": "not run"}[result]))
        elif line.startswith("[ RUN") and "] " in line:
            active.add(line.partition("] ")[2])
        elif match := GTEST.match(line):
            result, name = match.groups()
            if name in active:
                active.remove(name)
                results.append(("GoogleTest", name, {"OK": "passed", "FAILED": "failed", "SKIPPED": "not run"}[result]))
    return results


def job_results(job):
    if job["conclusion"] == "skipped":
        return [], None
    endpoint = f"repos/{os.environ['GITHUB_REPOSITORY']}/actions/jobs/{job['id']}/logs"
    # Build logs contain terminal escapes. Only parsed test records reach the summary.
    command = ["gh", "api", "--allow-escape-sequences", endpoint]
    with subprocess.Popen(command, stdout=subprocess.PIPE, text=True, errors="replace") as proc:
        results = test_results(proc.stdout)
        if proc.wait():
            return [], "Log unavailable"
    return results, None


def code(text):
    return "<code>" + html.escape(text).replace("|", "&#124;") + "</code>"


def render(matrix, attempt, jobs, reports):
    lines = [f"## {matrix.capitalize()} test summary · attempt {attempt}", ""]
    labels = {"success": "passed", "failure": "failed"}
    counts = Counter(labels.get(job["conclusion"], job["conclusion"]) for job in jobs)
    outcomes = ", ".join(f"{n} {state}" for state, n in sorted(counts.items()))
    lines.append(f"**{len(jobs)} test jobs**" + (f" — {outcomes}" if outcomes else " in this attempt"))
    totals = defaultdict(Counter)
    tests = defaultdict(Counter)
    details = []
    for job, (results, warning) in zip(jobs, reports):
        for kind, name, status in results:
            totals[kind][status] += 1
            tests[kind, name][status] += 1
        if warning or not results or job["conclusion"] != "success":
            label = job["name"].rsplit(" / ", 1)[-1]
            failed = sorted({name for _, name, status in results if status == "failed"})
            steps = [s["name"] for s in job.get("steps", []) if s["conclusion"] in ("failure", "cancelled")]
            notes = [code(s) for s in failed or steps]
            if warning or not results:
                notes.append(warning or "No test results reported")
            details.append(f"| [{code(label)}]({job['html_url']}) | {job['conclusion']} | {', '.join(notes)} |")

    def table(rows, title):
        return [
            f"| {title} | Passed | Failed | Skipped / not run |",
            "| --- | ---: | ---: | ---: |",
            *[f"| {label} | {c['passed']} | {c['failed']} | {c['not run']} |" for label, c in rows],
        ]

    if totals:
        lines.extend(["", *table(sorted(totals.items()), "Reported executions")])
    failures = [(name, c["failed"]) for (_, name), c in sorted(tests.items()) if c["failed"]]
    if failures:
        lines.extend(["", "| Failing test | Failed executions |", "| --- | ---: |"])
        lines.extend(f"| {code(name)} | {count} |" for name, count in failures)
    if details:
        lines.extend(
            [
                "",
                f"<details><summary>Jobs requiring attention ({len(details)})</summary>",
                "",
                "| Job | Outcome | Details |",
                "| --- | --- | --- |",
                *details,
                "",
                "</details>",
            ]
        )
    if tests:
        lines.extend(["", "<details><summary>Results by test across configurations</summary>", ""])
        lines.extend(table([(f"{kind} · {code(name)}", c) for (kind, name), c in sorted(tests.items())], "Test"))
        lines.extend(["", "</details>"])
    return "\n".join(lines) + "\n"


def main(matrix):
    repo, run, attempt = (os.environ[k] for k in ("GITHUB_REPOSITORY", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT"))
    endpoint = f"repos/{repo}/actions/runs/{run}/attempts/{attempt}/jobs?per_page=100"
    output = subprocess.check_output(["gh", "api", "--paginate", endpoint, "--jq", ".jobs[] | @json"], text=True)
    jobs = [json.loads(line) for line in output.splitlines()]
    jobs = [j for j in jobs if j["name"].rsplit(" / ", 1)[-1].split(" (")[0] in FAMILIES[matrix]]
    with ThreadPoolExecutor(max_workers=4) as pool, open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
        summary.write(render(matrix, attempt, jobs, pool.map(job_results, jobs)))


if __name__ == "__main__":
    main(sys.argv[1])
