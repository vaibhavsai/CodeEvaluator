# Code Evaluator - Plagiarism Detection System

A multi-phase plagiarism detection system for code submissions that processes batches of submissions to identify plagiarized code.

## Architecture

### Components

- **storage/**: Abstract storage interface and implementations
  - `base.py`: StorageInterface with `fetch_file` and `fetch_batch`
  - `s3_storage.py`: S3 implementation; `fetch_folder(prefix)` for batch fetch
  - `local_storage.py`: Local filesystem implementation
- **phases/**: Multi-phase processing pipeline
  - `phase0.py`: Code normalization (per-language codex)
  - `phase1.py`: TF-IDF + DBSCAN clustering (high recall)
  - `phase2.py`: AST fingerprinting (reduce false positives, Python only)
- **utils/**: Language detection, AST utilities
- **config/**: YAML config (S3, extensions, thresholds)
- **submissions/**: Sample submission sets (set1, set2, …)

## How to Run

```bash
# From the project root (this repository)
cd /path/to/CodeEvaluator

# Create venv and install dependencies
python3 -m venv .venv
source .venv/bin/activate   # On Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Run on set1 (20 sample C++ submissions)
python -m gandalf.main --folder set1 -v

# Run on a specific set
python -m gandalf.main --folder set2 -v

# Custom base path (if not using the built-in submissions/ directory)
python -m gandalf.main --base-path /path/to/submissions --folder set1 -v

# Override config from CLI (key=value)
python -m gandalf.main --folder set1 --set similarity_threshold=0.8 --set min_samples=3 -v

# Skip Phase 2 (e.g. for debugging)
python -m gandalf.main --folder set1 --set phases.phase2=false -v

# S3 storage
python -m gandalf.main --source s3 --folder submissions/batch_001/
```

## Submission Layout

By default, submissions are expected under the package's `submissions/` directory, which is resolved
relative to the code and **does not depend on the name of the outer repository folder**.

From the project root, a typical layout looks like:

```
submissions/
├── set1/           # Add two numbers (10 Python files)
├── set2/           # Multiply two numbers (5 Python files)
├── set3/           # Longest Increasing Subsequence (5 Python files)
└── codenet_set/    # 1k Python from Project CodeNet (see scripts/README.md)
```

Run on each set: `--folder set1`, `--folder set2`, `--folder set3`, `--folder codenet_set`

### Fetching 1k submissions from Project CodeNet

```bash
python scripts/download_codenet_submissions.py --download
python -m gandalf.main --folder codenet_set -v
```

## Quickstart

```bash
cd /path/to/CodeEvaluator

python3 -m venv .venv
source .venv/bin/activate   # On Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Run on a built-in sample set
python -m gandalf.main --folder set2 -v

# Or point to your own submissions directory
python -m gandalf.main --base-path /path/to/submissions --folder some_set -v
```

Configuration (`config/config.yaml`) and the default submissions directory (`submissions/`) are
resolved relative to the code itself, so these commands work regardless of what the outer
repository directory is named.

## Output

JSON report:
- `total_submissions`, `similarity_threshold`, `num_groups`, `submissions_in_groups`
- `plagiarism_groups`: list of `{ submissions: [...], metadata: { min_similarity, max_similarity, avg_similarity } }`

## Config

- **phases.phase0 / phase1 / phase2** (default true): Set to false to skip a phase (e.g. `--set phases.phase2=false`).
- **similarity_threshold** (default 0.75): Min cosine similarity to cluster (higher = stricter).
- **min_samples** (default 2): DBSCAN: minimum points to form a cluster. 2 = pairs count; 3 = need at least 3 similar submissions.

## Phase 2 and Non-Python Languages

Phase 2 uses Python's `ast` module to build an AST and fingerprint it. **Only Python has a built-in AST parser** in the standard library. For C++, Java, etc., there is no parser wired in, so Phase 2 **passes through**: it returns the Phase 1 clusters unchanged, without filtering.

**Effectively, Phase 2 is a no-op for non-Python.** It still runs (so the pipeline is consistent), but it does not reduce false positives. All filtering comes from Phase 1. To get AST-based filtering for C++/Java, you would need to add a parser (e.g. tree-sitter, pycparser) and implement fingerprinting for that language.
