# Can two AI reviewers agree and still miss a release blocker?

**KYRON System Architect** is a read-only MCP server by Peter Fischer (Operator Fischer). These English examples show where human approval fits into multi-model orchestration and what a machine check can actually prove. All inputs here are synthetic.

## Case 1 · A green build without an approver

Two reviewers see a green quality gate and an available service. Both recommend shipping. The release manager asks who approved this particular package.

Try case **demo-14** in the [recorded results](receipt_matrix.json). The digest has valid syntax, the gate is green and the endpoint is declared reachable. The approval flag is false. The tool returns `DECLARED_FIELDS_BLOCKED` with one reason for stopping. A team can use that result to request a human review before continuing.

## Case 2 · An approved release with a service outage

In **demo-13**, the approval flag is true and the build is green. The declared endpoint is unreachable. The result still blocks. Before shipping, get a current service check tied to the intended destination. The read-only tool cannot do this for you.

## Case 3 · The counterexample that passes

In **demo-15**, every declaration passes. The digest is simply the letter a repeated 64 times. No artifact was supplied. This is a useful limit to see in practice. A pass establishes field consistency. It cannot establish artifact identity, prove who clicked approve or authorize a deployment.

For an example using actual GitHub records see the [English evidence review](../README.md#multi-model-orchestration-and-human-approval) and the [German walkthrough](https://kyroncore.de/ki-orchestrierung.html).

## Benchmark · 24 December 2026

We exercised the public tool through an in-process HTTP client. Four binary variables give 16 combinations. The expected rule requires all four conditions. We checked the decision, blocker count, receipt ID and scope.

| Measure | Observed |
| --- | ---: |
| Distinct synthetic cases | 16 |
| Cases matching the expected rule | 16 |
| Blocked cases | 15 |
| Passing cases | 1 |
| Cases with missing approval that passed | 0 of 8 |
| Independent local process runs with identical JSON | 2 of 2 |

This is a deterministic contract benchmark. It measures neither language-model accuracy, ranking in AI search, production uptime nor server-side enforcement. The examples describe human workflows. No model was asked to review a release during this benchmark.

### Reproduce locally

Tested with Python 3.12.16 and MCP 2.0.0. Use a clean checkout containing this guide. The [runtime source](https://github.com/fissafissaintoki/Kyron-runtime-public/blob/90e7177fe58e76ec6423a53d5ae831adaaa87b14/scripts/system-architect-mcp/app.py) is pinned for comparison. The script runs offline after dependencies are installed.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install './scripts/system-architect-mcp[test]'
output=$(mktemp)
.venv/bin/python tests/receipt_matrix.py > "$output"
cmp docs/receipt_matrix.json "$output"
```

[Benchmark script](../tests/receipt_matrix.py) · [Raw JSON](receipt_matrix.json) · [Trust model](TRUST_MODEL.md)

Recorded JSON SHA-256 `41370fa17bc27b048e758a049c84f939e3d36e269536d93466784354b90ae75a`.
