"""Read-only candidate registry validation and aggregation. No authority conferred."""
import json
import math
import re
from pathlib import Path

class InvalidRegistry(ValueError):
    pass

def require(ok, message):
    if not ok:
        raise InvalidRegistry(message)

def unique(rows, field):
    values = [r[field] for r in rows]
    require(all(isinstance(x, str) and x.strip() for x in values), "empty identifier")
    require(len(set(values)) == len(values), "duplicate " + field)
    return set(values)

def no_none(value):
    if value is None:
        return False
    if isinstance(value, dict):
        return all(no_none(x) for x in value.values())
    if isinstance(value, list):
        return all(no_none(x) for x in value)
    return True

def exact(obj, fields):
    require(type(obj) is dict and set(obj) == set(fields.split()), "invalid object shape: " + fields)

def text_fields(obj, fields):
    for key in fields.split():
        value = obj[key]
        require(type(value) is str and bool(value.strip()), "invalid text: " + key)

def list_fields(obj, fields):
    for key in fields.split():
        require(type(obj[key]) is list, "invalid list: " + key)

def texts(values, nonempty=False):
    require(type(values) is list and (not nonempty or bool(values)), "invalid text list")
    require(all(type(v) is str and bool(v.strip()) for v in values), "invalid text list member")

def shape(r):
    exact(r, "schema_version registry_id posture authority production_clearance source reserved_identifiers subsystems requirements occurrences decisions qualified_providers")
    text_fields(r, "schema_version registry_id posture authority")
    require(r["registry_id"] == "hardwall-registry", "registry identity")
    list_fields(r, "reserved_identifiers subsystems requirements occurrences decisions qualified_providers")
    s = r["source"]
    exact(s, "id filename sha256 evidence_status project version")
    text_fields(s, "id filename sha256 evidence_status project version")
    require(re.fullmatch(r"[0-9a-f]{64}", s["sha256"]) is not None, "source digest shape")
    require(s["evidence_status"] == "reported_not_independently_verified", "source evidence ceiling")
    for x in r["reserved_identifiers"]:
        exact(x, "id status"); text_fields(x, "id status")
    for x in r["subsystems"]:
        exact(x, "id name status providers"); text_fields(x, "id name status"); list_fields(x, "providers")
    for x in r["requirements"]:
        exact(x, "id cause_key class required_capability candidate_subsystem status existing_provider permitted_alternatives qualification_status unresolved_conditions")
        text_fields(x, "id cause_key class required_capability candidate_subsystem status existing_provider qualification_status")
        list_fields(x, "permitted_alternatives"); texts(x["unresolved_conditions"], True)
    for x in r["occurrences"]:
        exact(x, "id requirement_id instrument_id instrument_version observed_status source_id source_lines evidence_status affected_scope")
        text_fields(x, "id requirement_id instrument_id instrument_version observed_status source_id source_lines evidence_status affected_scope")

def validate(r):
    shape(r)
    require(r["schema_version"] == "0.1.0", "unsupported version")
    require(r["posture"] == "accounting_only", "invalid posture")
    require(r["authority"] == "NONE_CONFERRED" and r["production_clearance"] is False,
            "registry cannot grant authority")
    require(r["decisions"] == [] and r["qualified_providers"] == [],
            "decision and provider qualification not implemented")
    reserved = unique(r["reserved_identifiers"], "id")
    require({"HARDWALL-001", "HARDWALL-002"} <= reserved, "legacy reservation missing")
    subs = unique(r["subsystems"], "id")
    reqs = unique(r["requirements"], "id")
    unique(r["requirements"], "cause_key")
    occs = unique(r["occurrences"], "id")
    groups = [reserved, subs, reqs, occs]
    require(sum(map(len, groups)) == len(set.union(*groups)), "identifier collision")
    for x in r["reserved_identifiers"]:
        require(x["status"] == "SENTINEL_DEFINITION_NOT_IMPORTED", "legacy state not imported")
    for x in r["subsystems"]:
        require(x["id"].startswith("HWS-C") and x["status"] == "candidate" and x["providers"] == [],
                "subsystem qualification unsupported")
    for x in r["requirements"]:
        require(x["id"].startswith("HWR-C") and x["status"] == "candidate", "formal hardwall state unsupported")
        require(x["class"] in {"capability","trust","environment","authorization","constitutional","interface","composition","local_defect"}, "unknown class")
        require(x["candidate_subsystem"] in subs, "missing subsystem reference")
        require(x["existing_provider"] == "SENTINEL_UNRESOLVED" and x["qualification_status"] == "not_established", "provider qualification unsupported")
        require(x["permitted_alternatives"] == [], "alternatives require separate authorization")
        require(bool(x["required_capability"].strip()) and bool(x["unresolved_conditions"]), "unresolved scope missing")
    for x in r["occurrences"]:
        require(x["requirement_id"] in reqs, "missing requirement reference")
        require(x["source_id"] == r["source"]["id"], "unknown source")
        require(x["evidence_status"] == "reported_not_independently_verified", "evidence qualification unsupported")
        require(x["observed_status"] in {"reported_outstanding","reported_unqualified"}, "invalid observation status")
        require(all(isinstance(x[k], str) and x[k].strip() for k in ("instrument_id","instrument_version","source_lines","affected_scope")), "occurrence provenance missing")
    return True

def aggregate(r):
    validate(r)
    out = []
    for req in sorted(r["requirements"], key=lambda x:x["id"]):
        occurrences = [x for x in r["occurrences"] if x["requirement_id"] == req["id"]]
        instruments = sorted({x["instrument_id"] for x in occurrences})
        out.append({"requirement_id":req["id"],"subsystem_id":req["candidate_subsystem"],
                    "reported_occurrences":len(occurrences),"distinct_reported_instruments":len(instruments),
                    "instrument_ids":instruments,"verified_occurrences":0,
                    "review_candidate":len(instruments)>=2 and req["class"] not in {"constitutional","authorization"},
                    "authority":"NONE_CONFERRED","production_clearance":False})
    return out

def load(path):
    def unique_keys(pairs):
        result = {}
        for k,v in pairs:
            require(k not in result, "duplicate JSON key")
            result[k]=v
        return result
    def reject_constant(value):
        raise InvalidRegistry("nonstandard JSON constant: " + value)
    def finite_float(value):
        result = float(value)
        require(math.isfinite(result), "nonfinite JSON number")
        return result
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique_keys,
                          parse_constant=reject_constant, parse_float=finite_float)
    except (ValueError, RecursionError) as exc:
        if isinstance(exc, InvalidRegistry):
            raise
        raise InvalidRegistry("invalid JSON: " + str(exc)) from exc

if __name__ == "__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("registry", nargs="?", default=str(Path(__file__).with_name("registry.json")))
    args=parser.parse_args()
    try:
        print(json.dumps(aggregate(load(args.registry)), indent=2))
    except (ValueError, KeyError, TypeError, AttributeError, OSError) as exc:
        parser.exit(2, "REJECTED: " + str(exc) + "\n")
