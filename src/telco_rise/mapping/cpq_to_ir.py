"""Deterministic mapper from Salesforce CPQ snapshots to TelcoOfferIR and Revenue Cloud PCM."""

from decimal import Decimal
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from telco_rise.discovery.loader import EstateSnapshot, load_estate_snapshot
from telco_rise.discovery.scanner import extract_skus_from_code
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

_ROLE_BY_SKU_HINT: dict[str, tuple[CommercialRole, str]] = {
    "EC-DIA-BASE": (CommercialRole.BASE_CONNECTIVITY, "CFS_DIA_ACCESS"),
    "EC-CPE-RTR": (CommercialRole.MANAGED_CPE, "CFS_MANAGED_CPE"),
    "EC-SEC-DDOS": (CommercialRole.SECURITY_ADDON, "CFS_DDOS_MITIGATION"),
    "EC-NET-STATICIP": (CommercialRole.NETWORK_RESOURCE, "CFS_STATIC_IP_BLOCK"),
    "EC-SLA-GOLD": (CommercialRole.SLA_TIER, "CFS_SERVICE_SLA"),
    "EC-NRC-INSTALL": (CommercialRole.INSTALLATION_NRC, "CFS_FIBER_INSTALLATION"),
    "EC-SDWAN-BASE": (CommercialRole.BASE_CONNECTIVITY, "CFS_SDWAN_OVERLAY"),
}

_ATTRIBUTE_CATALOG: dict[str, AttributeIR] = {
    "Bandwidth_Mbps__c": AttributeIR(
        code="Bandwidth_Mbps__c",
        name="Access Bandwidth (Mbps)",
        data_type="Number",
        allowed_values=["100", "500", "1000", "5000", "10000"],
        default_value="1000",
        is_pricing_driver=True,
    ),
    "Region_Zone__c": AttributeIR(
        code="Region_Zone__c",
        name="Delivery Region Zone",
        data_type="Picklist",
        allowed_values=["DE-Metro", "EU-Core", "Regional-Outer"],
        default_value="DE-Metro",
        is_pricing_driver=True,
    ),
    "Site_Distance_Km__c": AttributeIR(
        code="Site_Distance_Km__c",
        name="Access Distance to PoP (km)",
        data_type="Number",
        default_value="5",
        is_pricing_driver=True,
    ),
}


class RevenueCloudMappingPlan(BaseModel):
    """Proposed Revenue Cloud PCM and Pricing Procedure blueprint derived from TelcoOfferIR."""

    estate_name: str
    family_filter: str | None = None
    offers: list[TelcoOfferIR]
    pcm_products: list[dict[str, Any]] = Field(default_factory=list)
    selling_models: list[dict[str, Any]] = Field(default_factory=list)
    attribute_definitions: list[AttributeIR] = Field(default_factory=list)
    pricing_procedures: list[dict[str, Any]] = Field(default_factory=list)
    human_review_items: list[PricingRuleIR] = Field(default_factory=list)


def _infer_role_and_cfs(product: dict[str, Any]) -> tuple[CommercialRole, str]:
    sku = product["ProductCode"]
    if sku in _ROLE_BY_SKU_HINT:
        return _ROLE_BY_SKU_HINT[sku]

    charge_type = (product.get("SBQQ__ChargeType__c") or "").lower()
    name = (product.get("Name") or "").lower()
    if charge_type == "one-time" or "install" in name:
        return CommercialRole.INSTALLATION_NRC, f"CFS_{sku.replace('-', '_')}"
    if "router" in name or "cpe" in name:
        return CommercialRole.MANAGED_CPE, f"CFS_{sku.replace('-', '_')}"
    if "ddos" in name or "security" in name:
        return CommercialRole.SECURITY_ADDON, f"CFS_{sku.replace('-', '_')}"
    if "sla" in name:
        return CommercialRole.SLA_TIER, f"CFS_{sku.replace('-', '_')}"
    if "ip" in name:
        return CommercialRole.NETWORK_RESOURCE, f"CFS_{sku.replace('-', '_')}"
    return CommercialRole.BASE_CONNECTIVITY, f"CFS_{sku.replace('-', '_')}"


def _build_selling_model(product: dict[str, Any]) -> SellingModelIR:
    charge_type = (product.get("SBQQ__ChargeType__c") or "One-Time").lower()
    term = product.get("SBQQ__SubscriptionTerm__c")
    price = Decimal(str(product.get("ListPrice", "0.00"))).quantize(Decimal("0.01"))

    if charge_type == "one-time":
        model_type = SellingModelType.ONE_TIME
    elif term:
        model_type = SellingModelType.TERM_MONTHLY
    else:
        model_type = SellingModelType.EVERGREEN_MONTHLY

    return SellingModelIR(
        model_type=model_type,
        term_months=int(term) if term is not None else None,
        base_price=price,
        currency="EUR",
    )


def _collect_offer_attributes(
    snapshot: EstateSnapshot,
    offer_skus: set[str],
) -> list[AttributeIR]:
    found_codes: set[str] = set()
    matrix_codes: set[str] = set()
    sample_values: dict[str, set[str]] = {}
    lq_by_id = {lq["Id"]: lq for lq in snapshot.lookup_queries}

    for rule in snapshot.price_rules:
        if offer_skus.intersection(rule.get("target_skus", [])):
            for lq_id in rule.get("lookup_query_ids", []):
                lq = lq_by_id.get(lq_id)
                if lq:
                    fields = lq.get("matched_fields", [])
                    found_codes.update(fields)
                    if lq.get("matrix_rows"):
                        matrix_codes.update(fields)
                    for row in lq.get("matrix_rows", []):
                        for fld in fields:
                            if row.get(fld):
                                sample_values.setdefault(fld, set()).add(str(row[fld]))

    for qcp in snapshot.qcp_scripts:
        referenced = set(extract_skus_from_code(qcp.get("code", ""), offer_skus))
        if offer_skus.intersection(referenced):
            found_codes.update(qcp.get("SBQQ__QuoteLineFields__c", []))

    attrs: list[AttributeIR] = []
    for code in sorted(found_codes):
        if code in _ATTRIBUTE_CATALOG:
            attrs.append(_ATTRIBUTE_CATALOG[code])
        elif code in matrix_codes:
            vals = sorted(sample_values.get(code, set()))
            attrs.append(
                AttributeIR(
                    code=code,
                    name=code.replace("_", " "),
                    data_type="Picklist" if vals else "Text",
                    allowed_values=vals,
                    default_value=vals[0] if vals else None,
                    is_pricing_driver=True,
                )
            )
    return attrs


def _collect_pricing_rules(
    snapshot: EstateSnapshot,
    offer_skus: set[str],
) -> list[PricingRuleIR]:
    rules: list[PricingRuleIR] = []

    for rule in snapshot.price_rules:
        if not rule.get("SBQQ__Active__c", True):
            continue
        if offer_skus.intersection(rule.get("target_skus", [])):
            target_mech = (
                "Pricing Procedure + Decision Matrix"
                if rule.get("lookup_query_ids")
                else "Pricing Procedure + Expression Set"
            )
            rules.append(
                PricingRuleIR(
                    rule_id=rule["Id"],
                    name=rule["Name"],
                    automation_tier=AutomationTier.AUTO_DETERMINISTIC,
                    target_mechanism=target_mech,
                    source_refs=[f"SBQQ__PriceRule__c:{rule['Id']}"],
                    notes=rule.get("logic_summary", ""),
                )
            )

    for sched in snapshot.discount_schedules:
        if offer_skus.intersection(sched.get("target_skus", [])):
            rules.append(
                PricingRuleIR(
                    rule_id=sched["Id"],
                    name=sched["Name"],
                    automation_tier=AutomationTier.AUTO_DETERMINISTIC,
                    target_mechanism="Volume / Tiered Adjustment Pricing Element",
                    source_refs=[f"SBQQ__DiscountSchedule__c:{sched['Id']}"],
                    notes=(
                        f"{len(sched.get('tiers', []))}-tier "
                        f"{sched.get('SBQQ__Type__c')} schedule"
                    ),
                )
            )

    for qcp in snapshot.qcp_scripts:
        referenced = set(extract_skus_from_code(qcp.get("code", ""), offer_skus))
        if offer_skus.intersection(referenced):
            rules.append(
                PricingRuleIR(
                    rule_id=qcp["Id"],
                    name=qcp["Name"],
                    automation_tier=AutomationTier.HUMAN_GUIDED_PROPOSAL,
                    target_mechanism="Pricing Procedure + Context Definition (Architect Review)",
                    source_refs=[f"SBQQ__CustomScript__c:{qcp['Name']}"],
                    notes=(
                        "Custom QCP JS logic (distance surcharge & margin floor) requires "
                        "commercial approval before automated equivalence sign-off."
                    ),
                )
            )

    for apex in snapshot.apex_classes:
        if offer_skus.intersection(apex.get("referenced_skus", [])):
            rules.append(
                PricingRuleIR(
                    rule_id=apex["Id"],
                    name=apex["Name"],
                    automation_tier=AutomationTier.HUMAN_GUIDED_PROPOSAL,
                    target_mechanism="Revenue Cloud API / Flow Extension (Architect Review)",
                    source_refs=[f"ApexClass:{apex['Name']}"],
                    notes=apex.get("body_summary", ""),
                )
            )

    return rules


def _collect_constraints(
    snapshot: EstateSnapshot,
    offer_skus: set[str],
) -> list[ConstraintIR]:
    constraints: list[ConstraintIR] = []
    for prule in snapshot.product_rules:
        if not prule.get("SBQQ__Active__c", True):
            continue
        targets = prule.get("target_skus", [])
        if len(targets) >= 2 and offer_skus.intersection(targets):
            ctype = (
                ConstraintType.AUTO_SELECTS
                if prule.get("SBQQ__Type__c") == "Selection"
                else ConstraintType.REQUIRES
            )
            constraints.append(
                ConstraintIR(
                    constraint_id=prule["Id"],
                    constraint_type=ctype,
                    source_sku=targets[0],
                    target_sku=targets[1],
                    condition_summary=prule.get("condition_summary", ""),
                    source_refs=[f"SBQQ__ProductRule__c:{prule['Id']}"],
                )
            )
    return constraints


def map_cpq_to_ir(
    snapshot: EstateSnapshot,
    family_filter: str | None = None,
    include_inactive: bool = False,
) -> list[TelcoOfferIR]:
    """Deterministically transform a CPQ EstateSnapshot into TelcoOfferIR objects."""
    products_by_sku = {p["ProductCode"]: p for p in snapshot.products}
    options_by_parent: dict[str, list[dict[str, Any]]] = {}
    for opt in snapshot.options:
        options_by_parent.setdefault(opt["SBQQ__ConfiguredSKU__c"], []).append(opt)

    child_skus_in_bundles = {
        opt["SBQQ__OptionalSKU__c"]
        for opt in snapshot.options
        if opt["SBQQ__ConfiguredSKU__c"] in products_by_sku
    }

    offers: list[TelcoOfferIR] = []
    for prod in snapshot.products:
        sku = prod["ProductCode"]
        if not include_inactive and not prod.get("IsActive", True):
            continue
        if family_filter and (prod.get("Family") or "").lower() != family_filter.lower():
            continue

        is_bundle_parent = sku in options_by_parent
        # Emit top-level offers (bundle parents and standalone products not exclusively nested)
        if not is_bundle_parent and sku in child_skus_in_bundles:
            continue

        role, _ = _infer_role_and_cfs(prod)
        child_components: list[OfferComponentIR] = []
        offer_skus = {sku}

        for opt in options_by_parent.get(sku, []):
            child_sku = opt["SBQQ__OptionalSKU__c"]
            child_prod = products_by_sku.get(child_sku)
            if not child_prod or (not include_inactive and not child_prod.get("IsActive", True)):
                continue
            child_role, cfs_tag = _infer_role_and_cfs(child_prod)
            required = bool(opt.get("SBQQ__Required__c", False))
            child_components.append(
                OfferComponentIR(
                    component_sku=child_sku,
                    name=child_prod["Name"],
                    commercial_role=child_role,
                    min_qty=1 if required else 0,
                    max_qty=int(opt.get("SBQQ__Quantity__c") or 1),
                    required=required,
                    technical_service_tag=cfs_tag,
                )
            )
            offer_skus.add(child_sku)

        offers.append(
            TelcoOfferIR(
                offer_id=f"offer:{sku}",
                sku=sku,
                name=prod["Name"],
                product_family=prod.get("Family") or "General",
                commercial_role=role,
                selling_models=[_build_selling_model(prod)],
                attributes=_collect_offer_attributes(snapshot, offer_skus),
                child_components=child_components,
                pricing_rules=_collect_pricing_rules(snapshot, offer_skus),
                constraint_rules=_collect_constraints(snapshot, offer_skus),
            )
        )

    return offers


def map_estate_to_ir(
    snapshot: EstateSnapshot,
    family_filter: str | None = None,
    include_inactive: bool = False,
) -> list[TelcoOfferIR]:
    """Dispatch CPQ or SFI snapshot mapping cleanly into canonical TelcoOfferIR offers."""
    if snapshot.vlocity_epc_details:
        from telco_rise.mapping.sfi_to_ir import map_sfi_to_ir

        return map_sfi_to_ir(
            snapshot,
            family_filter=family_filter,
            include_inactive=include_inactive,
        )
    return map_cpq_to_ir(
        snapshot,
        family_filter=family_filter,
        include_inactive=include_inactive,
    )


def build_mapping_plan(
    source_dir: Path,
    family_filter: str | None = None,
) -> RevenueCloudMappingPlan:
    """Load a snapshot and generate both TelcoOfferIR and target Revenue Cloud PCM proposals."""
    snapshot = load_estate_snapshot(source_dir)
    offers = map_estate_to_ir(snapshot, family_filter=family_filter)

    products_by_sku = {p["ProductCode"]: p for p in snapshot.products}
    pcm_products: list[dict[str, Any]] = []
    selling_models: list[dict[str, Any]] = []
    seen_attrs: dict[str, AttributeIR] = {}
    pricing_procedures: list[dict[str, Any]] = []
    human_review_items: list[PricingRuleIR] = []
    seen_review_ids: set[str] = set()

    for offer in offers:
        pcm_products.append(
            {
                "ProductCode": offer.sku,
                "Name": offer.name,
                "Family": offer.product_family,
                "CommercialRole": offer.commercial_role.value,
                "IsBundle": bool(offer.child_components),
            }
        )
        for comp in offer.child_components:
            comp_prod = products_by_sku.get(comp.component_sku, {})
            pcm_products.append(
                {
                    "ProductCode": comp.component_sku,
                    "Name": comp.name,
                    "Family": offer.product_family,
                    "CommercialRole": comp.commercial_role.value,
                    "TechnicalServiceTag": comp.technical_service_tag,
                    "BaseListPrice": str(
                        Decimal(str(comp_prod.get("ListPrice", "0.00"))).quantize(Decimal("0.01"))
                    ),
                }
            )

        for sm in offer.selling_models:
            selling_models.append(
                {
                    "OfferSKU": offer.sku,
                    "SellingModelType": sm.model_type.value,
                    "TermMonths": sm.term_months,
                    "BasePrice": str(sm.base_price),
                    "Currency": sm.currency,
                }
            )

        for attr in offer.attributes:
            seen_attrs[attr.code] = attr

        for rule in offer.pricing_rules:
            pricing_procedures.append(
                {
                    "OfferSKU": offer.sku,
                    "RuleId": rule.rule_id,
                    "Name": rule.name,
                    "AutomationTier": rule.automation_tier.value,
                    "TargetMechanism": rule.target_mechanism,
                }
            )
            if (
                rule.automation_tier == AutomationTier.HUMAN_GUIDED_PROPOSAL
                and rule.rule_id not in seen_review_ids
            ):
                seen_review_ids.add(rule.rule_id)
                human_review_items.append(rule)

    return RevenueCloudMappingPlan(
        estate_name=snapshot.estate_name,
        family_filter=family_filter,
        offers=offers,
        pcm_products=pcm_products,
        selling_models=selling_models,
        attribute_definitions=[seen_attrs[k] for k in sorted(seen_attrs)],
        pricing_procedures=pricing_procedures,
        human_review_items=human_review_items,
    )
