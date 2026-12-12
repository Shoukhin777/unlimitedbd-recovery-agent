# Created and owned by Shoukhin.
import unittest,json,copy,tempfile
from pathlib import Path
from core import run
E=json.loads(Path(__file__).with_name("example.json").read_text())
class Tests(unittest.TestCase):
    def test_complete(self):
        self.assertEqual(run(E)["results"][-1]["incidents"][0]["state"],"complete")
    def test_approve(self):
        self.assertEqual(run(E)["results"][1]["state"],"approved")
    def test_order(self):
        d=copy.deepcopy(E);d["operations"][2]["step"]="health-verified";self.assertRaises(ValueError,run,d)
    def test_approval_required(self):
        self.assertRaises(ValueError,run,dict(operations=[E["operations"][0],E["operations"][2]]))
    def test_stale(self):
        d=copy.deepcopy(E);d["operations"][3]["at"]=2;self.assertRaises(ValueError,run,d)
    def test_abort(self):
        d=dict(operations=E["operations"][:2]+[dict(action="abort",id="incident-a",at=2)]);self.assertEqual(run(d)["results"][-1]["state"],"aborted")
    def test_persist(self):
        with tempfile.TemporaryDirectory() as d:
            db=str(Path(d)/"s.sqlite");run(dict(operations=E["operations"][:2]),db);self.assertEqual(run(dict(operations=E["operations"][2:]),db)["results"][-1]["incidents"][0]["state"],"complete")
    def test_rollback(self):
        with tempfile.TemporaryDirectory() as d:
            db=str(Path(d)/"s.sqlite");self.assertRaises(ValueError,run,dict(operations=E["operations"][:1]+[dict(action="bad",id="incident-a",at=1)]),db);self.assertEqual(run(dict(operations=[dict(action="list")]),db)["results"][0]["incidents"],[])
