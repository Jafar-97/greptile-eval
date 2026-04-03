#!/usr/bin/env python3
"""
greptile-eval: Automated evaluation framework for Greptile API quality
Built by Jafar to solve Greptile's #1 enterprise trust problem:
customers can't verify if Greptile's answers are actually correct.
"""

import os
import sys
import json
import time
import argparse
import requests
from datetime import datetime
from pathlib import Path

GREPTILE_API_KEY = os.environ.get("GREPTILE_API_KEY")
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")
BASE_URL = "https://api.greptile.com/v2"

HEADERS = {
    "Authorization": f"Bearer {GREPTILE_API_KEY}",
    "X-GitHub-Token": GITHUB_TOKEN,
    "Content-Type": "application/json",
}

# ── Test Suite ────────────────────────────────────────────────────────────────
# Each test has a question and keywords that MUST appear in a correct answer.
# This is the ground truth dataset.

TEST_SUITE = [
    {
        "id": "T001",
        "category": "architecture",
        "question": "What is the main purpose of this repository?",
        "must_contain": ["migrate", "github actions", "rwx"],
        "must_not_contain": ["django", "react", "kubernetes"],
        "weight": 1.0,
    },
    {
        "id": "T002",
        "category": "code_understanding",
        "question": "What Python libraries does this project use?",
        "must_contain": ["yaml", "python"],
        "must_not_contain": ["npm", "java", "ruby"],
        "weight": 1.0,
    },
    {
        "id": "T003",
        "category": "functionality",
        "question": "How does the migration tool convert GitHub Actions jobs to RWX tasks?",
        "must_contain": ["task", "dag", "job"],
        "must_not_contain": ["kubernetes", "terraform"],
        "weight": 1.5,
    },
    {
        "id": "T004",
        "category": "code_understanding",
        "question": "What is the infer_runner function used for?",
        "must_contain": ["runner", "ubuntu", "machine"],
        "must_not_contain": [],
        "weight": 1.0,
    },
    {
        "id": "T005",
        "category": "architecture",
        "question": "What output files does the tool generate?",
        "must_contain": ["tasks.yml", "migration"],
        "must_not_contain": [],
        "weight": 1.0,
    },
]

# ── API Calls ─────────────────────────────────────────────────────────────────

def index_repository(repo: str, branch: str = "main") -> bool:
    """Submit a repo to Greptile for indexing."""
    print(f"\n📦 Indexing repository: {repo} ({branch})")
    payload = {
        "remote": "github",
        "repository": repo,
        "branch": branch,
        "reload": False,
        "notify": False,
    }
    r = requests.post(f"{BASE_URL}/repositories", headers=HEADERS, json=payload)
    if r.status_code in (200, 201):
        print(f"   ✅ Indexing started")
        return True
    else:
        print(f"   ❌ Failed: {r.status_code} {r.text}")
        return False

def wait_for_index(repo: str, branch: str = "main", timeout: int = 300) -> bool:
    """Poll until repo is indexed."""
    repo_id = f"github:{branch}:{repo}"
    encoded = requests.utils.quote(repo_id, safe="")
    print(f"\n⏳ Waiting for indexing to complete (max {timeout}s)...")
    start = time.time()
    while time.time() - start < timeout:
        r = requests.get(f"{BASE_URL}/repositories/{encoded}", headers=HEADERS)
        if r.status_code == 200:
            data = r.json()
            status = data.get("status", "")
            print(f"   Status: {status}")
            if status == "ready":
                print(f"   ✅ Repository indexed!")
                return True
            elif status == "failed":
                print(f"   ❌ Indexing failed")
                return False
        time.sleep(10)
    print(f"   ❌ Timeout waiting for indexing")
    return False

def query_greptile(question: str, repo: str, branch: str = "main") -> str:
    """Send a question to Greptile and get an answer."""
    payload = {
        "messages": [{"role": "user", "content": question}],
        "repositories": [{"remote": "github", "repository": repo, "branch": branch}],
        "sessionId": f"eval-{int(time.time())}",
    }
    r = requests.post(f"{BASE_URL}/query", headers=HEADERS, json=payload, timeout=60)
    if r.status_code == 200:
        return r.json().get("message", "")
    else:
        return f"ERROR: {r.status_code} {r.text}"

# ── Scoring ───────────────────────────────────────────────────────────────────

def score_answer(answer: str, test: dict) -> dict:
    """Score a Greptile answer against ground truth."""
    answer_lower = answer.lower()
    
    hits = [kw for kw in test["must_contain"] if kw.lower() in answer_lower]
    misses = [kw for kw in test["must_contain"] if kw.lower() not in answer_lower]
    false_positives = [kw for kw in test["must_not_contain"] if kw.lower() in answer_lower]
    
    if not test["must_contain"]:
        keyword_score = 1.0
    else:
        keyword_score = len(hits) / len(test["must_contain"])
    
    penalty = len(false_positives) * 0.2
    final_score = max(0.0, keyword_score - penalty)
    
    passed = final_score >= 0.6 and len(false_positives) == 0
    
    return {
        "score": round(final_score, 2),
        "passed": passed,
        "keywords_found": hits,
        "keywords_missing": misses,
        "false_positives": false_positives,
        "answer_length": len(answer),
        "is_error": answer.startswith("ERROR"),
    }

# ── Report ────────────────────────────────────────────────────────────────────

def generate_report(results: list, repo: str, output_dir: Path):
    """Generate markdown eval report."""
    passed = sum(1 for r in results if r["scoring"]["passed"])
    total = len(results)
    avg_score = sum(r["scoring"]["score"] * r["test"]["weight"] for r in results) / \
                sum(r["test"]["weight"] for r in results)
    
    grade = "A" if avg_score >= 0.9 else "B" if avg_score >= 0.75 else "C" if avg_score >= 0.6 else "F"
    
    lines = [
        "# 🧪 Greptile Eval Report",
        "",
        f"Generated by **greptile-eval** — built by Jafar (github.com/jafar-97/greptile-eval)",
        "",
        f"**Repository:** `{repo}`  ",
        f"**Run Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  ",
        "",
        "---",
        "",
        "## 📊 Summary",
        "",
        f"| Metric | Value |",
        f"|--------|-------|",
        f"| Tests Run | {total} |",
        f"| Tests Passed | {passed}/{total} |",
        f"| Weighted Score | {avg_score:.1%} |",
        f"| Grade | **{grade}** |",
        "",
        "---",
        "",
        "## 🔍 Why This Matters",
        "",
        "Greptile's enterprise customers pay $25K+/yr for AI-powered code understanding.",
        "Without a systematic eval framework, there's no way to know if answers are correct,",
        "or if model updates cause silent regressions. This eval suite provides:",
        "",
        "- **Accuracy scoring** against known ground truth",
        "- **Regression detection** — run on a schedule to catch degradation",
        "- **Category breakdown** — which types of questions fail most",
        "- **Enterprise confidence** — show customers their deployment quality score",
        "",
        "---",
        "",
        "## 📋 Test Results",
        "",
    ]
    
    for r in results:
        s = r["scoring"]
        t = r["test"]
        status = "✅ PASS" if s["passed"] else "❌ FAIL"
        lines += [
            f"### {status} [{t['id']}] {t['category'].upper()}",
            f"**Question:** {t['question']}  ",
            f"**Score:** {s['score']:.0%} | **Weight:** {t['weight']}x",
            "",
            f"**Keywords Found:** {', '.join(s['keywords_found']) if s['keywords_found'] else 'none'}  ",
            f"**Keywords Missing:** {', '.join(s['keywords_missing']) if s['keywords_missing'] else 'none'}  ",
            f"**False Positives:** {', '.join(s['false_positives']) if s['false_positives'] else 'none'}",
            "",
            f"**Answer Preview:** {r['answer'][:200]}{'...' if len(r['answer']) > 200 else ''}",
            "",
            "---",
            "",
        ]
    
    lines += [
        "## 🚀 Next Steps",
        "",
        "- Run this eval on a schedule (daily/weekly) to catch regressions",
        "- Add more test cases specific to your codebase",
        "- Integrate with CI/CD to block deployments if score drops below threshold",
        "",
        "*Built to give Greptile's enterprise customers confidence in their AI code review quality.*",
    ]
    
    report_path = output_dir / "EVAL_REPORT.md"
    with open(report_path, "w") as f:
        f.write("\n".join(lines))
    
    results_path = output_dir / "results.json"
    with open(results_path, "w") as f:
        json.dump({
            "repo": repo,
            "timestamp": datetime.now().isoformat(),
            "summary": {"passed": passed, "total": total, "score": avg_score, "grade": grade},
            "results": results,
        }, f, indent=2)
    
    return report_path, avg_score, grade

# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="greptile-eval: Automated quality evaluation for Greptile API"
    )
    parser.add_argument("repo", help="GitHub repo to evaluate (e.g. Jafar-97/rwx-migrate)")
    parser.add_argument("--branch", default="main", help="Branch to evaluate (default: main)")
    parser.add_argument("--output", default="./eval-output", help="Output directory")
    parser.add_argument("--skip-index", action="store_true", help="Skip indexing (repo already indexed)")
    args = parser.parse_args()

    if not GREPTILE_API_KEY:
        print("❌ GREPTILE_API_KEY not set. Run: export GREPTILE_API_KEY=your_key")
        sys.exit(1)

    print("\n🧪 greptile-eval — Greptile API Quality Evaluator")
    print("=" * 52)
    print(f"   Repo: {args.repo}")
    print(f"   Branch: {args.branch}")
    print(f"   Tests: {len(TEST_SUITE)}")

    if not args.skip_index:
        if not index_repository(args.repo, args.branch):
            sys.exit(1)
        if not wait_for_index(args.repo, args.branch):
            sys.exit(1)
    else:
        print("\n⏭️  Skipping indexing (--skip-index)")

    print(f"\n🔍 Running {len(TEST_SUITE)} evaluation tests...")
    results = []
    for i, test in enumerate(TEST_SUITE, 1):
        print(f"\n   [{i}/{len(TEST_SUITE)}] {test['id']}: {test['question'][:60]}...")
        answer = query_greptile(test["question"], args.repo, args.branch)
        scoring = score_answer(answer, test)
        status = "✅" if scoring["passed"] else "❌"
        print(f"   {status} Score: {scoring['score']:.0%} | Found: {scoring['keywords_found']}")
        results.append({"test": test, "answer": answer, "scoring": scoring})
        time.sleep(2)

    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    report_path, avg_score, grade = generate_report(results, args.repo, out)

    passed = sum(1 for r in results if r["scoring"]["passed"])
    print(f"\n{'='*52}")
    print(f"📊 RESULTS: {passed}/{len(results)} passed | Score: {avg_score:.1%} | Grade: {grade}")
    print(f"📄 Report: {report_path}")
    print(f"📁 JSON:   {out}/results.json")
    print(f"{'='*52}\n")

if __name__ == "__main__":
    main()
