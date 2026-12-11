"""Assessor for SFI Managed Package -> Industries Core + Standard OmniStudio Runtime (Spec 019)."""

from pydantic import BaseModel

from telco_rise.discovery.loader import EstateSnapshot


class OmniRuntimeItem(BaseModel):
    """Single SFI managed-package or OmniStudio component runtime readiness check."""

    component_id: str
    component_name: str
    component_type: str
    active: bool
    runtime_disposition: str
    target_core_capability: str
    notes: str = ""


class SfiCoreRuntimeReport(BaseModel):
    """Assessment report for SFI Managed Package -> Core Communications Cloud Runtime."""

    estate_name: str
    managed_catalog_count: int
    total_omnistudio_components: int
    active_components_to_migrate: int
    retire_candidates_count: int
    recommended_strategy: str
    prerequisite_checks: list[str]
    items: list[OmniRuntimeItem]


def assess_sfi_managed_to_core_runtime(snapshot: EstateSnapshot) -> SfiCoreRuntimeReport:
    """Evaluate SFI managed-package artifacts for Core + Standard OmniStudio transition."""
    sfi = snapshot.vlocity_epc_details
    catalogs = sfi.get("catalogs", []) or snapshot.vlocity_epc_catalogs
    omnis = sfi.get("omnistudio_components", [])

    items: list[OmniRuntimeItem] = []
    active_migrate = 0
    retire_count = 0

    for comp in omnis:
        ctype = comp.get("ComponentType", "OmniScript")
        active = bool(comp.get("Active", True))
        if not active:
            retire_count += 1
            disp = "Retire Inactive Managed Artifact"
            target = "Archive in Legacy vlocity_cmt"
        elif ctype == "DataRaptor":
            active_migrate += 1
            disp = "Convert DataRaptor -> Standard DataMapper"
            target = "Core OmniStudio DataMapper (Standard Runtime)"
        elif ctype == "IntegrationProcedure":
            active_migrate += 1
            disp = "Migrate IntegrationProcedure -> Core Runtime / TMF Bridge"
            target = "Standard OmniStudio IntegrationProcedure"
        else:
            active_migrate += 1
            disp = "Migrate OmniScript -> Standard OmniStudio Designer"
            target = "Core OmniStudio OmniScript + FlexCard LWC"

        items.append(
            OmniRuntimeItem(
                component_id=comp["Id"],
                component_name=comp["Name"],
                component_type=ctype,
                active=active,
                runtime_disposition=disp,
                target_core_capability=target,
                notes=comp.get("Summary", ""),
            )
        )

    prereqs = [
        "Enable StandardOmniStudioRuntime in target Salesforce Industries Core org.",
        "Run OmniStudio Migration Tooling to re-namespace vlocity_cmt metadata references.",
        "Preserve Hybrid Bridge TMF620/TMF622 contracts for coexisting B2B RLM bundles.",
    ]

    return SfiCoreRuntimeReport(
        estate_name=snapshot.estate_name,
        managed_catalog_count=len(catalogs),
        total_omnistudio_components=len(omnis),
        active_components_to_migrate=active_migrate,
        retire_candidates_count=retire_count,
        recommended_strategy=(
            "Industries Core + Standard OmniStudio Runtime (with RLM Hybrid Bridge)"
        ),
        prerequisite_checks=prereqs,
        items=items,
    )
