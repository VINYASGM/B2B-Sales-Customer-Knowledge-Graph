"""HippoRAG 2 Personalized PageRank over RLS-authorized subgraphs (1-2 hops, <=25 nodes)."""

from __future__ import annotations

from collections import deque
from typing import Literal

from .contracts import AuthContext, CamelModel, GraphEdgeData, GraphNodeData

MAX_ALLOWED_HOPS = 2
MAX_ALLOWED_NODES = 25


class PprSubgraphResult(CamelModel):
    nodes: list[GraphNodeData]
    edges: list[GraphEdgeData]
    scores: dict[str, float]


def _is_authorized(node: GraphNodeData, auth: AuthContext) -> bool:
    if node.tenant_id is not None and node.tenant_id != auth.tenant_id:
        return False
    if node.territory is not None and auth.territories and not auth.is_admin:
        return node.territory in auth.territories
    return True


def _extract_bounded_hop_subgraph(
    nodes: list[GraphNodeData],
    edges: list[GraphEdgeData],
    seed_ids: list[str],
    auth: AuthContext,
    max_hops: int,
) -> tuple[dict[str, GraphNodeData], list[GraphEdgeData], dict[str, int]]:
    # 1. Pre-retrieval RLS filter BEFORE traversing any neighbor path
    allowed_nodes = {n.id: n for n in nodes if _is_authorized(n, auth)}
    allowed_edges = [e for e in edges if e.source in allowed_nodes and e.target in allowed_nodes]

    adjacency: dict[str, list[str]] = {nid: [] for nid in allowed_nodes}
    for edge in allowed_edges:
        if edge.source != edge.target:
            adjacency[edge.source].append(edge.target)
            adjacency[edge.target].append(edge.source)

    # 2. BFS hop cap from authorized seeds
    hop_map: dict[str, int] = {}
    queue: deque[str] = deque()
    for sid in seed_ids:
        if sid in allowed_nodes and sid not in hop_map:
            hop_map[sid] = 0
            queue.append(sid)

    while queue:
        current = queue.popleft()
        depth = hop_map[current]
        if depth >= max_hops:
            continue
        for nbr in sorted(adjacency.get(current, [])):
            if nbr not in hop_map:
                hop_map[nbr] = depth + 1
                queue.append(nbr)

    bounded_nodes = {nid: allowed_nodes[nid] for nid in hop_map}
    bounded_edges = [e for e in allowed_edges if e.source in bounded_nodes and e.target in bounded_nodes]
    return bounded_nodes, bounded_edges, hop_map


def run_personalized_pagerank(
    *,
    nodes: list[GraphNodeData],
    edges: list[GraphEdgeData],
    seed_ids: list[str],
    auth: AuthContext,
    max_hops: Literal[1, 2] = 2,
    max_nodes: int = MAX_ALLOWED_NODES,
    damping: float = 0.85,
    iterations: int = 30,
) -> PprSubgraphResult:
    """Run deterministic Personalized PageRank over an RLS-filtered, hop- and node-capped subgraph."""
    if max_hops not in (1, 2):
        raise ValueError(f"max_hops must be 1 or 2, got {max_hops}")
    if max_nodes < 1 or max_nodes > MAX_ALLOWED_NODES:
        raise ValueError(f"max_nodes must be between 1 and {MAX_ALLOWED_NODES}, got {max_nodes}")

    bounded_nodes, bounded_edges, _ = _extract_bounded_hop_subgraph(
        nodes=nodes,
        edges=edges,
        seed_ids=seed_ids,
        auth=auth,
        max_hops=max_hops,
    )
    if not bounded_nodes:
        return PprSubgraphResult(nodes=[], edges=[], scores={})

    ordered_ids = sorted(bounded_nodes)
    valid_seeds = [sid for sid in seed_ids if sid in bounded_nodes]
    teleport = {nid: (1.0 / len(valid_seeds) if nid in valid_seeds else 0.0) for nid in ordered_ids}

    neighbors: dict[str, set[str]] = {nid: set() for nid in ordered_ids}
    for edge in bounded_edges:
        if edge.source != edge.target:
            neighbors[edge.source].add(edge.target)
            neighbors[edge.target].add(edge.source)

    scores = dict(teleport)
    for _ in range(iterations):
        next_scores = {nid: (1.0 - damping) * teleport[nid] for nid in ordered_ids}
        dangling_mass = sum(scores[nid] for nid in ordered_ids if not neighbors[nid])
        for nid in ordered_ids:
            nbrs = neighbors[nid]
            if nbrs:
                share = damping * scores[nid] / len(nbrs)
                for nbr in nbrs:
                    next_scores[nbr] += share
        if dangling_mass > 0.0:
            for nid in ordered_ids:
                next_scores[nid] += damping * dangling_mass * teleport[nid]
        scores = next_scores

    ranked_ids = sorted(ordered_ids, key=lambda nid: (-round(scores[nid], 12), nid))[:max_nodes]
    kept_set = set(ranked_ids)
    kept_nodes = [bounded_nodes[nid] for nid in ranked_ids]
    kept_edges = [e for e in bounded_edges if e.source in kept_set and e.target in kept_set]
    kept_scores = {nid: round(scores[nid], 6) for nid in ranked_ids}
    return PprSubgraphResult(nodes=kept_nodes, edges=kept_edges, scores=kept_scores)
