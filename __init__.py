"""Code Evaluator - Plagiarism Detection System."""

from .main import PlagiarismDetector
from .storage import StorageInterface, LocalStorage
from .phases import Phase0Normalizer, Phase1Clusterer, Phase2Verifier

__all__ = [
    "PlagiarismDetector",
    "StorageInterface",
    "LocalStorage",
    "Phase0Normalizer",
    "Phase1Clusterer",
    "Phase2Verifier",
]
