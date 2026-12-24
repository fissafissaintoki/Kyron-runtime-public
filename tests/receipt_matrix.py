"""Reproduce the public KYRON receipt matrix via local HTTP. No external calls."""
import hashlib
import itertools
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
src = ROOT / "scripts" / "system-architect-mcp"
sys.path.insert(0, str(src))
from app import app, mcp
from starlette.testclient import TestClient
from test_public_mcp_contract import HEADERS, decode


def run():
    rows = []
    with TestClient(app) as client:
        for i, flags in enumerate(itertools.product([False, True], repeat=4)):
            digest, gate, online, approval = flags
            args = dict(receipt_id=f"demo-{i:02}", artifact_sha256=("a" if digest else "z") * 64,
                        quality_gate_status="GREEN" if gate else "RED",
                        endpoint_status="REACHABLE" if online else "UNREACHABLE",
                        owner_approval=approval)
            request = {"jsonrpc": "2.0", "id": i, "method": "tools/call",
                       "params": {"name": "verify_evidence_receipt", "arguments": args}}
            response = client.post("/mcp", headers=HEADERS, json=request)
            response.raise_for_status()
            got = decode(response)["result"]["structuredContent"]
            expected = "DECLARED_FIELDS_PASS" if all(flags) else "DECLARED_FIELDS_BLOCKED"
            match = (got["status"] == expected and len(got["blockers"]) == flags.count(False)
                     and got["receipt_id"] == args["receipt_id"]
                     and got["verification_scope"] == "DECLARED_FIELDS_ONLY")
            rows.append(dict(inputs=args, expected=expected, observed=got, match=match))
    return dict(version=mcp.version, app_sha256=hashlib.sha256((src / "app.py").read_bytes()).hexdigest(),
                matches=sum(r["match"] for r in rows), cases=rows)


if __name__ == "__main__":
    result = run()
    print(json.dumps(result, indent=2))
    if result["matches"] != 16:
        raise SystemExit(1)
