"""Vlocity OM DecompositionRelationship -> Revenue Cloud DRO mapper."""

from telco_rise.discovery.loader import EstateSnapshot
from telco_rise.schemas.equivalence import QuoteScenario
from telco_rise.schemas.fulfillment import DroDecompositionPlan, FulfillmentStep


def map_sfi_decomposition_to_dro(
    snapshot: EstateSnapshot,
    scenario: QuoteScenario,
) -> DroDecompositionPlan:
    """Translate Vlocity OM decomposition relationships into DRO fulfillment steps."""
    skus = {line.sku for line in scenario.lines}
    decomps = snapshot.vlocity_epc_details.get("decomposition_relationships", [])
    matched = [
        d for d in sorted(decomps, key=lambda x: int(x.get("SequenceOrder") or 99))
        if d.get("SourceSKU") in skus
    ]

    steps: list[FulfillmentStep] = []
    for idx, dec in enumerate(matched, start=1):
        tmf_api = dec.get("TmfApi", "TMF641")
        layer = "oss_tmf645" if tmf_api == "TMF645" else "oss_tmf641"
        deps = [steps[0].task_name] if idx > 1 and steps else []
        steps.append(
            FulfillmentStep(
                sequence_order=idx,
                task_name=dec["Name"],
                layer=layer,
                target_system=dec.get("TargetSystem", "Operator OSS"),
                tmf_api=tmf_api,
                cfs_tag=dec.get("TargetCFSTag", "CFS_SFI_DECOMP"),
                depends_on=deps,
                supports_partial_fulfillment=True,
            )
        )

    seq = len(steps) + 1
    step_names = [s.task_name for s in steps]
    steps.append(
        FulfillmentStep(
            sequence_order=seq,
            task_name="Create Revenue Cloud Asset & AssetStatePeriod",
            layer="rc_asset",
            target_system="Salesforce Revenue Cloud",
            tmf_api="TMF637",
            cfs_tag="COMMERCIAL_ASSET_LIFECYCLE",
            depends_on=step_names,
            supports_partial_fulfillment=True,
        )
    )
    steps.append(
        FulfillmentStep(
            sequence_order=seq + 1,
            task_name="Publish ERP Billing Schedule (TMF678)",
            layer="erp_tmf678",
            target_system="External ERP / Telco Billing",
            tmf_api="TMF678",
            cfs_tag="COMMERCIAL_BILLING_SYNC",
            depends_on=["Create Revenue Cloud Asset & AssetStatePeriod"],
            supports_partial_fulfillment=True,
        )
    )

    if scenario.site_count > 1:
        strategy = "SFI -> DRO Split by Delivery Site (Async Partial Fulfillment)"
        groups = [f"Site-{i:02d}" for i in range(1, scenario.site_count + 1)]
    else:
        strategy = "SFI -> DRO Single-Site Order"
        groups = ["Site-01"]

    return DroDecompositionPlan(
        scenario_id=scenario.scenario_id,
        scenario_name=scenario.name,
        primary_sku=scenario.lines[0].sku,
        site_count=scenario.site_count,
        split_order_strategy=strategy,
        split_order_groups=groups,
        steps=steps,
    )
