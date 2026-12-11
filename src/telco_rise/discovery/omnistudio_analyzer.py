"""Classifier for OmniStudio components (OmniScripts, Integration Procedures, DataRaptors)."""

from telco_rise.discovery.code_analyzer import CodeModernisationRecommendation
from telco_rise.discovery.loader import EstateSnapshot


def analyze_omnistudio_components(
    snapshot: EstateSnapshot,
) -> list[CodeModernisationRecommendation]:
    """Classify SFI OmniStudio artifacts into Core Revenue Cloud dispositions."""
    omnis = snapshot.vlocity_epc_details.get("omnistudio_components", [])
    recommendations: list[CodeModernisationRecommendation] = []

    for comp in omnis:
        ctype = comp.get("ComponentType", "OmniScript")
        active = bool(comp.get("Active", True))
        callout = comp.get("CalloutTarget", "")
        if not active:
            action = "Retire"
            target = "Archive Deprecated OmniStudio Component"
            reason = "Inactive component or references retired SKUs."
        elif ctype == "OmniScript":
            action = "Replace with LWC"
            target = "Revenue Cloud Product Configurator / Guided LWC"
            reason = "SFI guided ordering UI migrates to RLM Configurator + extensible LWC."
        elif ctype == "IntegrationProcedure":
            action = "Reimplement via Revenue Cloud APIs"
            target = "Pricing Procedure + RLM Sales Transaction API / MuleSoft"
            reason = "Server-side IP pricing/qualification logic converts to RLM Pricing & TMF645."
        else:
            action = "Replace with Standard Revenue Cloud"
            target = "Context Definition Mapping"
            reason = "DataRaptor extract/load replaced by Revenue Cloud Context Definitions."

        signals = [callout] if callout else []
        recommendations.append(
            CodeModernisationRecommendation(
                component_id=comp["Id"],
                component_name=comp["Name"],
                component_type=ctype,
                action=action,
                target_capability=target,
                rationale=reason,
                signals=signals,
            )
        )

    return recommendations
