"""Phase 1: High-recall plagiarism detection using TF-IDF and DBSCAN."""

import logging
from typing import Dict, List
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import DBSCAN
from sklearn.metrics.pairwise import cosine_similarity

logger = logging.getLogger(__name__)


class Phase1Clusterer:
    """
    Clusters similar submissions using TF-IDF and DBSCAN.
    Trade-off: DBSCAN vs AgglomerativeClustering — DBSCAN needs no cluster count,
    handles noise explicitly, and scales better (O(n log n) with indexing).
    """

    def __init__(self, similarity_threshold: float = 0.4, min_samples: int = 2):
        """
        similarity_threshold: Min cosine similarity to cluster (lower = higher recall).
        min_samples: DBSCAN min_samples; 2 = pairs count as clusters.
        """
        self.similarity_threshold = similarity_threshold
        self.min_samples = min_samples

    def compute_similarity(self, normalized_submissions: Dict[str, str]) -> np.ndarray:
        """
        TF-IDF vectorizes normalized code, then computes cosine similarity matrix.
        Complex part: n-grams (e.g. char_wb) can improve code similarity; we use
        word-level tokenization by default; empty docs get zero vector.
        """
        ids = list(normalized_submissions.keys())
        texts = [normalized_submissions[k] or " " for k in ids]

        vectorizer = TfidfVectorizer(
            analyzer="char",
            ngram_range=(3, 5),
            min_df=1,
            max_df=1.0,
        )
        X = vectorizer.fit_transform(texts)
        sim = cosine_similarity(X)
        return sim

    def cluster(self, similarity_matrix: np.ndarray, submission_ids: List[str]) -> List[List[str]]:
        """
        DBSCAN with precomputed distance matrix. Distance = 1 - similarity so that
        similar pairs (high sim) have low distance. eps = 1 - threshold.
        Complex part: DBSCAN labels -1 as noise; we exclude those from clusters.
        """
        distance = 1 - similarity_matrix
        distance = np.clip(distance, 0, None)  # DBSCAN requires non-negative distances
        np.fill_diagonal(distance, 0)  # self-distance must be 0
        eps = 1 - self.similarity_threshold

        clustering = DBSCAN(
            eps=eps,
            min_samples=self.min_samples,
            metric="precomputed",
        )
        labels = clustering.fit_predict(distance)

        clusters: Dict[int, List[str]] = {}
        for idx, label in enumerate(labels):
            if label == -1:
                continue
            clusters.setdefault(int(label), []).append(submission_ids[idx])

        return list(clusters.values())

    def process(self, normalized_submissions: Dict[str, str]) -> tuple:
        """
        Full Phase 1: vectorize, compute similarity, cluster. Returns
        (clusters, similarity_matrix, ids) for report metadata.
        """
        if not normalized_submissions:
            return [], np.array([]), []

        ids = list(normalized_submissions.keys())
        sim = self.compute_similarity(normalized_submissions)
        clusters = self.cluster(sim, ids)
        logger.info("Phase 1: %d submissions -> %d clusters (eps=%.2f, min_samples=%d)",
                    len(ids), len(clusters), 1 - self.similarity_threshold, self.min_samples)
        return clusters, sim, ids
