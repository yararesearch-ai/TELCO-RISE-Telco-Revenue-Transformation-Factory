"""Deterministic mapper from SFI / Vlocity CME EPC snapshots to TelcoOfferIR."""

from decimal import Decimal
from typing import Any

from telco_rise.discovery.loader import EstateSnapshot
from telco_rise.schemas.telco_ir import (
    AttributeIR,
    AutomationTier,
    CommercialRole,
    ConstraintIR,
    ConstraintType,
    OfferComponentIR,
    PricingRuleIR,
    SellingModelIR,
    SellingModelType,
    TelcoOfferIR,
)


def _sfi_role_and_cfs(
    product: dict[str, Any],
    cfs_by_sku: dict[str, str],
) -> tuple[CommercialRole, str]:
    sku = product["ProductCode"]
    obj_class = (product.get("vlocity_cmt__ObjectTypeId__c") or "").lower()
    name = (product.get("Name") or "").lower()
    cfs = cfs_by_sku.get(sku, f"CFS_{sku.replace('-', '_')}")

    if "install" in obj_class or "install" in name or "nrc" in sku.lower():
        return CommercialRole.INSTALLATION_NRC, cfs
    if "cpe" in obj_class or "appliance" in name or "router" in name:
        return CommercialRole.MANAGED_CPE, cfs
    if "sec" in obj_class or "sase" in name or "ddos" in name:
        return CommercialRole.SECURITY_ADDON, cfs
    if "sla" in obj_class or "sla" in name:
        return CommercialRole.SLA_TIER, cfs
    if "tail" in obj_class or "access" in name:
        return CommercialRole.NETWORK_RESOURCE, cfs
    return CommercialRole.BASE_CONNECTIVITY, cfs


def _sfi_selling_model(
    product: dict[str, Any],
    ple_by_sku: dict[str, dict[str, Any]],
) -> SellingModelIR:
    ple = ple_by_sku.get(product["ProductCode"], {})
    charge = (ple.get("ChargeType") or product.get("SBQQ__ChargeType__c") or "Recurring").lower()
    term = ple.get("TermMonths") or product.get("SBQQ__SubscriptionTerm__c")
    raw_amount = ple.get("Amount") if "Amount" in ple else product.get("ListPrice", "0.00")
    base_price = Decimal(str(raw_amount)).quantize(Decimal("0.01"))
    currency = str(ple.get("Currency") or "EUR")

    if charge == "one-time":
        mtype = SellingModelType.ONE_TIME
    elif term:
        mtype = SellingModelType.TERM_MONTHLY
    else:
        mtype = SellingModelType.EVERGREEN_MONTHLY

    return SellingModelIR(
        model_type=mtype,
        term_months=int(term) if term is not None else None,
        base_price=base_price,
        currency=currency,
    )


def map_sfi_to_ir(
    snapshot: EstateSnapshot,
    family_filter: str | None = None,
    include_inactive: bool = False,
) -> list[TelcoOfferIR]:
    """Deterministically transform SFI Vlocity EPC snapshots into TelcoOfferIR offers."""
    sfi = snapshot.vlocity_epc_details
    products_by_sku = {p["ProductCode"]: p for p in snapshot.products}
    pcis = sfi.get("product_child_items", [])
    attrs = sfi.get("attribute_assignments", [])
    ples = sfi.get("price_list_entries", [])
    rules = sfi.get("context_rules", [])
    matrices = sfi.get("calculation_matrices", [])
    decomps = sfi.get("decomposition_relationships", [])
    omnis = sfi.get("omnistudio_components", [])

    cfs_by_sku = {
        d["SourceSKU"]: d["TargetCFSTag"]
        for d in decomps
        if d.get("SourceSKU") and d.get("TargetCFSTag")
    }
    ple_by_sku = {p["ProductCode"]: p for p in ples if p.get("ProductCode")}

    pci_by_parent: dict[str, list[dict[str, Any]]] = {}
    child_skus: set[str] = set()
    for pci in pcis:
        psku = pci.get("ParentSKU", "")
        csku = pci.get("ChildSKU", "")
        if psku and csku:
            pci_by_parent.setdefault(psku, []).append(pci)
            child_skus.add(csku)

    offers: list[TelcoOfferIR] = []
    for prod in snapshot.products:
        sku = prod["ProductCode"]
        if not include_inactive and not prod.get("IsActive", True):
            continue
        if family_filter and (prod.get("Family") or "").lower() != family_filter.lower():
            continue
        if sku not in pci_by_parent and sku in child_skus:
            continue

        role, _ = _sfi_role_and_cfs(prod, cfs_by_sku)
        offer_skus = {sku}
        child_components: list[OfferComponentIR] = []

        for pci in pci_by_parent.get(sku, []):
            csku = pci["ChildSKU"]
            cprod = products_by_sku.get(csku)
            if not cprod or (not include_inactive and not cprod.get("IsActive", True)):
                continue
            crole, ct_tag = _sfi_role_and_cfs(cprod, cfs_by_sku)
            min_qty = int(pci.get("MinQuantity") or 0)
            max_qty = int(pci.get("MaxQuantity") or 1)
            child_components.append(
                OfferComponentIR(
                    component_sku=csku,
                    name=cprod["Name"],
                    commercial_role=crole,
                    min_qty=min_qty,
                    max_qty=max_qty,
                    required=min_qty > 0,
                    technical_service_tag=ct_tag,
                )
            )
            offer_skus.add(csku)

        offer_attrs = [
            AttributeIR(
                code=a["Code"],
                name=a["Name"],
                data_type=a.get("DataType", "Picklist"),
                allowed_values=a.get("AllowedValues", []),
                default_value=a.get("DefaultValue"),
                is_pricing_driver=bool(a.get("IsPricingDriver", True)),
            )
            for a in attrs
            if offer_skus.intersection(a.get("TargetSKUs", []))
        ]

        pricing_rules: list[PricingRuleIR] = []
        for mat in matrices:
            if offer_skus.intersection(mat.get("TargetSKUs", [])):
                pricing_rules.append(
                    PricingRuleIR(
                        rule_id=mat["Id"],
                        name=mat["Name"],
                        automation_tier=AutomationTier.AUTO_DETERMINISTIC,
                        target_mechanism="Pricing Procedure + Decision Matrix",
                        source_refs=[f"vlocity_cmt__CalculationMatrix__c:{mat['Id']}"],
                        notes=f"Matrix fields: {', '.join(mat.get('MatchedFields', []))}",
                    )
                )

        for omni in omnis:
            if not omni.get("Active", True):
                continue
            if offer_skus.intersection(omni.get("TargetSKUs", [])):
                pricing_rules.append(
                    PricingRuleIR(
                        rule_id=omni["Id"],
                        name=omni["Name"],
                        automation_tier=AutomationTier.HUMAN_GUIDED_PROPOSAL,
                        target_mechanism="Pricing Procedure / RLM Guided Flow (Architect Review)",
                        source_refs=[f"{omni.get('ComponentType', 'OmniProcess')}:{omni['Name']}"],
                        notes=omni.get("Summary", ""),
                    )
                )

        constraints = [
            ConstraintIR(
                constraint_id=cr["Id"],
                constraint_type=(
                    ConstraintType.REQUIRES
                    if cr.get("RuleType", "").lower() == "compatibility"
                    else ConstraintType.AUTO_SELECTS
                ),
                source_sku=cr["SourceSKU"],
                target_sku=cr["TargetSKU"],
                condition_summary=cr.get("ConditionSummary", ""),
                source_refs=[f"vlocity_cmt__ContextRule__c:{cr['Id']}"],
            )
            for cr in rules
            if cr.get("Active", True)
            and (cr.get("SourceSKU") in offer_skus or cr.get("TargetSKU") in offer_skus)
        ]

        offers.append(
            TelcoOfferIR(
                offer_id=f"offer:{sku}",
                sku=sku,
                name=prod["Name"],
                product_family=prod.get("Family") or "SFI Catalog",
                commercial_role=role,
                selling_models=[_sfi_selling_model(prod, ple_by_sku)],
                attributes=offer_attrs,
                child_components=child_components,
                pricing_rules=pricing_rules,
                constraint_rules=constraints,
            )
        )

    return offers
