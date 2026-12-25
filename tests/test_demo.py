import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cptx_mock_demo import (GaussianProcess, Simulator, expected_improvement,
                            pca_2d, plate, run_optimisation, true_response)
from cptx_mock_demo.simulator import WELLS


class TestSimulator(unittest.TestCase):
    def test_plate_is_384_unique_wells(self):
        wells = plate()
        self.assertEqual(len(wells), 384)
        self.assertEqual(WELLS, 384)
        self.assertEqual(len({w.label for w in wells}), 384)
        self.assertTrue(all(0 <= w.x <= 1 and 0 <= w.y <= 1 for w in wells))

    def test_deterministic_per_seed(self):
        a, b = Simulator(seed=3), Simulator(seed=3)
        self.assertEqual([a.measure(w) for w in plate()[:20]],
                         [b.measure(w) for w in plate()[:20]])

    def test_optimum_is_interior(self):
        best = max(plate(), key=lambda w: true_response(w.x, w.y))
        self.assertTrue(0 < best.row < 15 and 0 < best.col < 23)


class TestOptimizer(unittest.TestCase):
    def test_gp_recovers_training_points(self):
        gp = GaussianProcess()
        X = [(0.1, 0.1), (0.5, 0.5), (0.9, 0.2)]
        y = [0.2, 0.9, 0.4]
        gp.fit(X, y)
        for xi, yi in zip(X, y):
            mean, std = gp.predict(xi)
            self.assertAlmostEqual(mean, yi, delta=0.05)
            self.assertLess(std, 0.1)

    def test_ei_rewards_uncertainty_and_mean(self):
        self.assertGreater(expected_improvement(0.9, 0.2, 0.8), 0)
        self.assertGreater(expected_improvement(0.8, 0.3, 0.8),
                           expected_improvement(0.8, 0.01, 0.8))
        self.assertEqual(expected_improvement(0.5, 0.0, 0.8), 0.0)

    def test_pca_shape_and_centring(self):
        sim = Simulator(seed=1)
        feats = [sim.synthetic_features(w) for w in plate()[::16]]
        pcs = pca_2d(feats)
        self.assertEqual(len(pcs), len(feats))
        self.assertAlmostEqual(sum(p[0] for p in pcs) / len(pcs), 0, delta=1e-6)

    def test_run_converges_and_is_deterministic(self):
        r1 = run_optimisation(rounds=8, batch=6, seed=7)
        r2 = run_optimisation(rounds=8, batch=6, seed=7)
        self.assertEqual(r1["history"], r2["history"])
        bests = [h["best_value"] for h in r1["history"]]
        self.assertEqual(bests, sorted(bests))          # monotone best-so-far
        self.assertGreater(bests[-1], bests[0] + 0.25)  # real improvement
        # Finds (near-)optimum while measuring a minority of the plate.
        self.assertGreaterEqual(r1["history"][-1]["best_true"],
                                r1["true_optimum_value"] - 0.08)
        self.assertLess(r1["measured_total"], 384 // 2)
        self.assertEqual(len(r1["predicted_by_round"]), 9)


if __name__ == "__main__":
    unittest.main()
