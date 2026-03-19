"""Phase 2: AST fingerprinting to eliminate false positives from Phase 1."""

import ast
import hashlib
import logging
from typing import Dict, List, Any

logger = logging.getLogger(__name__)


class Phase2Verifier:
    """
    Filters Phase 1 clusters by AST structural similarity. Submissions with
    matching AST fingerprints are true positives; others are dropped.
    Trade-off: AST is expensive but gives semantic equivalence (reordering,
    variable renames, some structural changes).
    """

    def __init__(self, language: str = "python"):
        """
        Currently supports Python only. AST fingerprinting requires a parser
        per language (e.g. tree-sitter for multi-language).
        """
        self.language = language

    def fingerprint_ast(self, code: str, submission_id: str = "") -> str:
        """
        Builds AST, normalizes (canonicalize names), serializes structure, hashes.
        Complex part: we recursively visit nodes, replace names with varN to get
        structure-only representation; then hash for fast comparison.
        """
        try:
            tree = ast.parse(code)
        except SyntaxError:
            return ""

        parts: List[str] = []

        def visit(node: Any) -> None:
            name = type(node).__name__
            parts.append(f"({name}")
            for field, value in ast.iter_fields(node):
                if field in ("lineno", "col_offset", "end_lineno", "end_col_offset"):
                    continue
                if isinstance(value, ast.AST):
                    visit(value)
                elif isinstance(value, list):
                    for item in value:
                        if isinstance(item, ast.AST):
                            visit(item)
                elif isinstance(value, str) and field in ("id", "attr", "name"):
                    parts.append("_")  # canonicalize identifiers
            parts.append(")")

        visit(tree)

        s = "".join(parts)
        return hashlib.sha256(s.encode()).hexdigest()

    def filter_clusters(
        self,
        clusters: List[List[str]],
        submissions: Dict[str, str],
    ) -> List[List[str]]:
        """
        For each Phase 1 cluster, keeps only submissions that share an AST
        fingerprint with at least one other in the cluster. Eliminates
        false positives (similar text but different structure).
        For non-Python languages, passes through clusters (no AST filtering).
        """
        if self.language.lower() not in ("python",):
            logger.info("Phase 2: non-Python, passing through clusters (no AST filter)")
            return clusters

        result: List[List[str]] = []

        for cluster in clusters:
            if len(cluster) < 2:
                continue

            fp_to_ids: Dict[str, List[str]] = {}
            for sid in cluster:
                code = submissions.get(sid, "")
                fp = self.fingerprint_ast(code, sid)
                if fp:
                    fp_to_ids.setdefault(fp, []).append(sid)

            # Keep only fingerprints with 2+ submissions
            for ids in fp_to_ids.values():
                if len(ids) >= 2:
                    result.append(ids)

        logger.info("Phase 2: %d clusters -> %d groups (AST fingerprint filter)", len(clusters), len(result))
        return result

    def process(
        self,
        clusters: List[List[str]],
        submissions: Dict[str, str],
    ) -> List[List[str]]:
        """
        Full Phase 2: filter clusters by AST fingerprint. Returns only
        groups that are structurally similar (true positives).
        """
        return self.filter_clusters(clusters, submissions)
