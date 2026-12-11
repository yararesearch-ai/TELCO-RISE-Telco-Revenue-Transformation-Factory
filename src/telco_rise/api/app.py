"""FastAPI application serving TELCO RISE Control Tower endpoints."""

import os
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from telco_rise import __version__
from telco_rise.agents import AgentWorkforceReport, run_agent_workforce
from telco_rise.api.roi import RoiEstimate, RoiInput, estimate_roi
from telco_rise.architect import generate_target_architecture
from telco_rise.deployment import DEFAULT_BUNDLE_DIR, generate_sfdmu_bundle
from telco_rise.discovery import discover_estate
from telco_rise.equivalence import (
    AssuranceRunResult,
    TelecomScenarioLibraryReport,
    evaluate_telecom_scenario_library,
    run_assurance_suite,
)
from telco_rise.fulfillment import assess_fulfillment_and_coexistence
from telco_rise.innovation import build_digital_migration_twin, list_innovation_packs
from telco_rise.mapping import RevenueCloudMappingPlan, build_mapping_plan
from telco_rise.observability import ExecutionEvent, execution_span, recent_execution_events
from telco_rise.reconciliation import reconcile_contracts_and_billing
from telco_rise.registry import DEFAULT_REGISTRY_PATH, MigrationRegistry
from telco_rise.schemas.architecture import TargetArchitectureSpec
from telco_rise.schemas.deployment import SfdmuDataPlan
from telco_rise.schemas.estate_graph import EstateGraph
from telco_rise.schemas.fulfillment import CoexistenceAssessment, MigrationPattern
from telco_rise.schemas.innovation import DigitalMigrationTwin, InnovationPack
from telco_rise.schemas.reconciliation import ReconciliationReport
from telco_rise.schemas.registry import MigrationState, RegistryRecord
from telco_rise.workshop import CustomerWorkshopPack, generate_customer_workshop_pack

DEFAULT_SNAPSHOT_DIR = "synthetic-data/euroconnect"


def _registry_path() -> Path:
    return Path(os.environ.get("RISE_REGISTRY_DB", str(DEFAULT_REGISTRY_PATH)))


app = FastAPI(
    title="TELCO RISE Control Tower API",
    version=__version__,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def _observability_middleware(request: Request, call_next):
    incoming_trace = request.headers.get("X-Trace-Id")
    op = f"http.{request.method.lower()}.{request.url.path}"
    with execution_span(op, trace_id=incoming_trace) as trace_id:
        response = await call_next(request)
        response.headers["X-Trace-Id"] = trace_id
        return response


class AssureRequest(BaseModel):
    source_dir: str = DEFAULT_SNAPSHOT_DIR
    approved_proposal_ids: list[str] | None = None
    use_registry: bool = True


class RegistrySyncRequest(BaseModel):
    source_dir: str = DEFAULT_SNAPSHOT_DIR
    family: str | None = None


class ApproveRequest(BaseModel):
    entity_id: str
    actor: str = "control-tower-architect"
    comment: str = "Approved via Control Tower"


class BundleRequest(BaseModel):
    source_dir: str = DEFAULT_SNAPSHOT_DIR
    family: str | None = None
    output_dir: str = str(DEFAULT_BUNDLE_DIR)


class AgentsRunRequest(BaseModel):
    source_dir: str = DEFAULT_SNAPSHOT_DIR
    family: str | None = None
    provider: str = "offline"


@app.get("/api/health")
def health() -> dict[str, str]:
    """Health and version probe."""
    return {"status": "ok", "version": __version__}


@app.get("/api/discover", response_model=EstateGraph)
def api_discover(
    source_dir: str = DEFAULT_SNAPSHOT_DIR,
    family: str | None = None,
) -> EstateGraph:
    """Discover a CPQ snapshot and return its dependency graph."""
    try:
        return discover_estate(Path(source_dir), family_filter=family)
    except (FileNotFoundError, NotADirectoryError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/map", response_model=RevenueCloudMappingPlan)
def api_map(
    source_dir: str = DEFAULT_SNAPSHOT_DIR,
    family: str | None = None,
) -> RevenueCloudMappingPlan:
    """Map a CPQ snapshot to TelcoOfferIR and Revenue Cloud PCM."""
    try:
        return build_mapping_plan(Path(source_dir), family_filter=family)
    except (FileNotFoundError, NotADirectoryError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/assure", response_model=AssuranceRunResult)
def api_assure(payload: AssureRequest) -> AssuranceRunResult:
    """Execute canonical quote equivalence checks."""
    approved = set(payload.approved_proposal_ids or [])
    if payload.use_registry:
        reg_path = _registry_path()
        if reg_path.exists():
            approved.update(MigrationRegistry(reg_path).approved_proposal_ids())
    try:
        return run_assurance_suite(Path(payload.source_dir), approved_proposal_ids=approved)
    except (FileNotFoundError, NotADirectoryError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/registry", response_model=list[RegistryRecord])
def api_registry_list(state: MigrationState | None = None) -> list[RegistryRecord]:
    """List Migration Registry records."""
    return MigrationRegistry(_registry_path()).list_records(state=state)


@app.post("/api/registry/sync", response_model=list[RegistryRecord])
def api_registry_sync(payload: RegistrySyncRequest) -> list[RegistryRecord]:
    """Discover, map, and sync an estate into the Migration Registry."""
    try:
        graph = discover_estate(Path(payload.source_dir), family_filter=payload.family)
        plan = build_mapping_plan(Path(payload.source_dir), family_filter=payload.family)
    except (FileNotFoundError, NotADirectoryError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    reg = MigrationRegistry(_registry_path())
    reg.sync_from_graph(graph)
    return reg.sync_from_mapping(plan)


@app.post("/api/registry/approve", response_model=RegistryRecord)
def api_registry_approve(payload: ApproveRequest) -> RegistryRecord:
    """Approve an entity or human-guided rule in the Migration Registry."""
    try:
        return MigrationRegistry(_registry_path()).approve(
            payload.entity_id,
            actor=payload.actor,
            comment=payload.comment,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/roi/estimate", response_model=RoiEstimate)
def api_roi_estimate(payload: RoiInput) -> RoiEstimate:
    """Compute an editable transformation ROI estimate."""
    return estimate_roi(payload)


@app.get("/api/architect", response_model=TargetArchitectureSpec)
def api_architect(
    source_dir: str = DEFAULT_SNAPSHOT_DIR,
    family: str | None = None,
) -> TargetArchitectureSpec:
    """Generate a TM Forum-aligned Target Architecture blueprint."""
    try:
        return generate_target_architecture(Path(source_dir), family_filter=family)
    except (FileNotFoundError, NotADirectoryError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/deployment/bundle", response_model=SfdmuDataPlan)
def api_deployment_bundle(payload: BundleRequest) -> SfdmuDataPlan:
    """Generate an ordered SFDMU PCM migration bundle and deployment runbook."""
    try:
        return generate_sfdmu_bundle(
            Path(payload.source_dir),
            Path(payload.output_dir),
            family_filter=payload.family,
            db_path=_registry_path(),
        )
    except (FileNotFoundError, NotADirectoryError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/fulfillment", response_model=CoexistenceAssessment)
def api_fulfillment(
    source_dir: str = DEFAULT_SNAPSHOT_DIR,
    family: str | None = None,
    pattern: MigrationPattern = MigrationPattern.HYBRID_BRIDGE,
) -> CoexistenceAssessment:
    """Generate DRO decomposition plans, MACD rules, and Hybrid Bridge coexistence checks."""
    try:
        return assess_fulfillment_and_coexistence(
            Path(source_dir),
            family_filter=family,
            pattern=pattern,
        )
    except (FileNotFoundError, NotADirectoryError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/reconciliation", response_model=ReconciliationReport)
def api_reconciliation(source_dir: str = DEFAULT_SNAPSHOT_DIR) -> ReconciliationReport:
    """Reconcile CPQ contracts/assets against billing schedules."""
    try:
        return reconcile_contracts_and_billing(Path(source_dir))
    except (FileNotFoundError, NotADirectoryError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/innovation/packs", response_model=list[InnovationPack])
def api_innovation_packs() -> list[InnovationPack]:
    """List P2 Revenue Innovation migration packs."""
    return list_innovation_packs()


@app.get("/api/twin", response_model=DigitalMigrationTwin)
def api_digital_twin(
    source_dir: str = DEFAULT_SNAPSHOT_DIR,
    family: str | None = None,
) -> DigitalMigrationTwin:
    """Build the living Digital Migration Twin across all studios."""
    try:
        return build_digital_migration_twin(
            Path(source_dir),
            family_filter=family,
            db_path=_registry_path(),
        )
    except (FileNotFoundError, NotADirectoryError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/agents/run", response_model=AgentWorkforceReport)
def api_agents_run(payload: AgentsRunRequest) -> AgentWorkforceReport:
    """Execute the LangGraph Control Tower Agent Workforce."""
    try:
        return run_agent_workforce(
            Path(payload.source_dir),
            family_filter=payload.family,
            db_path=_registry_path(),
            provider=payload.provider,
        )
    except (FileNotFoundError, NotADirectoryError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/observability/events", response_model=list[ExecutionEvent])
def api_observability_events(limit: int = 50) -> list[ExecutionEvent]:
    """Return recent structured execution spans and trace correlation IDs."""
    return recent_execution_events(limit=limit)


@app.get("/api/assurance/library", response_model=TelecomScenarioLibraryReport)
def api_assurance_library(source_dir: str = DEFAULT_SNAPSHOT_DIR) -> TelecomScenarioLibraryReport:
    """Evaluate all 33 §7.2 Telecom Scenario Library checks."""
    try:
        return evaluate_telecom_scenario_library(
            Path(source_dir),
            db_path=_registry_path(),
        )
    except (FileNotFoundError, NotADirectoryError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/workshop", response_model=CustomerWorkshopPack)
def api_workshop_pack(
    source_dir: str = DEFAULT_SNAPSHOT_DIR,
    family: str | None = None,
) -> CustomerWorkshopPack:
    """Generate the §12–§14 Customer Assessment Workshop Pack."""
    try:
        return generate_customer_workshop_pack(
            Path(source_dir),
            family_filter=family,
            db_path=_registry_path(),
        )
    except (FileNotFoundError, NotADirectoryError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


_WEB_BUILD_DIR = Path("apps/web/build")
if _WEB_BUILD_DIR.is_dir():
    app.mount("/", StaticFiles(directory=str(_WEB_BUILD_DIR), html=True), name="web-ui")


def main() -> None:
    """Run the FastAPI server with uvicorn."""
    uvicorn.run("telco_rise.api.app:app", host="127.0.0.1", port=8000, reload=False)
