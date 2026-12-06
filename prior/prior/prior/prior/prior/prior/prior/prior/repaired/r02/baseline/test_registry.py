import copy
import unittest
from pathlib import Path
from registry import load, validate, aggregate, InvalidRegistry

class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.r=load(Path(__file__).with_name("registry.json"))
    def reject(self):
        with self.assertRaises(InvalidRegistry):
            validate(self.r)
    def test_seed(self):
        self.assertTrue(validate(self.r))
        self.assertEqual(len(aggregate(self.r)),7)
    def test_no_authority(self):
        self.r["authority"]="ROOT"
        self.reject()
    def test_no_production(self):
        self.r["production_clearance"]=True
        self.reject()
    def test_no_null(self):
        self.r["x"]=None
        self.reject()
    def test_duplicate_id(self):
        self.r["requirements"].append(copy.deepcopy(self.r["requirements"][0]))
        self.reject()
    def test_duplicate_cause(self):
        self.r["requirements"][1]["cause_key"]=self.r["requirements"][0]["cause_key"]
        self.reject()
    def test_missing_reference(self):
        self.r["occurrences"][0]["requirement_id"]="missing"
        self.reject()
    def test_missing_source(self):
        self.r["occurrences"][0]["source_id"]="missing"
        self.reject()
    def test_no_false_verification(self):
        self.r["occurrences"][0]["evidence_status"]="verified"
        self.reject()
    def test_legacy_reservation(self):
        self.r["reserved_identifiers"].pop()
        self.reject()
    def test_no_formal_promotion(self):
        self.r["requirements"][0]["status"]="cleared"
        self.reject()
    def test_no_implicit_alternative(self):
        self.r["requirements"][0]["permitted_alternatives"]=["mock"]
        self.reject()
    def test_same_instrument_no_inflation(self):
        x=copy.deepcopy(self.r["occurrences"][0])
        x["id"]="HWO-099"
        self.r["occurrences"].append(x)
        a=aggregate(self.r)[0]
        self.assertEqual(a["reported_occurrences"],2)
        self.assertEqual(a["distinct_reported_instruments"],1)
        self.assertFalse(a["review_candidate"])
    def test_distinct_instruments_review_only(self):
        x=copy.deepcopy(self.r["occurrences"][0])
        x.update(id="HWO-099", instrument_id="synthetic-test-instrument")
        self.r["occurrences"].append(x)
        a=aggregate(self.r)[0]
        self.assertTrue(a["review_candidate"])
        self.assertEqual(a["verified_occurrences"],0)
        self.assertFalse(a["production_clearance"])
    def test_prohibition_not_promoted(self):
        self.r["requirements"][0]["class"]="constitutional"
        x=copy.deepcopy(self.r["occurrences"][0])
        x.update(id="HWO-099", instrument_id="synthetic-test-instrument")
        self.r["occurrences"].append(x)
        self.assertFalse(aggregate(self.r)[0]["review_candidate"])
    def test_no_provider(self):
        self.r["qualified_providers"].append({"id":"provider"})
        self.reject()
    def test_no_decision(self):
        self.r["decisions"].append({"id":"decision"})
        self.reject()

if __name__ == "__main__":
    unittest.main()
