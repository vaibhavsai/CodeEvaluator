"""Phase 0: Code normalization using per-language codex (no AST)."""

import re
import logging
from typing import Dict

from .codex import get_codex

logger = logging.getLogger(__name__)

STR_PLACEHOLDER = "<STR>"


class Phase0Normalizer:
    """Normalizes code by removing language-specific formatting and standardizing structure."""

    def __init__(self, language: str = "python"):
        """
        Stores the target language and loads its codex (regex patterns, keywords).
        Trade-off: Per-language codex avoids AST cost but identifier canonicalization is heuristic.
        """
        self.language = language
        self._codex = get_codex(language)

    def normalize(self, code: str, submission_id: str = "") -> str:
        """
        Applies codex rules: strip comments/docstrings, normalize whitespace, replace strings,
        optional identifier canonicalization. Complex part: identifier replacement uses regex
        so keywords vs identifiers can be misclassified; we skip known keywords.
        """
        if not code or not code.strip():
            return ""

        text = code

        # 1. Remove docstrings (before comments - docstrings can contain #)
        text = self._codex["docstring"].sub(STR_PLACEHOLDER, text)

        # 2. Remove # comments
        text = self._codex["comment"].sub("", text)

        # 3. Replace string literals with placeholder
        for string_pattern in self._codex["strings"]:
            text = string_pattern.sub(STR_PLACEHOLDER, text)

        # 4. Normalize whitespace: collapse runs, trim lines, single newlines
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r" *\n *", "\n", text)
        text = re.sub(r"\n{2,}", "\n", text)
        text = text.strip()

        # 5. Optional: canonicalize identifiers (var1, var2, ...)
        text = self._canonicalize_identifiers(text)

        return text

    def _canonicalize_identifiers(self, text: str) -> str:
        """
        Replaces identifiers with var1, var2, ... in order of first occurrence.
        Skips keywords. Heuristic: regex-based, may misclassify in edge cases.
        """
        keywords = self._codex["keywords"]
        ident_re = self._codex["identifier"]
        seen: Dict[str, str] = {}
        counter = [0]

        def repl(m: re.Match) -> str:
            name = m.group(1)
            if name in keywords:
                return name
            if name not in seen:
                counter[0] += 1
                seen[name] = f"var{counter[0]}"
            return seen[name]

        return ident_re.sub(repl, text)

    def normalize_batch(self, submissions: Dict[str, str]) -> Dict[str, str]:
        """
        Normalizes each submission independently. Keys preserved; empty/invalid code yields empty string.
        """
        result = {k: self.normalize(v, k) for k, v in submissions.items()}
        empty = sum(1 for v in result.values() if not v.strip())
        logger.info("Phase 0: normalized %d submissions, %d empty", len(result), empty)
        return result
