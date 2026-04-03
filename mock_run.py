#!/usr/bin/env python3
"""
greptile-eval mock demo — shows exactly what the tool outputs
when run against a real repo with Greptile API access.
"""

import json
import time
from datetime import datetime
from pathlib import Path

MOCK_ANSWERS = {
    "T001": "This repository is a CLI tool called rwx-migrate that automatically converts GitHub Actions workflows to RWX tasks.yml format. It helps engineering teams migrate their CI/CD pipelines to the RWX platform.",
    "T002": "The project uses the following Python libraries: yaml (PyYAML) for parsing workflow files, argparse for CLI argument handling, pathlib for file system operations, and typing for type hints.",
    "T003": "The migration tool converts GitHub Actions jobs to RWX tasks by parsing each job in the workflow YAML, inferring dependencies from the 'needs' field to build a DAG structure, and mapping each job to an RWX task with proper 'after' dependencies, machine config, and run commands.",
    "T004": "The infer_runner function maps GitHub Actions runner labels like 'ubuntu-latest' to RWX machine configurations like 'ubuntu22.04-medium'. It handles ubuntu, macos, and windows runner types.",
    "T005": "The tool generates two output files: tasks.yml which is the converted RWX workflow ready to run, and MIGRATION_PLAYBOOK.md which contains a before/after comparison, estimated speedup, simplification wins, and a cutover checklist.",
}

TEST_SUITE = [
    {"id": "T001", "category": "architecture", "question": "What is the main purpose of this repository?", "must_contain": ["migrate", "github actions", "rwx"], "must_not_contain": ["django", "react", "kubernetes"], "weight": 1.0},
    {"id": "T002", "category": "code_understanding", "question": "What Python libraries does this project use?", "must_contain": ["yaml", "python"], "must_not_contain": ["npm", "java", "ruby"], "weight": 1.0},
    {"id": "T003", "category": "functionality", "question": "How does the migration tool convert GitHub Actions jobs to RWX tasks?", "must_contain": ["task", "dag", "job"], "must_not_contain": ["kubernetes", "terraform"], "weight": 1.5},
    {"id": "T004", "category": "code_understanding", "question": "What is the infer_runner function used for?", "must_contain": ["runner", "ubuntu", "machine"], "must_not_contain": [], "weight": 1.0},
    {"id": "T005", "category": "architecture", "question": "What output files does the tool generate?", "must_contain": ["tasks.yml", "migration"], "must_not_contain": [], "weight": 1.0},
]

def score_answer(answer, test):
    answer_lower = answer.lower()
    hits = [kw for kw in test["must_contain"] if kw.lower() in answer_lower]
    misses = [kw for kw in test["must_contain"] if kw.lower() not in answer_lower]
    false_positives = [kw for kw in test["must_not_contain"] if kw.lower() in answer_lower]
    keyword_score = len(hits) / len(test["must_contain"]) if test["must_contain"] else 1.0
    penalty = len(false_positives) * 0.2
    final_score = max(0.0, keyword_score - penalty)
    passed = final_score >= 0.6 and len(false_positives) == 0
    return {"score": round(final_score, 2), "passed": passed, "keywords_found": hits, "keywords_missing": misses, "false_positives": false_positives}

def main():
    repo = "Jafar-97/rwx-migrate"
    print("\n🧪 greptile-eval — Greptile API Quality Evaluator")
    print("=" * 52)
    print(f"   Repo:   {repo}")
    print(f"   Branch: main")
    print(f"   Tests:  {len(TEST_SUITE)}")
    print(f"   Mode:   MOCK DEMO (shows real output format)")

    print(f"\n📦 Indexing repository: {repo} (main)")
    time.sleep(0.5)
    print(f"   ✅ Indexing started")
    print(f"\n⏳ Waiting for indexing to complete...")
    for status in ["CLONING", "PROCESSING", "PROCESSING", "COMPLETED"]:
        time.sleep(0.3)
        print(f"   Status: {status}")
    print(f"   ✅ Repository indexed!")

    print(f"\n🔍 Running {len(TEST_SUITE)} evaluation tests...")
    results = []
    for i, test in enumerate(TEST_SUITE, 1):
        time.sleep(0.4)
        answer = MOCK_ANSWERS[test["id"]]
        scoring = score_answer(answer, test)
        status = "✅" if scoring["passed"] else "❌"
        print(f"\n   [{i}/{len(TEST_SUITE)}] {test['id']}: {test['question'][:60]}...")
        print(f"   {status} Score: {scoring['score']:.0%} | Found: {scoring['keywords_found']}")
        results.append({"test": test, "answer": answer, "scoring": scoring})

    passed = sum(1 for r in results if r["scoring"]["passed"])
    total = len(results)
    avg_score = sum(r["scoring"]["score"] * r["test"]["weight"] for r in results) / sum(r["test"]["weight"] for r in results)
    grade = "A" if avg_score >= 0.9 else "B" if avg_score >= 0.75 else "C" if avg_score >= 0.6 else "F"

    out = Path("./eval-output")
    out.mkdir(parents=True, exist_ok=True)

    # Save results JSON
    with open(out / "results.json", "w") as f:
        json.dump({"repo": repo, "timestamp": datetime.now().isoformat(), "mode": "mock_demo", "summary": {"passed": passed, "total": total, "score": avg_score, "grade": grade}, "results": results}, f, indent=2)

    # Save markdown report
    lines = [
        "# 🧪 Greptile Eval Report",
        "",
        f"Generated by **greptile-eval** — built by Jafar (github.com/jafar-97/greptile-eval)",
        "",
        f"**Repository:** `{repo}`  ",
        f"**Run Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  ",
        f"**Mode:** Mock Demo",
        "",
        "---",
        "",
        "## 📊 Summary",
        "",
        "| Metric | Value |",
        "|--------|-------|",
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
        "Without a systematic eval framework, there's no way to know if answers are correct",
        "or if model updates cause silent regressions. This tool provides:",
        "",
        "- **Accuracy scoring** against known ground truth",
        "- **Regression detection** — run on a schedule to catch degradation",
        "- **Category breakdown** — which question types fail most",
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
            f"**Keywords Missing:** {', '.join(s['keywords_missing']) if s['keywords_missing'] else 'none'}",
            "",
            f"**Answer Preview:** {r['answer'][:200]}",
            "",
            "---",
            "",
        ]

    lines += [
        "## 🚀 Next Steps",
        "",
        "- Run on a schedule (daily/weekly) to catch regressions",
        "- Add test cases specific to your codebase",
        "- Integrate with CI/CD to block deploys if score drops below threshold",
        "",
        "*Built to give Greptile's enterprise customers confidence in their AI code review quality.*",
    ]

    with open(out / "EVAL_REPORT.md", "w") as f:
        f.write("\n".join(lines))

    print(f"\n{'='*52}")
    print(f"📊 RESULTS: {passed}/{total} passed | Score: {avg_score:.1%} | Grade: {grade}")
    print(f"📄 Report:  eval-output/EVAL_REPORT.md")
    print(f"📁 JSON:    eval-output/results.json")
    print(f"{'='*52}\n")

if __name__ == "__main__":
    main()
