"""
Per-language codex: regex patterns and keyword sets for Phase 0 normalization.
Trade-off: Regex vs AST — regex is fast but fragile (nested strings, edge cases);
we use language-specific patterns to improve accuracy without full parsing.
"""

import re
from typing import Dict

# Python keywords (identifiers to exclude from canonicalization)
PYTHON_KEYWORDS = frozenset({
    "False", "None", "True", "and", "as", "assert", "async", "await", "break",
    "class", "continue", "def", "del", "elif", "else", "except", "finally",
    "for", "from", "global", "if", "import", "in", "is", "lambda", "nonlocal",
    "not", "or", "pass", "raise", "return", "try", "while", "with", "yield",
})

# Regex patterns for Python
PYTHON_CODEX = {
    "comment": re.compile(r"#.*$", re.MULTILINE),
    "docstring_triple": re.compile(r'"""[\s\S]*?"""|\'\'\'[\s\S]*?\'\'\''),
    "string_single": re.compile(r"'([^'\\]|\\.)*'"),
    "string_double": re.compile(r'"([^"\\]|\\.)*"'),
    "identifier": re.compile(r"\b([a-zA-Z_][a-zA-Z0-9_]*)\b"),
}

# C++ keywords
CPP_KEYWORDS = frozenset({
    "auto", "break", "case", "catch", "class", "const", "continue", "default",
    "delete", "do", "else", "enum", "extern", "false", "for", "goto", "if",
    "inline", "namespace", "new", "nullptr", "operator", "private", "protected",
    "public", "return", "sizeof", "static", "struct", "switch", "template",
    "this", "throw", "true", "try", "typedef", "typename", "using", "virtual",
    "void", "volatile", "while", "int", "main", "char", "double", "float",
    "long", "short", "signed", "unsigned", "bool", "cin", "cout", "endl",
    "std", "include", "iostream",
})

# C++ patterns: block comment first, then line comment, then strings
CPP_CODEX = {
    "comment_block": re.compile(r"/\*[\s\S]*?\*/"),
    "comment_line": re.compile(r"//.*$", re.MULTILINE),
    "string_double": re.compile(r'"([^"\\]|\\.)*"'),
    "string_single": re.compile(r"'([^'\\]|\\.)*'"),
    "identifier": re.compile(r"\b([a-zA-Z_][a-zA-Z0-9_]*)\b"),
}


def get_codex(language: str) -> Dict:
    """
    Returns codex (patterns, keywords) for the given language.
    Extensible: add more languages by adding new codex dicts.
    """
    lang = language.lower()
    if lang == "python":
        return {
            "keywords": PYTHON_KEYWORDS,
            "comment": PYTHON_CODEX["comment"],
            "docstring": PYTHON_CODEX["docstring_triple"],
            "strings": [PYTHON_CODEX["string_single"], PYTHON_CODEX["string_double"]],
            "identifier": PYTHON_CODEX["identifier"],
        }
    if lang in ("cpp", "c++", "c"):
        return {
            "keywords": CPP_KEYWORDS,
            "comment": CPP_CODEX["comment_line"],
            "docstring": CPP_CODEX["comment_block"],
            "strings": [CPP_CODEX["string_double"], CPP_CODEX["string_single"]],
            "identifier": CPP_CODEX["identifier"],
        }
    raise ValueError(f"Unsupported language: {language}")
