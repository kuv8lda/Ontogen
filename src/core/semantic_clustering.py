"""Semantic Clustering (Iteration G)

Automatic clustering of memories via hierarchical clustering.
"""
import logging
from typing import List, Dict, Optional
import numpy as np
from scipy.cluster.hierarchy import linkage, fcluster
from scipy.spatial.distance import pdist

logger = logging.getLogger(__name__)


class SemanticClusterer:
    """Hierarchical clustering of semantic embeddings."""
    
    def __init__(self, method: str = "ward", metric: str = "euclidean"):
        """
        Args:
            method: Linkage method (ward, average, complete)
            metric: Distance metric (euclidean, cosine)
        """
        self.method = method
        self.metric = metric
        self.linkage_matrix = None
        self.labels = None
    
    def fit(self, embeddings: np.ndarray, n_clusters: Optional[int] = None,
            distance_threshold: Optional[float] = None) -> np.ndarray:
        """Fit clustering model.
        
        Args:
            embeddings: Array of embeddings (N, D)
            n_clusters: Number of clusters (if None, use distance_threshold)
            distance_threshold: Distance threshold for clustering
            
        Returns:
            Cluster labels (N,)
        """
        if len(embeddings) < 2:
            return np.zeros(len(embeddings), dtype=int)
        
        # Compute linkage matrix
        self.linkage_matrix = linkage(embeddings, method=self.method, metric=self.metric)
        
        # Determine clusters
        if n_clusters is not None:
            self.labels = fcluster(self.linkage_matrix, n_clusters, criterion='maxclust')
        elif distance_threshold is not None:
            self.labels = fcluster(self.linkage_matrix, distance_threshold, criterion='distance')
        else:
            # Auto-determine using elbow method
            n_clusters = self._auto_determine_clusters(embeddings)
            self.labels = fcluster(self.linkage_matrix, n_clusters, criterion='maxclust')
        
        logger.info("semantic_clustering.fit", extra={
            "n_samples": len(embeddings),
            "n_clusters": len(np.unique(self.labels)),
            "method": self.method
        })
        
        return self.labels
    
    def _auto_determine_clusters(self, embeddings: np.ndarray) -> int:
        """Auto-determine optimal number of clusters."""
        n = len(embeddings)
        # Simple heuristic: sqrt(n/2)
        return max(2, int(np.sqrt(n / 2)))
    
    def get_cluster_centers(self, embeddings: np.ndarray) -> Dict[int, np.ndarray]:
        """Get cluster centroids.
        
        Args:
            embeddings: Original embeddings
            
        Returns:
            Dict mapping cluster_id to centroid
        """
        if self.labels is None:
            return {}
        
        centers = {}
        for cluster_id in np.unique(self.labels):
            mask = self.labels == cluster_id
            centers[cluster_id] = np.mean(embeddings[mask], axis=0)
        
        return centers
    
    def get_cluster_sizes(self) -> Dict[int, int]:
        """Get size of each cluster.
        
        Returns:
            Dict mapping cluster_id to size
        """
        if self.labels is None:
            return {}
        
        unique, counts = np.unique(self.labels, return_counts=True)
        return dict(zip(unique, counts))


class MemoryClusterManager:
    """Manages clustering of memory points."""
    
    def __init__(self, min_cluster_size: int = 3):
        self.min_cluster_size = min_cluster_size
        self.clusterer = SemanticClusterer()
        self.clusters: Dict[int, List[str]] = {}
        self.point_to_cluster: Dict[str, int] = {}
    
    def cluster_memories(self, points_data: List[Dict],
                        n_clusters: Optional[int] = None) -> Dict[int, List[str]]:
        """Cluster memory points.
        
        Args:
            points_data: List of dicts with point_id and embedding
            n_clusters: Optional number of clusters
            
        Returns:
            Dict mapping cluster_id to list of point_ids
        """
        if len(points_data) < self.min_cluster_size:
            logger.warning("semantic_clustering.insufficient_points", extra={
                "count": len(points_data),
                "min": self.min_cluster_size
            })
            return {0: [p['point_id'] for p in points_data]}
        
        # Extract embeddings
        embeddings = np.array([p['embedding'] for p in points_data])
        point_ids = [p['point_id'] for p in points_data]
        
        # Fit clustering
        labels = self.clusterer.fit(embeddings, n_clusters=n_clusters)
        
        # Build clusters
        self.clusters = {}
        self.point_to_cluster = {}
        
        for point_id, label in zip(point_ids, labels):
            cluster_id = int(label)
            if cluster_id not in self.clusters:
                self.clusters[cluster_id] = []
            self.clusters[cluster_id].append(point_id)
            self.point_to_cluster[point_id] = cluster_id
        
        return self.clusters
    
    def get_cluster_for_point(self, point_id: str) -> Optional[int]:
        """Get cluster ID for a point."""
        return self.point_to_cluster.get(point_id)
    
    def get_points_in_cluster(self, cluster_id: int) -> List[str]:
        """Get all points in a cluster."""
        return self.clusters.get(cluster_id, [])
    
    def get_cluster_summary(self) -> Dict:
        """Get summary statistics.
        
        Returns:
            Dict with cluster statistics
        """
        sizes = self.clusterer.get_cluster_sizes()
        
        return {
            "n_clusters": len(self.clusters),
            "n_points": sum(sizes.values()),
            "avg_cluster_size": np.mean(list(sizes.values())) if sizes else 0,
            "min_cluster_size": min(sizes.values()) if sizes else 0,
            "max_cluster_size": max(sizes.values()) if sizes else 0
        }
