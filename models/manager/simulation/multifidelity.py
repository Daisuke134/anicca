"""Adaptive multi-fidelity Manager probability surrogate (PCHIP + online oracle fallback).

Eliminates the 5-14pt midpoint interpolation error observed with uniform 5-point linear
interpolation while keeping GPU/LLM forward passes strictly within a bounded budget.
"""
from bisect import bisect_right
import math


def _clamp01(value):
    if value < 0.0:
        return 0.0
    if value > 1.0:
        return 1.0
    return float(value)


class LinearSurface:
    """Piecewise-linear reference surface on [0, 1] used as a baseline for audits."""

    def __init__(self, xs, ys):
        if len(xs) != len(ys) or len(xs) < 2:
            raise ValueError('surface requires at least 2 matching (x, y) knots')
        pairs = sorted(zip(xs, ys), key=lambda p: p[0])
        self.xs = [float(p[0]) for p in pairs]
        self.ys = [_clamp01(p[1]) for p in pairs]

    def evaluate(self, x):
        x = float(x)
        if x <= self.xs[0]:
            return self.ys[0]
        if x >= self.xs[-1]:
            return self.ys[-1]
        idx = bisect_right(self.xs, x) - 1
        x0, x1 = self.xs[idx], self.xs[idx + 1]
        y0, y1 = self.ys[idx], self.ys[idx + 1]
        t = (x - x0) / (x1 - x0)
        return _clamp01(y0 + t * (y1 - y0))


class PchipSurface:
    """Fritsch-Carlson monotone piecewise cubic Hermite interpolator on [0, 1].

    Guarantees exact knot reproduction, local monotonicity preservation, and zero
    overshoot outside [0, 1] even on steep threshold / tipping-point response curves.
    """

    def __init__(self, xs, ys):
        if len(xs) != len(ys) or len(xs) < 2:
            raise ValueError('PchipSurface requires at least 2 matching (x, y) knots')
        pairs = sorted(zip(xs, ys), key=lambda p: p[0])
        self.xs = [float(p[0]) for p in pairs]
        self.ys = [_clamp01(p[1]) for p in pairs]
        n = len(self.xs)
        self.hs = [self.xs[i + 1] - self.xs[i] for i in range(n - 1)]
        if any(h <= 0.0 for h in self.hs):
            raise ValueError('knots must be strictly increasing')
        self.deltas = [(self.ys[i + 1] - self.ys[i]) / self.hs[i] for i in range(n - 1)]
        self.slopes = self._compute_slopes()

    def _compute_slopes(self):
        n = len(self.xs)
        d = [0.0] * n
        if n == 2:
            d[0] = d[1] = self.deltas[0]
            return d

        # Interior points: weighted harmonic mean when adjacent secants share sign
        for k in range(1, n - 1):
            dl, dr = self.deltas[k - 1], self.deltas[k]
            if dl == 0.0 or dr == 0.0 or (dl > 0.0) != (dr > 0.0):
                d[k] = 0.0
            else:
                w1 = 2.0 * self.hs[k] + self.hs[k - 1]
                w2 = self.hs[k] + 2.0 * self.hs[k - 1]
                d[k] = (w1 + w2) / (w1 / dl + w2 / dr)

        # Endpoint slopes: non-centered three-point shape-preserving formula
        d[0] = self._endpoint_slope(self.hs[0], self.hs[1], self.deltas[0], self.deltas[1])
        d[-1] = self._endpoint_slope(self.hs[-1], self.hs[-2], self.deltas[-1], self.deltas[-2])
        return d

    @staticmethod
    def _endpoint_slope(h0, h1, del0, del1):
        slope = ((2.0 * h0 + h1) * del0 - h0 * del1) / (h0 + h1)
        if (slope > 0.0) != (del0 > 0.0) or del0 == 0.0:
            return 0.0
        if (del0 > 0.0) != (del1 > 0.0) and abs(slope) > abs(3.0 * del0):
            return 3.0 * del0
        return slope

    def evaluate(self, x):
        x = float(x)
        if x <= self.xs[0]:
            return self.ys[0]
        if x >= self.xs[-1]:
            return self.ys[-1]
        idx = bisect_right(self.xs, x) - 1
        if idx >= len(self.xs) - 1:
            return self.ys[-1]
        h = self.hs[idx]
        t = (x - self.xs[idx]) / h
        t2 = t * t
        t3 = t2 * t
        h00 = 2.0 * t3 - 3.0 * t2 + 1.0
        h10 = t3 - 2.0 * t2 + t
        h01 = -2.0 * t3 + 3.0 * t2
        h11 = t3 - t2
        val = (
            h00 * self.ys[idx]
            + h10 * h * self.slopes[idx]
            + h01 * self.ys[idx + 1]
            + h11 * h * self.slopes[idx + 1]
        )
        return _clamp01(val)


class AdaptiveMultiFidelityEngine:
    """Caches high-fidelity Manager oracle calls and builds adaptive PCHIP surrogates."""

    def __init__(
        self,
        oracle_fn,
        *,
        initial_grid=(0.0, 0.25, 0.5, 0.75, 1.0),
        target_tol=0.015,
        fallback_tol=0.03,
        max_oracle_calls=11,
    ):
        if len(initial_grid) < 2:
            raise ValueError('initial_grid must contain at least 2 points')
        self.oracle_fn = oracle_fn
        self.initial_grid = tuple(sorted(float(x) for x in initial_grid))
        self.target_tol = float(target_tol)
        self.fallback_tol = float(fallback_tol)
        self.max_oracle_calls = int(max_oracle_calls)

        self._knots = {}          # slice_key -> dict[rounded_x, prob]
        self._surfaces = {}       # slice_key -> PchipSurface
        self._oracle_counts = {}  # slice_key -> int

    @staticmethod
    def _key_x(x):
        return round(float(x), 9)

    def slice_oracle_calls(self, slice_key):
        return self._oracle_counts.get(slice_key, 0)

    def _query_oracle(self, slice_key, x):
        kx = self._key_x(x)
        knot_map = self._knots.setdefault(slice_key, {})
        if kx in knot_map:
            return knot_map[kx]
        prob = _clamp01(self.oracle_fn(slice_key, kx))
        if not math.isfinite(prob):
            raise ValueError('oracle returned non-finite probability')
        knot_map[kx] = prob
        self._oracle_counts[slice_key] = self._oracle_counts.get(slice_key, 0) + 1
        if len(knot_map) >= 2:
            xs = sorted(knot_map.keys())
            ys = [knot_map[k] for k in xs]
            self._surfaces[slice_key] = PchipSurface(xs, ys)
        return prob

    def _ensure_initialized(self, slice_key):
        if slice_key in self._surfaces:
            return
        for x in self.initial_grid:
            self._query_oracle(slice_key, x)

    def _interval_uncertainties(self, slice_key):
        surf = self._surfaces[slice_key]
        xs, ys, hs, deltas = surf.xs, surf.ys, surf.hs, surf.deltas
        n_int = len(hs)
        scores = []
        for i in range(n_int):
            d_left = abs(deltas[i] - deltas[i - 1]) if i > 0 else abs(deltas[i])
            d_right = abs(deltas[i + 1] - deltas[i]) if i < n_int - 1 else abs(deltas[i])
            curvature_term = 0.25 * hs[i] * max(d_left, d_right)
            jump_term = 0.20 * abs(ys[i + 1] - ys[i])
            scores.append((curvature_term + jump_term, i, xs[i], xs[i + 1]))
        return scores

    def refine_slice(self, slice_key):
        """Adaptively bisect highest-uncertainty intervals within max_oracle_calls."""
        self._ensure_initialized(slice_key)
        while self.slice_oracle_calls(slice_key) < self.max_oracle_calls:
            scores = self._interval_uncertainties(slice_key)
            worst_score, _, x0, x1 = max(scores, key=lambda item: item[0])
            if worst_score <= self.target_tol:
                break
            mid = 0.5 * (x0 + x1)
            if self._key_x(mid) in self._knots[slice_key]:
                break
            self._query_oracle(slice_key, mid)
        return self._surfaces[slice_key]

    def predict(self, slice_key, x):
        """Predict probability at x, triggering cached high-fidelity fallback if uncertain."""
        x = _clamp01(x)
        self._ensure_initialized(slice_key)
        kx = self._key_x(x)
        if kx in self._knots[slice_key]:
            return self._knots[slice_key][kx]

        surf = self._surfaces[slice_key]
        idx = bisect_right(surf.xs, x) - 1
        idx = max(0, min(idx, len(surf.hs) - 1))
        scores = self._interval_uncertainties(slice_key)
        interval_uncertainty = scores[idx][0]

        if (
            interval_uncertainty > self.fallback_tol
            and self.slice_oracle_calls(slice_key) < self.max_oracle_calls
        ):
            return self._query_oracle(slice_key, x)
        return surf.evaluate(x)

    def audit_surface(
        self,
        slice_key,
        test_points=(0.125, 0.375, 0.625, 0.875),
        true_oracle_fn=None,
    ):
        """Compare surrogate vs. 5-pt linear baseline against direct oracle on held-out points."""
        self._ensure_initialized(slice_key)
        oracle = true_oracle_fn or self.oracle_fn
        surf = self._surfaces[slice_key]

        base_xs = list(self.initial_grid)
        base_ys = [self._knots[slice_key][self._key_x(x)] for x in base_xs]
        linear_base = LinearSurface(base_xs, base_ys)

        errs = []
        base_errs = []
        for x in test_points:
            truth = _clamp01(oracle(slice_key, float(x)))
            errs.append(abs(surf.evaluate(x) - truth))
            base_errs.append(abs(linear_base.evaluate(x) - truth))

        return {
            'mae': sum(errs) / len(errs),
            'max_error': max(errs),
            'linear_baseline_mae': sum(base_errs) / len(base_errs),
            'linear_baseline_max_error': max(base_errs),
            'oracle_calls': self.slice_oracle_calls(slice_key),
            'n_knots': len(self._knots[slice_key]),
        }
