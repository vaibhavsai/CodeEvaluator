"""Multi-phase plagiarism detection pipeline."""

from .phase0 import Phase0Normalizer
from .phase1 import Phase1Clusterer
from .phase2 import Phase2Verifier

__all__ = ['Phase0Normalizer', 'Phase1Clusterer', 'Phase2Verifier']
