# KYRON — Governed AI Operator Runtime

KYRON ist eine modellunabhängige KI-Steuerungsarchitektur, die mehrere KI-Systeme koordiniert, ihre Ergebnisse überprüft und dem Menschen die Entscheidungshoheit lässt.

KYRON coordinates work across AI models, checks their results and leaves the final decision to a person. This repository demonstrates the read-only part of that architecture. It helps teams review release evidence for AI agents and MCP servers.

## Start here

- **Assurance offer:** [KYRON Agent Assurance](https://kyron-agent-assurance.faekalius345328.chatgpt.site)
- **Read-only runtime:** [MCP endpoint](https://kyron-runtime-public.vercel.app/mcp) · [health check](https://kyron-runtime-public.vercel.app/health)
- **Commercial pilot outline:** [docs/COMMERCIAL_PILOT.md](docs/COMMERCIAL_PILOT.md)
- **Security:** [SECURITY.md](SECURITY.md)
- **Trust model:** [docs/TRUST_MODEL.md](docs/TRUST_MODEL.md)
- **Release history:** [CHANGELOG.md](CHANGELOG.md)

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
