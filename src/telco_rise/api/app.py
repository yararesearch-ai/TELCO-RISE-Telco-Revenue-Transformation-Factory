"""FastAPI application serving TELCO RISE Control Tower endpoints."""

import os
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from telco_rise import __version__
from telco_rise.api.roi import RoiEstimate, RoiInput, estimate_roi
from telco_rise.discovery import discover_estate
from telco_rise.equivalence import AssuranceRunResult, run_assurance_suite
from telco_rise.mapping import RevenueCloudMappingPlan, build_mapping_plan
from telco_rise.registry import DEFAULT_REGISTRY_PATH, MigrationRegistry
from telco_rise.schemas.estate_graph import EstateGraph
from telco_rise.schemas.registry import MigrationState, RegistryRecord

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


def main() -> None:
    """Run the FastAPI server with uvicorn."""
    uvicorn.run("telco_rise.api.app:app", host="127.0.0.1", port=8000, reload=False)
