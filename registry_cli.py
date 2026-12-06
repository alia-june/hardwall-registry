"""R08 read-only CLI. No dispatch, writes, network or trust decisions."""
import argparse
import json
import sys
from pathlib import Path
import baseline_guard as guard
from composition_registry import compose

def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ledger',type=Path,default=guard.BASE_DIRECTORY/'prior/DECISION_LEDGER.json')
    parser.add_argument('--expected-head',default='SENTINEL_NO_REFERENCE')
    options = parser.parse_args(arguments)
    try:
        raw=guard.bounded_read(options.ledger,2097152)
        report=compose(raw,options.expected_head)
        print(json.dumps(report,sort_keys=True,ensure_ascii=True,allow_nan=False))
        return 0
    except (ValueError,OSError,TypeError,KeyError,AttributeError,RecursionError) as error:
        # Do not echo supplied content or local paths in refusal receipts.
        print(json.dumps(dict(status='REFUSED',authority='NONE_CONFERRED',production_clearance=False)),file=sys.stderr)
        return 2

if __name__=='__main__':
    raise SystemExit(main())
