"""API behavior and tracking checks without sharing benchmark data or artifacts."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import shutil

from fastapi.testclient import TestClient
from api import create_app
from src.deployment import read_config
from src.inference import TEST_REL
from test_inference import fake_inputs, FakePre, FakeModel


PACKAGE = Path(__file__).resolve().parents[1]


def fake_loader(root):
    return {"preprocessor": FakePre(), "model": FakeModel()}, {
        "model": "XGBoost", "threshold": .622, "artifact_sha256": "a"*64,
        "raw_feature_count":42, "versions":{"test":"synthetic fake"},
    }


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root/"configs").mkdir()
        self.conf = self.root/"configs/deployment.toml"
        shutil.copy(PACKAGE/"configs/deployment.toml",self.conf)
        self.conf.write_text(self.conf.read_text().replace("max_upload_mib = 64","max_upload_mib = 1"))
        (self.root/TEST_REL).parent.mkdir()
        self.frame = fake_inputs().assign(label=[0,1])
        self.frame.to_csv(self.root/TEST_REL,index=False)
        self.client = TestClient(create_app(self.root,self.conf,loader=fake_loader))
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)

    def test_health_and_docs(self):
        self.assertEqual(self.client.get("/health").json()["status"],"ready")
        self.assertEqual(self.client.get("/docs").status_code,200)
        model=self.client.get("/v1/model").json()
        self.assertEqual(model["raw_feature_count"],42)
        self.assertEqual(model["default_threshold"],.622)
        self.assertEqual(len(model["config_sha256"]),64)

    def test_local_batch_and_tracking(self):
        response=self.client.post("/v1/predict/local")
        self.assertEqual(response.status_code,200,response.text)
        r=response.json()["run"]
        self.assertEqual(r["records"],2)
        self.assertEqual(r["predicted_anomalous"],2)
        self.assertEqual(r["threshold_mode"],"saved_validation")
        self.assertEqual(r["evaluation"]["recall"],1)
        alternate=self.client.post("/v1/predict/local?threshold=0.9").json()["run"]
        self.assertEqual(alternate["predicted_anomalous"],0)
        self.assertEqual(alternate["threshold_mode"],"simulation")
        runs=self.client.get("/v1/runs").json()["runs"]
        self.assertEqual(len(runs),2)
        self.assertNotEqual(r["run_id"],alternate["run_id"])
        self.assertEqual(runs[0]["applied_threshold"],.9)
        self.assertTrue((self.root/"runs/deployment_runs.sqlite3").is_file())
        self.assertNotIn("scores",runs[0])
        self.assertNotIn("labels",runs[0])
        self.assertNotIn("filename",runs[0])

    def test_upload_schema_and_limits(self):
        raw=self.frame.to_csv(index=False).encode()
        r=self.client.post("/v1/predict/csv",content=raw,headers={"Content-Type":"text/csv"})
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(r.json()["run"]["records"],2)
        self.assertEqual(self.client.post("/v1/predict/csv",content=raw).status_code,415)
        self.assertEqual(self.client.post("/v1/predict/csv",content=b"wrong\n1",headers={"Content-Type":"text/csv"}).status_code,422)
        self.assertEqual(self.client.post("/v1/predict/csv",content=b"x"*(1048577),headers={"Content-Type":"text/csv"}).status_code,413)
        self.assertEqual(self.client.post("/v1/predict/local?threshold=1.5").status_code,422)
        self.assertEqual(len(self.client.get("/v1/runs").json()["runs"]),1)

    def test_missing_local_dataset(self):
        (self.root/TEST_REL).unlink()
        self.assertEqual(self.client.post("/v1/predict/local").status_code,404)
        self.assertEqual(self.client.get("/v1/runs").json()["runs"],[])

    def test_invalid_config(self):
        self.conf.write_text(self.conf.read_text().replace("max_rows = 100000","max_rows = 100001"))
        with self.assertRaises(ValueError):
            read_config(self.conf)


if __name__ == "__main__":
    unittest.main()
