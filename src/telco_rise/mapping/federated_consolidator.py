"""Multi-org & M&A catalog consolidator into a Federated Global-Local RLM Model (Spec 021)."""

import re
from decimal import Decimal
from pathlib import Path

from pydantic import BaseModel, Field

from telco_rise.discovery.loader import load_estate_snapshot
from telco_rise.mapping.cpq_to_ir import map_estate_to_ir

_STOP_WORDS = {"euroconnect", "sfi", "legacy", "offer", "service", "enterprise", "managed", "b2b"}


class GlobalMasterOffer(BaseModel):
    """Canonical TMF620 global master product definition across consolidated orgs."""

    global_sku: str
    canonical_name: str
    commercial_role: str
    product_family: str
    source_orgs: list[str]
    source_skus: list[str]
    attribute_codes: list[str] = Field(default_factory=list)


class DuplicateOfferCluster(BaseModel):
    """Overlapping products across M&A orgs requiring commercial merge approval."""

    cluster_key: str
    recommended_master_sku: str
    overlapping_skus: list[str]
    participating_orgs: list[str]
    rationale: str


class LocalRateOverlay(BaseModel):
    """Country/OpCo regional DecisionMatrix price overlay under a global SKU."""

    global_sku: str
    source_org: str
    source_sku: str
    currency: str
    base_mrc: Decimal
    term_months: int | None = None


class FederatedConsolidationPlan(BaseModel):
    """Cross-org consolidation blueprint mapping N Salesforce orgs to Federated RLM."""

    source_orgs: list[str]
    total_input_offers: int
    global_master_count: int
    duplicate_clusters_count: int
    global_master_offers: list[GlobalMasterOffer]
    duplicate_clusters: list[DuplicateOfferCluster]
    local_rate_overlays: list[LocalRateOverlay]
    retired_candidates: list[str]


def _normalize_cluster_key(role: str, name: str) -> str:
    tokens = [
        tok for tok in re.findall(r"[a-z0-9]+", name.lower())
        if tok not in _STOP_WORDS and len(tok) > 1
    ]
    head = "_".join(tokens[:2]) if tokens else "connectivity"
    return f"{role}:{head}"


def consolidate_multi_org_estates(
    source_dirs: list[Path],
    *,
    family_filter: str | None = None,
) -> FederatedConsolidationPlan:
    """Deduplicate N estate snapshots into Global TMF620 offers + Local Rate Overlays."""
    if not source_dirs:
        raise ValueError("Provide at least one estate snapshot directory.")

    orgs: list[str] = []
    retired: list[str] = []
    grouped: dict[str, list[tuple[str, object]]] = {}
    total_offers = 0

    for idx, src_dir in enumerate(source_dirs, start=1):
        snap = load_estate_snapshot(src_dir)
        org_id = f"{src_dir.name or f'org_{idx}'}"
        orgs.append(org_id)

        for prod in snap.products:
            if not prod.get("IsActive", True):
                retired.append(f"{org_id}:{prod['ProductCode']}")

        offers = map_estate_to_ir(snap, family_filter=family_filter, include_inactive=False)
        for offer in offers:
            total_offers += 1
            key = _normalize_cluster_key(offer.commercial_role.value, offer.name)
            grouped.setdefault(key, []).append((org_id, offer))

    masters: list[GlobalMasterOffer] = []
    duplicates: list[DuplicateOfferCluster] = []
    overlays: list[LocalRateOverlay] = []

    for cluster_idx, (key, entries) in enumerate(sorted(grouped.items()), start=1):
        primary_org, primary_offer = entries[0]
        global_sku = f"GLB-{cluster_idx:03d}-{primary_offer.sku}"
        src_orgs = sorted({org for org, _ in entries})
        src_skus = [f"{org}:{off.sku}" for org, off in entries]
        attrs = sorted({a.code for _, off in entries for a in off.attributes})

        masters.append(
            GlobalMasterOffer(
                global_sku=global_sku,
                canonical_name=primary_offer.name,
                commercial_role=primary_offer.commercial_role.value,
                product_family=primary_offer.product_family,
                source_orgs=src_orgs,
                source_skus=src_skus,
                attribute_codes=attrs,
            )
        )

        if len(entries) > 1:
            duplicates.append(
                DuplicateOfferCluster(
                    cluster_key=key,
                    recommended_master_sku=global_sku,
                    overlapping_skus=src_skus,
                    participating_orgs=src_orgs,
                    rationale=(
                        f"Merged {len(entries)} overlapping commercial offers sharing "
                        f"role/intent ({key}) into Global TMF620 SKU {global_sku}."
                    ),
                )
            )

        for org_id, off in entries:
            for sm in off.selling_models:
                overlays.append(
                    LocalRateOverlay(
                        global_sku=global_sku,
                        source_org=org_id,
                        source_sku=off.sku,
                        currency=sm.currency,
                        base_mrc=sm.base_price,
                        term_months=sm.term_months,
                    )
                )

    return FederatedConsolidationPlan(
        source_orgs=orgs,
        total_input_offers=total_offers,
        global_master_count=len(masters),
        duplicate_clusters_count=len(duplicates),
        global_master_offers=masters,
        duplicate_clusters=duplicates,
        local_rate_overlays=overlays,
        retired_candidates=sorted(set(retired)),
    )
