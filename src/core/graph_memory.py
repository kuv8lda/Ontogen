"""Sparse graph memory for fast neighbor lookup (T-MEMORY-010).

Uses scipy.sparse.csr_matrix to store only k nearest neighbors per node.
Reduces memory from O(N²) to O(N×k) and search from O(N) to O(k).

Week 2 features: get_path, find_clusters, get_central_nodes, incremental update.
"""
import numpy as np
from scipy.sparse import csr_matrix, lil_matrix
from scipy.sparse.csgraph import connected_components, shortest_path
from typing import List, Optional, Tuple, Set
from collections import deque
import logging

logger = logging.getLogger(__name__)


class GraphMemory:
    """Sparse adjacency matrix for memory connections."""
    
    def __init__(self, k_neighbors: int = 10):
        self.k_neighbors = k_neighbors
        self.adjacency: Optional[csr_matrix] = None
        self.embeddings: List[np.ndarray] = []
        self.memory_ids: List[str] = []
        self._needs_rebuild = True
    
    def add_memory(self, memory_id: str, embedding: np.ndarray) -> None:
        """Add memory to graph."""
        self.embeddings.append(embedding)
        self.memory_ids.append(memory_id)
        self._needs_rebuild = True
    
    def build_graph(self) -> None:
        """Build sparse adjacency matrix with k-NN."""
        n = len(self.embeddings)
        if n < 2:
            self.adjacency = csr_matrix((n, n))
            self._needs_rebuild = False
            return
        
        adj = lil_matrix((n, n))
        
        for i, emb_i in enumerate(self.embeddings):
            distances = []
            for j, emb_j in enumerate(self.embeddings):
                if i != j:
                    dist = np.linalg.norm(emb_i - emb_j)
                    distances.append((j, dist))
            
            distances.sort(key=lambda x: x[1])
            for j, dist in distances[:self.k_neighbors]:
                weight = 1.0 / (1.0 + dist)
                adj[i, j] = weight
        
        self.adjacency = adj.tocsr()
        self._needs_rebuild = False
        
        sparsity = 1.0 - (self.adjacency.nnz / (n * n))
        logger.info(f"graph_memory.built: n={n}, edges={self.adjacency.nnz}, sparsity={sparsity:.4f}")
    
    def get_neighbors(self, memory_id: str, max_neighbors: Optional[int] = None) -> List[Tuple[str, float]]:
        """Get connected memories (O(k) not O(N)!)."""
        if self._needs_rebuild:
            self.build_graph()
        
        try:
            idx = self.memory_ids.index(memory_id)
        except ValueError:
            return []
        
        row = self.adjacency.getrow(idx)
        neighbor_indices = row.nonzero()[1]
        weights = row.data
        
        neighbors = [(self.memory_ids[i], w) for i, w in zip(neighbor_indices, weights)]
        neighbors.sort(key=lambda x: x[1], reverse=True)
        
        if max_neighbors:
            neighbors = neighbors[:max_neighbors]
        
        return neighbors
    
    def get_memory_stats(self) -> dict:
        """Return graph statistics."""
        if self._needs_rebuild:
            self.build_graph()
        
        n = len(self.memory_ids)
        if n == 0 or self.adjacency is None:
            return {"nodes": 0, "edges": 0, "sparsity": 0.0}
        
        edges = self.adjacency.nnz
        total_possible = n * n
        sparsity = 1.0 - (edges / total_possible) if total_possible > 0 else 0.0
        
        return {
            "nodes": n,
            "edges": edges,
            "sparsity": round(sparsity, 4),
            "avg_degree": round(edges / n, 2) if n > 0 else 0.0,
            "memory_saved_kb": round((total_possible - edges) * 8 / 1024, 1)
        }
    
    def get_path(self, start_id: str, end_id: str, max_length: int = 10) -> Optional[List[str]]:
        """Find shortest path between two memories (BFS)."""
        if self._needs_rebuild:
            self.build_graph()
        
        try:
            start_idx = self.memory_ids.index(start_id)
            end_idx = self.memory_ids.index(end_id)
        except ValueError:
            return None
        
        if start_idx == end_idx:
            return [start_id]
        
        visited = {start_idx}
        queue = deque([(start_idx, [start_idx])])
        
        while queue:
            current_idx, path = queue.popleft()
            
            if len(path) > max_length:
                continue
            
            row = self.adjacency.getrow(current_idx)
            neighbor_indices = row.nonzero()[1]
            
            for neighbor_idx in neighbor_indices:
                if neighbor_idx == end_idx:
                    result_path = path + [neighbor_idx]
                    return [self.memory_ids[i] for i in result_path]
                
                if neighbor_idx not in visited:
                    visited.add(neighbor_idx)
                    queue.append((neighbor_idx, path + [neighbor_idx]))
        
        return None
    
    def find_clusters(self, min_size: int = 2) -> List[List[str]]:
        """Find connected components (memory clusters)."""
        if self._needs_rebuild:
            self.build_graph()
        
        n = len(self.memory_ids)
        if n == 0:
            return []
        
        n_components, labels = connected_components(
            csgraph=self.adjacency,
            directed=False,
            return_labels=True
        )
        
        clusters = [[] for _ in range(n_components)]
        for idx, label in enumerate(labels):
            clusters[label].append(self.memory_ids[idx])
        
        return [c for c in clusters if len(c) >= min_size]
    
    def get_central_nodes(self, top_k: int = 5) -> List[Tuple[str, float]]:
        """Get most connected memories (degree centrality)."""
        if self._needs_rebuild:
            self.build_graph()
        
        n = len(self.memory_ids)
        if n == 0:
            return []
        
        degrees = np.array(self.adjacency.sum(axis=1)).flatten()
        centrality = degrees / (n - 1) if n > 1 else degrees
        
        top_indices = np.argsort(centrality)[::-1][:top_k]
        return [(self.memory_ids[i], float(centrality[i])) for i in top_indices]
    
    def update_incremental(self, memory_id: str, embedding: np.ndarray) -> None:
        """Add memory and update graph incrementally (no full rebuild)."""
        new_idx = len(self.embeddings)
        self.embeddings.append(embedding)
        self.memory_ids.append(memory_id)
        
        if self.adjacency is None or new_idx == 0:
            self._needs_rebuild = True
            return
        
        n = new_idx + 1
        new_adj = lil_matrix((n, n))
        new_adj[:new_idx, :new_idx] = self.adjacency
        
        distances = []
        for j, emb_j in enumerate(self.embeddings[:-1]):
            dist = np.linalg.norm(embedding - emb_j)
            distances.append((j, dist))
        
        distances.sort(key=lambda x: x[1])
        for j, dist in distances[:self.k_neighbors]:
            weight = 1.0 / (1.0 + dist)
            new_adj[new_idx, j] = weight
            new_adj[j, new_idx] = weight
        
        self.adjacency = new_adj.tocsr()
        self._needs_rebuild = False
        
        logger.debug(f"graph_memory.incremental_update: id={memory_id}, total_nodes={n}")
