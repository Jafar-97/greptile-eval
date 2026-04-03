# greptile-eval 🧪

Automated quality evaluation framework for the Greptile API.

Greptile's enterprise customers pay $25K+/yr for AI-powered code understanding. Without a systematic eval framework, there's no way to know if answers are correct or if model updates cause silent regressions.

**greptile-eval** solves this by running a test suite of questions against any indexed repo, scoring answers against known ground truth, and generating a quality report.

## What it does

- Indexes any GitHub repo via Greptile API
- Runs a configurable test suite of natural language questions
- Scores answers against ground truth keywords
- Detects false positives and missing concepts
- Generates a markdown report + JSON results
- Weighted scoring by question category
- Can be scheduled to catch regressions automatically

## Demo output
```
🧪 greptile-eval — Greptile API Quality Evaluator
====================================================
   Repo:   Jafar-97/rwx-migrate
   Branch: main
   Tests:  5

📦 Indexing repository...
   ✅ Repository indexed!

🔍 Running 5 evaluation tests...

   [1/5] T001: What is the main purpose of this repository?...
   ✅ Score: 100% | Found: ['migrate', 'github actions', 'rwx']

   [2/5] T002: What Python libraries does this project use?...
   ✅ Score: 100% | Found: ['yaml', 'python']

   [3/5] T003: How does the migration tool convert GitHub Actions jobs...
   ✅ Score: 100% | Found: ['task', 'dag', 'job']

   [4/5] T004: What is the infer_runner function used for?...
   ✅ Score: 100% | Found: ['runner', 'ubuntu', 'machine']

   [5/5] T005: What output files does the tool generate?...
   ✅ Score: 100% | Found: ['tasks.yml', 'migration']

====================================================
📊 RESULTS: 5/5 passed | Score: 100.0% | Grade: A
====================================================
```

## Usage
```bash
export GREPTILE_API_KEY=your_key
export GITHUB_TOKEN=your_token
python3 eval.py owner/repo
```

Run the mock demo (no API key needed):
```bash
python3 mock_run.py
```

## Requirements
```bash
pip3 install requests
```

---
Built by Jafar — Cincinnati, OH
