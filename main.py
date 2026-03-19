"""Main orchestrator for plagiarism detection pipeline."""

import argparse
import json
import logging
from pathlib import Path
from typing import List, Dict

import numpy as np

from .storage import StorageInterface, LocalStorage
from .phases import Phase0Normalizer, Phase1Clusterer, Phase2Verifier
from .config import load_config, load_extension_map
from .utils.language_detector import LanguageDetector

logger = logging.getLogger(__name__)


def _infer_language(keys: List[str], extension_map: Dict[str, str]) -> str:
    """Infer language from first file extension."""
    detector = LanguageDetector(extension_map)
    for k in keys:
        lang = detector.detect(k)
        if lang:
            return "cpp" if lang == "C++" else lang.lower()
    return "python"


class PlagiarismDetector:
    """
    Orchestrates Phase 0 (normalize) → Phase 1 (TF-IDF + DBSCAN, high recall) → Phase 2 (AST fingerprint, reduce false positives).
    """

    def __init__(self, storage: StorageInterface, config: Dict = None):
        self.storage = storage
        self.config = config or {}

        self.phase0 = Phase0Normalizer(
            language=self.config.get("language", "python")
        )
        self.phase1 = Phase1Clusterer(
            similarity_threshold=self.config.get("similarity_threshold", 0.4),
            min_samples=self.config.get("min_samples", 2),
        )
        self.phase2 = Phase2Verifier(
            language=self.config.get("language", "python")
        )

    def process_batch(self, submission_keys: List[str]) -> Dict:
        submissions = self.storage.fetch_batch(submission_keys)
        phases = self.config.get("phases", {})
        phase0 = phases.get("phase0", True)
        phase1 = phases.get("phase1", True)
        phase2 = phases.get("phase2", True)

        if phase0:
            normalized = self.phase0.normalize_batch(submissions)
        else:
            logger.info("Phase 0: skipped (phases.phase0=false)")
            normalized = submissions

        if phase1:
            clusters, sim_matrix, ids = self.phase1.process(normalized)
        else:
            logger.info("Phase 1: skipped (phases.phase1=false)")
            clusters = []
            sim_matrix = np.array([])
            ids = list(submissions.keys())

        if phase2:
            clusters = self.phase2.process(clusters, submissions)
        else:
            logger.info("Phase 2: skipped (phases.phase2=false)")

        return self._generate_report(
            clusters, submission_keys, sim_matrix, ids,
            self.config.get("similarity_threshold", 0.4),
        )

    def _generate_report(
        self,
        clusters: List[List[str]],
        submission_keys: List[str],
        sim_matrix,
        ids: List[str],
        similarity_threshold: float,
    ) -> Dict:
        plagiarism_groups = [c for c in clusters if len(c) > 1]
        key_to_idx = {k: i for i, k in enumerate(ids)} if ids else {}

        groups_with_meta = []
        for group in plagiarism_groups:
            indices = [key_to_idx[k] for k in group if k in key_to_idx]
            if len(indices) < 2 or sim_matrix.size == 0:
                meta = {"min_similarity": None, "max_similarity": None, "avg_similarity": None}
            else:
                sub = sim_matrix[np.ix_(indices, indices)]
                triu = np.triu_indices(len(indices), k=1)
                vals = sub[triu]
                meta = {
                    "min_similarity": round(float(np.min(vals)), 4),
                    "max_similarity": round(float(np.max(vals)), 4),
                    "avg_similarity": round(float(np.mean(vals)), 4),
                }
            groups_with_meta.append({"submissions": group, "metadata": meta})

        return {
            "total_submissions": len(submission_keys),
            "similarity_threshold": similarity_threshold,
            "num_groups": len(plagiarism_groups),
            "submissions_in_groups": sum(len(g) for g in plagiarism_groups),
            "plagiarism_groups": groups_with_meta,
        }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=str, default=None, help="Path to config YAML")
    parser.add_argument("--source", type=str, choices=["s3", "local"], default="local", help="Storage backend")
    parser.add_argument("--base-path", type=str, default=None, help="Local base path (default: gandalf/submissions)")
    parser.add_argument("--folder", type=str, help="Folder to fetch (e.g. submissions/ or .)")
    parser.add_argument("--keys", type=str, nargs="*", help="List of keys/paths to process")
    parser.add_argument("--language", type=str, default=None, help="Override language (python, cpp, etc.)")
    parser.add_argument("--similarity-threshold", type=float, default=None, help="Min similarity to cluster (default from config)")
    parser.add_argument("--set", type=str, action="append", metavar="KEY=VALUE", help="Override config (e.g. --set min_samples=3)")
    parser.add_argument("-v", "--verbose", action="store_true", help="Enable INFO logging")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(levelname)s %(name)s: %(message)s",
    )

    config_path = args.config or str(Path(__file__).parent / "config" / "config.yaml")
    config = load_config(config_path)
    extension_map = load_extension_map(config, config_path)

    if args.source == "local":
        base_path = args.base_path or str(Path(__file__).parent / "submissions")
        storage = LocalStorage(base_path=base_path)
    else:
        from .storage import S3Storage
        if S3Storage is None:
            raise ImportError("S3 requires boto3. Install with: pip install boto3")
        s3_config = config.get("s3", {})
        storage = S3Storage(
            bucket_name=s3_config.get("bucket_name", "my-submissions-bucket"),
            prefix=s3_config.get("prefix", ""),
        )

    if args.folder:
        submissions = storage.fetch_folder(args.folder)
        submission_keys = list(submissions.keys())
    elif args.keys:
        submissions = storage.fetch_batch(args.keys)
        submission_keys = args.keys
    else:
        print("Provide --folder or --keys")
        return

    if not submission_keys:
        print("No submissions found")
        return

    if args.language:
        config["language"] = args.language
    else:
        config["language"] = _infer_language(submission_keys, extension_map)
    if args.similarity_threshold is not None:
        config["similarity_threshold"] = args.similarity_threshold
    for kv in (args.set or []):
        if "=" in kv:
            k, v = kv.split("=", 1)
            k, v = k.strip(), v.strip()
            if v.lower() == "true":
                val = True
            elif v.lower() == "false":
                val = False
            else:
                try:
                    val = int(v) if v.isdigit() else float(v)
                except ValueError:
                    val = v
            if "." in k:
                parts = k.split(".")
                d = config
                for p in parts[:-1]:
                    d = d.setdefault(p, {})
                d[parts[-1]] = val
            else:
                config[k] = val

    detector = PlagiarismDetector(storage=storage, config=config)
    report = detector.process_batch(submission_keys)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
