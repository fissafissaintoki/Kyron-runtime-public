from __future__ import annotations

import ipaddress
import os
import re
from urllib.parse import urlsplit
from typing import Annotated, Literal

from mcp.server import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send


SERVER_INSTRUCTIONS = (
    "KYRON System Architect is a bounded, read-only architecture assistant. "
    "It returns structured guidance from user-supplied inputs only. "
    "It does not access credentials, local files, private KYRON infrastructure, "
    "external providers, or mutable external state. The human remains owner."
    " Do not provide credentials, secrets, personal data, or customer records."
)


# Per-item bounds matter in addition to the array length; input remains data.
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=512)]
NameText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
BodyText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]
DomainText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=253)]


def _public_host(host: str | None) -> bool:
    """Check syntax and reject obvious local/reserved literals; no DNS is queried."""
    if not host or host.endswith("."):
        return False
    try:
        address = ipaddress.ip_address(host)
        return address.is_global and not (address.is_multicast or address.is_reserved)
    except ValueError:
        pass
    if ":" in host or len(host) > 253 or not host.isascii():
        return False
    labels = host.lower().split(".")
    if len(labels) < 2 or labels[-1] in {"local", "internal", "local" + "host", "invalid", "test", "example", "onion"}:
        return False
    return (any(c.isalpha() for c in labels[-1])
            and all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label) for label in labels))


def _valid_declared_mcp_url(value: str) -> bool:
    if any(ord(ch) <= 32 or ord(ch) == 127 for ch in value) or "\\" in value:
        return False
    try:
        url = urlsplit(value)
        port = url.port  # raises for invalid or out-of-range ports
        return (url.scheme.lower() == "https" and _public_host(url.hostname)
                and (port is None or 1 <= port <= 65535)
                and url.username is None and url.password is None
                and "?" not in value and "#" not in value
                and re.fullmatch(r"/(?:[A-Za-z0-9._~-]+/)*mcp/?", url.path) is not None
                and "//" not in url.path and "/../" not in url.path and "/./" not in url.path
                and "%" not in url.path)
    except (ValueError, UnicodeError):
        return False


class _OutputModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ArchitectSystemResult(_OutputModel):
    process_name: str
    objective: str
    owner: Literal["HUMAN_OWNER"]
    mode: Literal["AUDIT_THEN_BUILD"]
    risk_level: Literal["LOW", "MEDIUM", "HIGH"]
    constraints: list[str]
    boundaries: list[str]
    gates: list[str]
    evidence_required: list[str]
    safe_next_step: str


class DiagnoseSystemResult(_OutputModel):
    process_name: str
    status: Literal["MATCH", "GAP"]
    observed_state: str
    expected_state: str
    evidence_count: int
    problem_class: Literal["NONE", "STATE_MISMATCH"]
    missing_evidence: list[str]
    safe_next_step: str


class MCPWorkflowStep(_OutputModel):
    step: int
    action: str
    gate: str


class MCPWorkflowPlanResult(_OutputModel):
    goal: str
    declared_tools: list[str]
    execution: Literal["NOT_EXECUTED"]
    steps: list[MCPWorkflowStep]
    write_status: Literal["OWNER_APPROVAL_REQUIRED", "NO_WRITES_REQUESTED"]


class ProductionManifestResult(_OutputModel):
    service_name: str
    public_mcp_url: str
    auth_mode: Literal["NONE", "OAUTH"]
    external_domains: list[str]
    checks: list[str]
    status: Literal["READY_FOR_EXTERNAL_VERIFICATION", "BLOCKED"]
    blockers: list[str]


class EvidenceReceiptResult(_OutputModel):
    receipt_id: str
    status: Literal["DECLARED_FIELDS_PASS", "DECLARED_FIELDS_BLOCKED"]
    verification_scope: Literal["DECLARED_FIELDS_ONLY"]
    blockers: list[str]


def _annotations() -> ToolAnnotations:
    return ToolAnnotations(
        read_only_hint=True,
        open_world_hint=False,
        destructive_hint=False,
        idempotent_hint=True,
    )


def _hosts() -> list[str]:
    hosts = []
    for key in ("VERCEL_URL", "VERCEL_BRANCH_URL", "VERCEL_PROJECT_PRODUCTION_URL"):
        value = os.getenv(key, "").strip().lower()
        # Platform-supplied exact hosts only; never infer trust from request headers.
        if _public_host(value):
            hosts.append(value)
    return sorted(set(hosts)) if hosts else ["testserver"]


mcp = MCPServer(
    "KYRON System Architect",
    version="1.1.1rc1",
    instructions=SERVER_INSTRUCTIONS,
)


@mcp.tool(
    title="Architect a governed system",
    description="Turn a process objective into a bounded architecture with ownership, controls, gates, evidence, and a safe next step.",
    annotations=_annotations(),
    structured_output=True,
)
def architect_system(
    process_name: NameText,
    objective: BodyText,
    constraints: Annotated[list[ShortText], Field(max_length=20)] = [],
    risk_level: Annotated[str, Field(pattern="^(LOW|MEDIUM|HIGH)$")] = "MEDIUM",
) -> ArchitectSystemResult:
    gates = ["OWNER_GATE", "EVIDENCE_GATE", "QUALITY_GATE"]
    if risk_level == "HIGH":
        gates.insert(1, "RED_TEAM_GATE")
    return {
        "process_name": process_name,
        "objective": objective,
        "owner": "HUMAN_OWNER",
        "mode": "AUDIT_THEN_BUILD",
        "risk_level": risk_level,
        "constraints": constraints,
        "boundaries": [
            "No credential access",
            "No local filesystem access",
            "No external writes",
            "No provider execution",
        ],
        "gates": gates,
        "evidence_required": [
            "Declared inputs",
            "Decision rationale",
            "Verification result",
            "Owner approval for consequential actions",
        ],
        "safe_next_step": "Validate the proposed architecture against the real process before implementation.",
    }


@mcp.tool(
    title="Diagnose a governed system",
    description="Compare user-supplied observed and expected process states and identify a deterministic mismatch class and next check. It does not independently verify evidence.",
    annotations=_annotations(),
    structured_output=True,
)
def diagnose_system(
    process_name: NameText,
    observed_state: BodyText,
    expected_state: BodyText,
    evidence: Annotated[list[ShortText], Field(max_length=30)] = [],
) -> DiagnoseSystemResult:
    status = "MATCH" if observed_state.strip() == expected_state.strip() else "GAP"
    declared_evidence = [item for item in evidence if item.strip()]
    return {
        "process_name": process_name,
        "status": status,
        "observed_state": observed_state,
        "expected_state": expected_state,
        "evidence_count": len(declared_evidence),
        "problem_class": "NONE" if status == "MATCH" else "STATE_MISMATCH",
        "missing_evidence": ["Independent confirmation of the user-declared state and evidence"],
        "safe_next_step": "Verify the declared state and any supplied evidence independently before changing the process.",
    }


@mcp.tool(
    title="Plan a bounded MCP workflow",
    description="Convert a goal and declared tool set into a gated workflow without invoking any tool.",
    annotations=_annotations(),
    structured_output=True,
)
def plan_mcp_workflow(
    goal: BodyText,
    available_tools: Annotated[list[ShortText], Field(min_length=1, max_length=20)],
    write_actions_requested: Annotated[bool, Field(strict=True)] = False,
) -> MCPWorkflowPlanResult:
    return {
        "goal": goal,
        "declared_tools": available_tools,
        "execution": "NOT_EXECUTED",
        "steps": [
            {"step": 1, "action": "Validate inputs and scope", "gate": "INPUT_GATE"},
            {"step": 2, "action": "Select only declared tools", "gate": "TOOL_BOUNDARY"},
            {"step": 3, "action": "Collect evidence", "gate": "EVIDENCE_GATE"},
            {
                "step": 4,
                "action": "Request human approval before consequential writes"
                if write_actions_requested
                else "Return read-only result",
                "gate": "OWNER_GATE" if write_actions_requested else "QUALITY_GATE",
            },
        ],
        "write_status": "OWNER_APPROVAL_REQUIRED" if write_actions_requested else "NO_WRITES_REQUESTED",
    }


@mcp.tool(
    title="Build a production manifest",
    description="Evaluate supplied public MCP deployment metadata and return a readiness manifest without contacting the endpoint.",
    annotations=_annotations(),
    structured_output=True,
)
def build_production_manifest(
    service_name: NameText,
    public_mcp_url: Annotated[str, Field(min_length=1, max_length=500)],
    auth_mode: Annotated[str, Field(pattern="^(NONE|OAUTH)$")] = "NONE",
    external_domains: Annotated[list[DomainText], Field(max_length=20)] = [],
) -> ProductionManifestResult:
    blockers = []
    valid_url = _valid_declared_mcp_url(public_mcp_url)
    if not valid_url:
        blockers.append("Declare a syntactically valid public HTTPS MCP URL without credentials, query, or fragment.")
    valid_domains = [domain for domain in external_domains if _public_host(domain)]
    if len(valid_domains) != len(external_domains):
        blockers.append("External domains must be valid public host declarations.")
    if external_domains and auth_mode != "OAUTH":
        blockers.append("External app connections require user-scoped OAuth.")
    return {
        "service_name": service_name,
        "public_mcp_url": public_mcp_url if valid_url else "[invalid declaration omitted]",
        "auth_mode": auth_mode,
        "external_domains": valid_domains,
        "checks": [
            "Public HTTPS endpoint syntax checked; no DNS, TLS or reachability verified",
            "Streamable HTTP MCP path syntax checked",
            "No shared publisher credentials",
            "Secret redaction required",
            "External initialize/tools-list verification required",
        ],
        "status": "READY_FOR_EXTERNAL_VERIFICATION" if not blockers else "BLOCKED",
        "blockers": blockers,
    }


@mcp.tool(
    title="Validate declared evidence receipt fields",
    description="Validate user-supplied receipt fields deterministically. It does not hash an artifact or reach an endpoint.",
    annotations=_annotations(),
    structured_output=True,
)
def verify_evidence_receipt(
    receipt_id: Annotated[str, Field(min_length=1, max_length=180)],
    artifact_sha256: Annotated[str, Field(min_length=64, max_length=64)],
    quality_gate_status: Annotated[str, Field(pattern="^(GREEN|RED)$")],
    endpoint_status: Annotated[str, Field(pattern="^(REACHABLE|UNREACHABLE)$")],
    owner_approval: Annotated[bool, Field(strict=True)],
) -> EvidenceReceiptResult:
    blockers = []
    if len(artifact_sha256) != 64 or any(ch not in "0123456789abcdefABCDEF" for ch in artifact_sha256):
        blockers.append("Artifact SHA-256 is invalid.")
    if quality_gate_status != "GREEN":
        blockers.append("Quality gate is not GREEN.")
    if endpoint_status != "REACHABLE":
        blockers.append("Endpoint is not REACHABLE.")
    if not owner_approval:
        blockers.append("Human owner approval is missing.")
    return {
        "receipt_id": receipt_id,
        "status": "DECLARED_FIELDS_PASS" if not blockers else "DECLARED_FIELDS_BLOCKED",
        "verification_scope": "DECLARED_FIELDS_ONLY",
        "blockers": blockers,
    }


@mcp.custom_route("/health", methods=["GET"])
async def health(_: Request) -> JSONResponse:
    return JSONResponse(
        {
            "status": "ok",
            "service": "KYRON System Architect",
            "version": mcp.version,
            "mcp_endpoint": "/mcp",
            "public_runtime": True,
        }
    )


MAX_MCP_REQUEST_BYTES = 128 * 1024


class BoundedMCPRequest:
    """Reject oversized request bodies before JSON parsing; preserve SSE responses."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope.get("method") != "POST" or scope.get("path") != "/mcp":
            await self.app(scope, receive, send)
            return
        declared = [value for name, value in scope.get("headers", []) if name.lower() == b"content-length"]
        if len(declared) > 1 or (declared and (not declared[0].isdigit() or len(declared[0]) > 12)):
            await JSONResponse({"error": "Invalid request length"}, 400)(scope, receive, send)
            return
        if declared and int(declared[0]) > MAX_MCP_REQUEST_BYTES:
            await JSONResponse({"error": "Request too large"}, 413)(scope, receive, send)
            return
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            if message["type"] != "http.request":
                await JSONResponse({"error": "Invalid request"}, 400)(scope, receive, send)
                return
            chunk = message.get("body", b"")
            if len(body) + len(chunk) > MAX_MCP_REQUEST_BYTES:
                await JSONResponse({"error": "Request too large"}, 413)(scope, receive, send)
                return
            body.extend(chunk)
            if not message.get("more_body", False):
                break
        if declared and len(body) != int(declared[0]):
            await JSONResponse({"error": "Invalid request length"}, 400)(scope, receive, send)
            return
        emitted = False

        async def replay():
            nonlocal emitted
            if not emitted:
                emitted = True
                return {"type": "http.request", "body": bytes(body), "more_body": False}
            return await receive()

        await self.app(scope, replay, send)


app = mcp.streamable_http_app(
    stateless_http=True,
    transport_security=TransportSecuritySettings(
        allowed_hosts=_hosts(),
        allowed_origins=[],
    ),
)

app.add_middleware(BoundedMCPRequest)
