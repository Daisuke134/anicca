"""Optional SSR audit; run in the authorized SSR environment."""
import unittest
import importlib.util
import os
import hashlib
from pathlib import Path

try:
    import numpy as np
except ImportError:
    np = None

if np is not None:
    from ssr_guard import guarded_response_pmfs


def upstream_scorer():
    # For air-gapped audits allow an unchanged, pinned upstream compute.py only.
    source = os.environ.get("SSR_COMPUTE_PATH")
    if source:
        p = Path(source)
        raw = p.read_bytes()
        blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        if blob != "e7f2d2ba249a891b75259b4944f2fdd3af298ea5":
            raise ValueError("upstream compute.py blob mismatch")
        spec = importlib.util.spec_from_file_location("ssr_upstream_compute", p)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.response_embeddings_to_pmf
    from semantic_similarity_rating import response_embeddings_to_pmf
    return response_embeddings_to_pmf


@unittest.skipIf(np is None, "optional NumPy unavailable")
class TestSSRGuard(unittest.TestCase):
    def setUp(self):
        try:
            self.score = upstream_scorer()
        except ImportError:
            self.score = None

    def require_upstream(self):
        if self.score is None:
            self.skipTest("official SSR dependency unavailable")

    def test_valid_exact_passthrough(self):
        self.require_upstream()
        x = np.array([[1,0,0,0,0], [0,0,0,1,0]], dtype=float)
        a = np.eye(5)
        p, valid = guarded_response_pmfs(x,a,scorer=self.score)
        np.testing.assert_array_equal(p,self.score(x,a))
        self.assertTrue(valid.all())

    def test_ambiguous_and_zero_fail_closed(self):
        self.require_upstream()
        x=np.array([[1,1,1,1,1],[0,0,0,0,0],[0,0,0,0,1],[np.nan,0,0,0,1]])
        for epsilon in (0,1e-3):
            p,valid=guarded_response_pmfs(x,np.eye(5),epsilon=epsilon,scorer=self.score)
            np.testing.assert_array_equal(valid,[False,False,True,False])
            self.assertTrue(np.isnan(p[~valid]).all())

    def test_invalid_anchor(self):
        a=np.eye(5); a[:,0]=0
        with self.assertRaises(ValueError):
            guarded_response_pmfs(np.eye(5),a,scorer=self.score)

    def test_bad_upstream_output(self):
        p,v=guarded_response_pmfs(np.eye(5),np.eye(5),scorer=lambda *a,**kw: np.full((5,5),0.3))
        self.assertFalse(v.any()); self.assertTrue(np.isnan(p).all())

    def test_empty_and_bad_shapes(self):
        p,v=guarded_response_pmfs(np.empty((0,5)),np.eye(5),scorer=self.score)
        self.assertEqual(p.shape,(0,5)); self.assertEqual(v.size,0)
        with self.assertRaises(ValueError):
            guarded_response_pmfs(np.eye(5),np.eye(4),scorer=self.score)
        with self.assertRaises(ValueError):
            guarded_response_pmfs(np.eye(5),np.eye(5),epsilon=-1,scorer=self.score)
