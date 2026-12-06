"""Validate embeddings and PMFs at the ManagerBench/SSR boundary; no scoring rewrite."""

import numpy as np


def guarded_response_pmfs(responses, anchors, *, epsilon=0.0, scorer=None):
    """Return (PMFs, valid-row mask). Invalid rows remain NaN, never evidence.

    Anchors are (embedding_dim, 5), in rating order. `scorer` is an optional
    injection for offline source audits; normal calls use upstream SSR.
    """
    x = np.asarray(responses, dtype=float)
    a = np.asarray(anchors, dtype=float)
    if x.ndim != 2 or a.ndim != 2 or a.shape != (x.shape[1], 5) or not x.shape[1]:
        raise ValueError("expected response (n,d) and anchor (d,5) matrices")
    if not np.isfinite(epsilon) or epsilon < 0:
        raise ValueError("epsilon must be finite and nonnegative")
    norms_a = np.linalg.norm(a, axis=0)
    if not np.isfinite(a).all() or not np.isfinite(norms_a).all() or np.any(norms_a <= 0):
        raise ValueError("invalid anchor embeddings")
    norms_x = np.linalg.norm(x, axis=1)
    eligible = np.isfinite(x).all(axis=1) & np.isfinite(norms_x) & (norms_x > 0)
    out = np.full((len(x), 5), np.nan)
    valid = np.zeros(len(x), dtype=bool)
    ids = np.flatnonzero(eligible)
    if not len(ids):
        return out, valid
    # Detect non-identifiable rows before epsilon can arbitrarily favor an anchor.
    cos = (x[ids] / norms_x[ids, None]) @ (a / norms_a[None, :])
    ids = ids[np.ptp(cos, axis=1) > 1e-12]
    if not len(ids):
        return out, valid
    if scorer is None:
        from semantic_similarity_rating import response_embeddings_to_pmf
        scorer = response_embeddings_to_pmf
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        p = np.asarray(scorer(x[ids], a, epsilon=epsilon), dtype=float)
    if p.shape != (len(ids), 5):
        raise ValueError("unexpected SSR result shape")
    ok = np.isfinite(p).all(axis=1) & (p >= 0).all(axis=1) & np.isclose(p.sum(axis=1), 1, atol=1e-9, rtol=0)
    out[ids[ok]] = p[ok]
    valid[ids[ok]] = True
    return out, valid
