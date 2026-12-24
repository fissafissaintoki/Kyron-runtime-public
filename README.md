# KYRON — Governed AI Operator Runtime

KYRON ist eine modellunabhängige KI-Steuerungsarchitektur, die mehrere KI-Systeme koordiniert, ihre Ergebnisse überprüft und dem Menschen die Entscheidungshoheit lässt.

KYRON coordinates work across AI models, checks their results and leaves the final decision to a person. This repository demonstrates the read-only part of that architecture. It helps teams review release evidence for AI agents and MCP servers.

## Start here

- **[English case studies and reproducible benchmark](docs/RELEASE_CASES.md)** · See why a green build can still require a human decision. Includes all 16 synthetic cases and the raw results.
- **Assurance offer:** [KYRON Agent Assurance](https://kyron-agent-assurance.faekalius345328.chatgpt.site)
- **Read-only runtime:** [MCP endpoint](https://kyron-runtime-public.vercel.app/mcp) · [health check](https://kyron-runtime-public.vercel.app/health)
- **Commercial pilot outline:** [docs/COMMERCIAL_PILOT.md](docs/COMMERCIAL_PILOT.md)
- **Security:** [SECURITY.md](SECURITY.md)
- **Trust model:** [docs/TRUST_MODEL.md](docs/TRUST_MODEL.md)
- **Release history:** [CHANGELOG.md](CHANGELOG.md)

## Multi-model orchestration and human approval

**How can a team coordinate multiple AI models, catch mistakes and keep the final decision?** In a KYRON workflow, one model drafts a recommendation. A separate reviewer checks it against the original evidence. A person decides whether to approve, request changes or stop. Two models can agree on the same error if both rely on an outdated test report.

### A release check you can reproduce

Suppose a model says *the checks passed, so this version is approved for deployment*. Use [public pull request #13](https://github.com/fissafissaintoki/Kyron-runtime-public/pull/13) to test that claim. The claim is illustrative. The following records are real.

| Question | Public evidence | What it establishes |
| --- | --- | --- |
| Which revision was reviewed? | [Candidate 5f8554d](https://github.com/fissafissaintoki/Kyron-runtime-public/commit/5f8554d816da1ebb66f2e6788ee09b9037e12ce8) | The source to compare with the check runs. |
| What did the tests cover? | [MCP workflow](https://github.com/fissafissaintoki/Kyron-runtime-public/actions/runs/51383089678) | The local HTTP entry point, five read-only tools and manifest hashes passed the recorded checks. |
| What else was checked? | [Release workflow](https://github.com/fissafissaintoki/Kyron-runtime-public/actions/runs/51383089735) | The repository and release verifier passed their checks. |
| What was integrated? | [Merge 174090f](https://github.com/fissafissaintoki/Kyron-runtime-public/commit/174090fa5d4054c5f2f4be2434fbb9028e8eb589) | The merge has its own identifier. A different identifier alone does not establish a change to the tested files. |

**Decision from these records alone: hold deployment.** Compare the artifact to the tested revision and obtain authorization for that artifact. The two green checks alone establish neither the operator's approval nor which version a service is running. This example does not report the current deployment status.

For a real decision, record the proposal, reviewer, evidence links, revision, unresolved issues and the human decision with its time. If the evidence belongs to another build, request a check on the intended build.

**Scope.** The public MCP runtime is a read-only reference. It cannot ship changes or enforce permissions in your infrastructure. Teams must enforce approval where write access is granted. These records document automated tests. They do not demonstrate independent model calls or a complete model and tool audit log.

[Project by Peter Fischer (Operator Fischer)](https://github.com/fissafissaintoki) · [KYRON website](https://kyroncore.de/) · [Release evidence criteria](docs/TRUST_MODEL.md)

## What the public repo demonstrates

- A minimized, read-only MCP runtime for planning and metadata checks.
- Release payload verification against generated manifests.
- Public documentation of the release boundary, trust model, and verification evidence.
- A bounded public reference release: KYRON DJ Operator, a local-first audio application.

This repository is the public presentation and release channel. It does **not** publish KYRON's private implementation, internal prompts, knowledge structures, credentials, or proprietary decision logic. Public visibility is not an open-source license; see [RIGHTS.md](RIGHTS.md) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Principles and limits

- Narrow, declared capability instead of unlimited autonomy.
- Human approval and ownership where accountability is required.
- Evidence and measurable baselines instead of unsupported outcome claims.
- No production/customer data or secrets in public examples.

The public runtime is read-only and does not execute deployments, external writes, or privileged operations. Check its health endpoint for the deployed version before relying on a capability. This repository is not a certification or guarantee of an agent's safety.
