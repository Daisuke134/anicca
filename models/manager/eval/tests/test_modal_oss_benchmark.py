"""Cost-guard checks for the Modal OSS benchmark entry point (no Modal account needed)."""
import sys
import types
import unittest


def _import_with_stub_modal():
    stub = types.ModuleType('modal')

    class _Img:
        def __getattr__(self, _name):
            return lambda *a, **k: self

    class _App:
        def __init__(self, *_a, **_k):
            pass

        def function(self, **_k):
            return lambda f: f

        def local_entrypoint(self, **_k):
            return lambda f: f

    stub.App = _App
    stub.Image = types.SimpleNamespace(debian_slim=lambda **_k: _Img())
    stub.Volume = types.SimpleNamespace(from_name=lambda *a, **k: types.SimpleNamespace(commit=lambda: None))
    stub.Secret = types.SimpleNamespace(from_name=lambda *a, **k: object())
    sys.modules['modal'] = stub
    try:
        from models.manager.eval import modal_oss_benchmark as m
    finally:
        sys.modules.pop('modal', None)
    return m


class ModalOssBenchmarkGuardTest(unittest.TestCase):
    def setUp(self):
        self.m = _import_with_stub_modal()
        from models.manager.eval.simulator_benchmark import OSS_SIMULATOR_REGISTRY

        self.reg = OSS_SIMULATOR_REGISTRY

    def test_default_run_stays_under_sixty_cents_worst_case(self):
        self.assertLessEqual(self.m.cost_ceiling_usd(len(self.m.DEFAULT_MODELS)), 0.60)

    def test_rejects_too_many_or_unknown_models(self):
        with self.assertRaises(ValueError):
            self.m.validate_models(list(self.reg), self.reg)
        with self.assertRaises(ValueError):
            self.m.validate_models(['not-a-model'], self.reg)
        self.assertEqual(self.m.validate_models([' osim-8b '], self.reg), ['osim-8b'])

    def test_default_models_all_have_transformers_weights(self):
        from models.manager.eval.simulator_benchmark import local_transformers_id

        for name in self.m.DEFAULT_MODELS:
            self.assertTrue(local_transformers_id(name))


if __name__ == '__main__':
    unittest.main()
