"""Schema 6: SFDMU PCM migration bundle and sandbox deployment contracts."""

from pydantic import BaseModel, Field


class DeploymentStep(BaseModel):
    """Single ordered migration or validation step inside a sandbox deployment."""

    step_order: int
    phase: str
    target_object: str
    operation: str
    record_count: int
    command: str
    rollback_hint: str


class SfdmuDataPlan(BaseModel):
    """Complete generated SFDMU PCM migration package and deployment runbook."""

    bundle_name: str
    estate_name: str
    family_filter: str | None = None
    output_dir: str
    required_org_features: list[str]
    gated_approvals: list[str] = Field(default_factory=list)
    csv_files: dict[str, int]
    export_json: dict[str, object]
    deployment_steps: list[DeploymentStep]
    rollback_plan: list[str]


class DeployExecutionResult(BaseModel):
    """Outcome of a dry-run validation or live `sf sfdmu run` execution."""

    bundle_dir: str
    target_org: str | None = None
    dry_run: bool
    status: str
    validated_files: list[str]
    migrated_entity_ids: list[str] = Field(default_factory=list)
    notes: str = ""
