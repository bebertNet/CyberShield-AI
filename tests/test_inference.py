"""Run from project root: python -m unittest discover -s tests -v"""
import json
from pathlib import Path
import unittest

import numpy as np
import pandas as pd

from src.inference import (RAW, MODEL_REL, TEST_REL, read_batch, engineer, prepare, score_batch,
                           load_model, evaluate, classify)
from src.monitoring import summarize

ROOT = Path(__file__).resolve().parents[1]


class FakeEncoder:
    categories_ = [np.array(["tcp"]), np.array(["http"]), np.array(["FIN"]), np.array(["short"])]


class FakeCatPipe:
    named_steps = {"onehot": FakeEncoder()}


class FakePre:
    named_transformers_ = {"cat": FakeCatPipe()}
    transformers_ = [("num", None, []), ("cat", None, ["proto", "service", "state", "duration_band"])]
    def transform(self, frame):
        return np.ones((len(frame), 1))


class FakeModel:
    def predict_proba(self, transformed):
        return np.tile([.2, .8], (len(transformed), 1))


def fake_inputs():
    f = pd.DataFrame({c: [0., 1.] for c in RAW})
    f["proto"] = ["tcp", "udp"]; f["service"] = "http"; f["state"] = "FIN"
    return f


class UnitTests(unittest.TestCase):
    def setUp(self):
        self.f = fake_inputs()
        self.bundle = {"preprocessor": FakePre(), "model": FakeModel()}

    def test_csv_and_extra_labels(self):
        f = self.f.assign(id=[12, 13], attack_cat=["x", "y"], label=[0, 1])
        d, q = prepare(read_batch(f.to_csv(index=False).encode()), self.bundle)
        self.assertNotIn("label", d)
        self.assertNotIn("attack_cat", d)
        self.assertNotIn("id", d)
        self.assertEqual(d.shape[1], 49)
        self.assertEqual(q["ignored_column_count"], 3)

    def test_engineering(self):
        d = engineer(self.f)
        self.assertEqual(d.loc[0,"avg_packet_bytes"], 0)
        self.assertEqual(d.loc[1,"total_bytes"], 2)
        self.assertEqual(d.loc[1,"total_packets"], 2)
        self.assertEqual(d.loc[1,"source_byte_share"], .5)
        self.assertEqual(list(d.duration_band), ["very_short","short"])

    def test_bad_inputs(self):
        with self.assertRaisesRegex(ValueError, "Missing required"):
            prepare(self.f.drop(columns="dur"), self.bundle)
        with self.assertRaisesRegex(ValueError, "Negative"):
            prepare(self.f.assign(dur=-1), self.bundle)
        with self.assertRaisesRegex(ValueError, "Non-numeric"):
            prepare(self.f.assign(dur="bad"), self.bundle)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            read_batch(b"dur,dur\n1,2")
        with self.assertRaises(ValueError):
            read_batch(b"dur\n")

    def test_missing_and_unknown(self):
        f = self.f.assign(dur=[None, 1.])
        scores, q = score_batch(f, self.bundle)
        self.assertEqual(q["missing_or_nonfinite_cells"], 1)
        self.assertEqual(q["unknown_category_cells"]["proto"], 1)
        np.testing.assert_allclose(scores, [.8,.8])

    def test_threshold_and_labels(self):
        s = np.array([.2,.7,.8,.9])
        np.testing.assert_array_equal(classify(s,.8),[0,0,1,1])
        self.assertIsNone(evaluate(pd.DataFrame(index=range(4)),s,.8))
        self.assertFalse(evaluate(pd.DataFrame({"label":[0,2,1,0]}), s,.8)["valid"])
        r = evaluate(pd.DataFrame({"label":[0,1,0,1]}),s,.8)
        self.assertEqual([r["tn"],r["fp"],r["fn"],r["tp"]],[1,1,1,1])
        self.assertEqual(r["fpr"],.5)
        r = evaluate(pd.DataFrame({"label":[1,1,1,1]}),s,.8)
        self.assertIsNone(r["fpr"])
        self.assertIsNone(r["roc_auc"])

    def test_aggregate_snapshot(self):
        result = summarize(np.array([.1,.9]),.8,{},{"model":"XGBoost","artifact_sha256":"demo","versions":{},"threshold":.622},None,.01)
        self.assertEqual(result["records"],2)
        self.assertEqual(result["alert_rate"],.5)
        json.dumps(result,allow_nan=False)
        self.assertNotIn("scores",result)


@unittest.skipUnless((ROOT / MODEL_REL).is_file() and (ROOT / TEST_REL).is_file(),
                     "Local model and official test data required for integration test.")
class LocalIntegrationTest(unittest.TestCase):
    def test_saved_model_official_test(self):
        b, _ = load_model(ROOT)
        f = read_batch((ROOT/TEST_REL).read_bytes())
        score, quality = score_batch(f,b)
        self.assertEqual(len(score),len(f))
        self.assertTrue(np.isfinite(score).all())
        saved = ROOT/"reports/step04/test_predictions.csv.gz"
        if not saved.is_file():
            self.skipTest("No local Step 4 saved predictions for numerical comparison.")
        reference = pd.read_csv(saved)
        np.testing.assert_array_equal(f["id"], reference["id"])
        np.testing.assert_allclose(score,reference["xgboost_score"],rtol=0,atol=1e-5)
        np.testing.assert_array_equal(classify(score,b["threshold"]),reference["xgboost_prediction"])

if __name__ == "__main__":
    unittest.main()
