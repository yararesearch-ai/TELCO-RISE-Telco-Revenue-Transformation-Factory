"""Deterministic CPQ estate scanner and dependency graph builder."""

import re
from collections import Counter
from pathlib import Path

import networkx as nx

from telco_rise.discovery.code_analyzer import (
    analyze_apex_class,
    analyze_qcp_script,
    extract_known_skus,
)
from telco_rise.discovery.loader import EstateSnapshot, load_estate_snapshot
from telco_rise.schemas.estate_graph import (
    Disposition,
    EdgeRelation,
    EstateCluster,
    EstateEdge,
    EstateGraph,
    EstateNode,
    EstateSummary,
    NodeKind,
)

SKU_PATTERN = re.compile(r"\bEC-[A-Z0-9-]+\b")


def _clamp_score(value: int) -> int:
    return max(1, min(100, value))


def _product_node_id(sku: str) -> str:
    return f"product:{sku}"


def _parent_family(nodes: dict[str, EstateNode], parent_sku: str) -> str | None:
    parent = nodes.get(_product_node_id(parent_sku))
    return parent.family if parent else None


def extract_skus_from_code(code: str, known_skus: set[str]) -> list[str]:
    """Deterministically find any known product SKUs referenced inside JS/Apex source."""
    return extract_known_skus(code, known_skus)


def _build_full_graph(snapshot: EstateSnapshot) -> tuple[dict[str, EstateNode], list[EstateEdge]]:
    nodes: dict[str, EstateNode] = {}
    edges: list[EstateEdge] = []
    known_skus: set[str] = set()

    def add_node(node: EstateNode) -> None:
        nodes[node.id] = node

    def add_edge(source_id: str, target_id: str, relation: EdgeRelation, evidence: str) -> None:
        if source_id in nodes and target_id in nodes:
            edges.append(
                EstateEdge(
                    source_id=source_id,
                    target_id=target_id,
                    relation=relation,
                    evidence=evidence,
                )
            )

    # 1. Products
    for prod in snapshot.products:
        sku = prod["ProductCode"]
        known_skus.add(sku)
        active = bool(prod.get("IsActive", True))
        charge_type = prod.get("SBQQ__ChargeType__c") or "One-Time"
        disposition = (
            Disposition.MIGRATE_MINIMAL if active else Disposition.RETIRE_OR_CONSOLIDATE
        )
        add_node(
            EstateNode(
                id=_product_node_id(sku),
                kind=NodeKind.PRODUCT,
                name=prod["Name"],
                source_object="Product2",
                source_id=prod["Id"],
                family=prod.get("Family"),
                active=active,
                complexity_score=20 if active else 10,
                disposition=disposition,
                target_rc_capability=(
                    "PCM Commercial Product & Selling Model"
                    if active
                    else "Retire in legacy CPQ"
                ),
                rationale=(
                    "Active catalog item maps directly to PCM."
                    if active
                    else "Inactive legacy SKU; exclude from Revenue Cloud migration."
                ),
                attributes={
                    "sku": sku,
                    "charge_type": charge_type,
                    "list_price": prod.get("ListPrice"),
                },
            )
        )

    # 2. Features & Options
    feature_to_parent: dict[str, str] = {}
    for feat in snapshot.features:
        fid = f"feature:{feat['Id']}"
        parent_sku = feat.get("SBQQ__ConfiguredSKU__c") or ""
        feature_to_parent[feat["Id"]] = fid
        add_node(
            EstateNode(
                id=fid,
                kind=NodeKind.PRODUCT_FEATURE,
                name=feat["Name"],
                source_object="SBQQ__ProductFeature__c",
                source_id=feat["Id"],
                family=_parent_family(nodes, parent_sku),
                active=True,
                complexity_score=15,
                disposition=Disposition.MIGRATE_MINIMAL,
                target_rc_capability="PCM Product Component Group",
                rationale="Bundle feature maps to PCM component group.",
            )
        )
        add_edge(
            _product_node_id(parent_sku),
            fid,
            EdgeRelation.CONTAINS_FEATURE,
            "SBQQ__ProductFeature__c.SBQQ__ConfiguredSKU__c",
        )

    for opt in snapshot.options:
        oid = f"option:{opt['Id']}"
        parent_sku = opt.get("SBQQ__ConfiguredSKU__c") or ""
        opt_sku = opt.get("SBQQ__OptionalSKU__c") or ""
        feature_node = feature_to_parent.get(opt.get("SBQQ__Feature__c") or "")
        add_node(
            EstateNode(
                id=oid,
                kind=NodeKind.PRODUCT_OPTION,
                name=opt["Name"],
                source_object="SBQQ__ProductOption__c",
                source_id=opt["Id"],
                family=_parent_family(nodes, parent_sku),
                active=True,
                complexity_score=20 if opt.get("SBQQ__Required__c") else 15,
                disposition=Disposition.MIGRATE_MINIMAL,
                target_rc_capability="PCM Product Relationship",
                rationale="Bundle option maps to PCM product relationship cardinality.",
            )
        )
        if feature_node:
            add_edge(
                feature_node,
                oid,
                EdgeRelation.HAS_OPTION,
                "SBQQ__ProductOption__c.SBQQ__Feature__c",
            )
        add_edge(
            oid,
            _product_node_id(opt_sku),
            EdgeRelation.HAS_OPTION,
            "SBQQ__ProductOption__c.SBQQ__OptionalSKU__c",
        )

    # 3. Product Rules
    for prule in snapshot.product_rules:
        prid = f"product_rule:{prule['Id']}"
        active = bool(prule.get("SBQQ__Active__c", True))
        add_node(
            EstateNode(
                id=prid,
                kind=NodeKind.PRODUCT_RULE,
                name=prule["Name"],
                source_object="SBQQ__ProductRule__c",
                source_id=prule["Id"],
                active=active,
                complexity_score=35 if active else 10,
                disposition=(
                    Disposition.MIGRATE_MINIMAL if active else Disposition.RETIRE_OR_CONSOLIDATE
                ),
                target_rc_capability=(
                    "PCM Constraint / Qualification Rule" if active else "Retire inactive rule"
                ),
                rationale=prule.get("condition_summary") or "",
            )
        )
        for sku in prule.get("target_skus", []):
            add_edge(prid, _product_node_id(sku), EdgeRelation.CONSTRAINS, "SBQQ__ProductRule__c")

    # 4. Lookup Queries & Price Rules
    for lq in snapshot.lookup_queries:
        lqid = f"lookup_query:{lq['Id']}"
        rows = int(lq.get("row_count", 1))
        add_node(
            EstateNode(
                id=lqid,
                kind=NodeKind.LOOKUP_QUERY,
                name=lq["Name"],
                source_object="SBQQ__LookupQuery__c",
                source_id=lq["Id"],
                active=True,
                complexity_score=_clamp_score(25 + min(rows, 50) // 2),
                disposition=Disposition.MIGRATE_MINIMAL,
                target_rc_capability="Decision Matrix / Lookup Table",
                rationale=f"Matrix over {', '.join(lq.get('matched_fields') or [])}.",
            )
        )

    for rule in snapshot.price_rules:
        rid = f"price_rule:{rule['Id']}"
        active = bool(rule.get("SBQQ__Active__c", True))
        score = 30 + rule.get("condition_count", 1) * 10 + rule.get("action_count", 1) * 10
        if rule.get("lookup_query_ids"):
            score += 15
        add_node(
            EstateNode(
                id=rid,
                kind=NodeKind.PRICE_RULE,
                name=rule["Name"],
                source_object="SBQQ__PriceRule__c",
                source_id=rule["Id"],
                active=active,
                complexity_score=_clamp_score(score),
                disposition=(
                    Disposition.REDESIGN_FOR_RC
                    if rule.get("lookup_query_ids")
                    else Disposition.MIGRATE_MINIMAL
                ),
                target_rc_capability="Pricing Procedure + Expression Set",
                rationale=rule.get("logic_summary") or "",
            )
        )
        for sku in rule.get("target_skus", []):
            add_edge(rid, _product_node_id(sku), EdgeRelation.PRICES, "SBQQ__PriceAction__c")
        for lq_id in rule.get("lookup_query_ids", []):
            add_edge(rid, f"lookup_query:{lq_id}", EdgeRelation.QUERIES, "SBQQ__LookupQuery__c")

    # 5. Discount Schedules
    for sched in snapshot.discount_schedules:
        sid = f"discount_schedule:{sched['Id']}"
        tiers = len(sched.get("tiers", []))
        add_node(
            EstateNode(
                id=sid,
                kind=NodeKind.DISCOUNT_SCHEDULE,
                name=sched["Name"],
                source_object="SBQQ__DiscountSchedule__c",
                source_id=sched["Id"],
                active=True,
                complexity_score=_clamp_score(25 + tiers * 5),
                disposition=Disposition.MIGRATE_MINIMAL,
                target_rc_capability="Volume / Tiered Adjustment Pricing Element",
                rationale=f"{tiers}-tier {sched.get('SBQQ__Type__c', 'Slab')} schedule.",
            )
        )
        for sku in sched.get("target_skus", []):
            add_edge(
                sid,
                _product_node_id(sku),
                EdgeRelation.DISCOUNTS,
                "SBQQ__DiscountSchedule__c",
            )

    # 6. QCP Scripts (always human-guided redesign)
    for qcp in snapshot.qcp_scripts:
        qid = f"qcp:{qcp['Id']}"
        code = qcp.get("code", "")
        qcp_analysis = analyze_qcp_script(code, known_skus)
        referenced = qcp.get("referenced_skus") or qcp_analysis.referenced_skus
        add_node(
            EstateNode(
                id=qid,
                kind=NodeKind.QCP,
                name=qcp["Name"],
                source_object="SBQQ__CustomScript__c",
                source_id=qcp["Id"],
                active=True,
                complexity_score=_clamp_score(
                    55 + len(referenced) * 10 + len(qcp_analysis.hooks) * 5
                ),
                disposition=Disposition.REDESIGN_FOR_RC,
                target_rc_capability="Pricing Procedure + Context Definition (Human-Guided)",
                rationale=(
                    "Custom QCP JavaScript logic requires deterministic parsing + "
                    "architect redesign."
                ),
                attributes={
                    "quote_fields": qcp.get("SBQQ__QuoteFields__c", []),
                    "quote_line_fields": qcp.get("SBQQ__QuoteLineFields__c", []),
                    "referenced_skus": referenced,
                    "qcp_hooks": qcp_analysis.hooks,
                    "mutated_fields": qcp_analysis.mutated_fields,
                },
            )
        )
        for sku in referenced:
            add_edge(
                qid,
                _product_node_id(sku),
                EdgeRelation.EXECUTES_QCP,
                "QCP JS AST/Token reference",
            )

    # 7. Integrations, Apex Classes & Flows
    integration_by_name: dict[str, str] = {}
    for integ in snapshot.integrations:
        iid = f"integration:{integ['Id']}"
        integration_by_name[integ["Name"]] = iid
        coexist = bool(integ.get("CoexistenceCritical", False))
        add_node(
            EstateNode(
                id=iid,
                kind=NodeKind.INTEGRATION,
                name=integ["Name"],
                source_object="NamedCredential / Integration",
                source_id=integ["Id"],
                active=True,
                complexity_score=70 if coexist else 45,
                disposition=(
                    Disposition.COEXIST_TEMPORARILY if coexist else Disposition.REDESIGN_FOR_RC
                ),
                target_rc_capability=f"TM Forum / MuleSoft Bridge ({integ.get('Protocol', 'API')})",
                rationale=integ.get("summary") or "",
            )
        )

    for apex in snapshot.apex_classes:
        aid = f"apex:{apex['Id']}"
        body = apex.get("Body") or ""
        ax_analysis = analyze_apex_class(body, known_skus) if body else None
        skus = apex.get("referenced_skus") or (ax_analysis.referenced_skus if ax_analysis else [])
        integs = apex.get("referenced_integrations") or (
            ax_analysis.callouts if ax_analysis else []
        )
        all_inactive = bool(skus) and all(
            not nodes[_product_node_id(s)].active
            for s in skus
            if _product_node_id(s) in nodes
        )
        add_node(
            EstateNode(
                id=aid,
                kind=NodeKind.APEX_CLASS,
                name=apex["Name"],
                source_object="ApexClass",
                source_id=apex["Id"],
                active=not all_inactive,
                complexity_score=(
                    15
                    if all_inactive
                    else _clamp_score(50 + apex.get("LinesOfCode", 50) // 10)
                ),
                disposition=(
                    Disposition.RETIRE_OR_CONSOLIDATE
                    if all_inactive
                    else Disposition.REDESIGN_FOR_RC
                ),
                target_rc_capability=(
                    "Retire deprecated Apex"
                    if all_inactive
                    else "Revenue Cloud API / Declarative Pricing"
                ),
                rationale=apex.get("body_summary") or "",
            )
        )
        for sku in skus:
            add_edge(aid, _product_node_id(sku), EdgeRelation.CALLS_APEX, "ApexClass SKU reference")
        for integ_name in integs:
            if integ_name in integration_by_name:
                add_edge(
                    aid,
                    integration_by_name[integ_name],
                    EdgeRelation.INTEGRATES_WITH,
                    "ApexClass callout",
                )

    for flow in snapshot.flows:
        flid = f"flow:{flow['Id']}"
        active = bool(flow.get("Active", True))
        add_node(
            EstateNode(
                id=flid,
                kind=NodeKind.FLOW,
                name=flow["Name"],
                source_object="Flow",
                source_id=flow["Id"],
                active=active,
                complexity_score=35 if active else 10,
                disposition=(
                    Disposition.REDESIGN_FOR_RC
                    if active
                    else Disposition.RETIRE_OR_CONSOLIDATE
                ),
                target_rc_capability="Revenue Cloud Policy-Driven Approval / Flow",
                rationale=flow.get("summary") or "",
            )
        )
        for sku in flow.get("referenced_skus", []):
            add_edge(flid, _product_node_id(sku), EdgeRelation.TRIGGERS_FLOW, "Flow entry criteria")

    for lwc in snapshot.lwc_components:
        lid = f"lwc:{lwc['Id']}"
        add_node(
            EstateNode(
                id=lid,
                kind=NodeKind.LWC,
                name=lwc["Name"],
                source_object="LightningComponentBundle",
                source_id=lwc["Id"],
                active=bool(lwc.get("Active", True)),
                complexity_score=30,
                disposition=Disposition.REDESIGN_FOR_RC,
                target_rc_capability="Revenue Cloud Extension LWC",
                rationale=lwc.get("summary") or "Custom CPQ LWC component retargeted to RLM APIs.",
            )
        )
        for sku in lwc.get("referenced_skus", []):
            add_edge(lid, _product_node_id(sku), EdgeRelation.CALLS_APEX, "LWC SKU binding")

    for vf in snapshot.visualforce_pages:
        vid = f"vf:{vf['Id']}"
        add_node(
            EstateNode(
                id=vid,
                kind=NodeKind.VISUALFORCE,
                name=vf["Name"],
                source_object="ApexPage",
                source_id=vf["Id"],
                complexity_score=45,
                disposition=Disposition.REDESIGN_FOR_RC,
                target_rc_capability="Replace with Reusable LWC / RLM Configurator",
                rationale=vf.get("summary")
                or "Legacy Visualforce page replaced with LWC.",
            )
        )
        for sku in vf.get("referenced_skus", []):
            add_edge(
                vid,
                _product_node_id(sku),
                EdgeRelation.CALLS_APEX,
                "Visualforce quote extension",
            )

    for epc in snapshot.vlocity_epc_catalogs:
        eid = f"vlocity:{epc['Id']}"
        add_node(
            EstateNode(
                id=eid,
                kind=NodeKind.VLOCITY_EPC,
                name=epc["Name"],
                source_object="vlocity_cmt__Catalog__c",
                source_id=epc["Id"],
                complexity_score=55,
                disposition=Disposition.COEXIST_TEMPORARILY,
                target_rc_capability="Comms Cloud EPC Coexistence / Phased Consolidation",
                rationale="Industries EPC footprint triggers §5.4 Platform Decision Gate.",
            )
        )

    for brule in snapshot.billing_schedules:
        bid = f"billing:{brule['Id']}"
        add_node(
            EstateNode(
                id=bid,
                kind=NodeKind.BILLING_SCHEDULE,
                name=brule["Name"],
                source_object="blng__BillingRule__c",
                source_id=brule["Id"],
                complexity_score=40,
                disposition=Disposition.REDESIGN_FOR_RC,
                target_rc_capability="Revenue Cloud Billing Schedule / TMF678 ERP Boundary",
                rationale=brule.get("summary")
                or "Legacy Salesforce Billing rule mapped to RLM/TMF678.",
            )
        )
        for sku in brule.get("referenced_skus", []):
            add_edge(bid, _product_node_id(sku), EdgeRelation.PRICES, "Billing treatment linkage")

    for rep in snapshot.analytics_reports:
        rid = f"report:{rep['Id']}"
        add_node(
            EstateNode(
                id=rid,
                kind=NodeKind.REPORT,
                name=rep["Name"],
                source_object="Report",
                source_id=rep["Id"],
                complexity_score=20,
                disposition=Disposition.REDESIGN_FOR_RC,
                target_rc_capability="Revenue Cloud Commercial / AssetStatePeriod Report",
                rationale=f"Report folder: {rep.get('FolderName', 'CPQ Analytics')}",
            )
        )
        for sku in rep.get("referenced_skus", []):
            add_edge(rid, _product_node_id(sku), EdgeRelation.QUERIES, "Report data dependency")

    for dash in snapshot.dashboards:
        did = f"dashboard:{dash['Id']}"
        add_node(
            EstateNode(
                id=did,
                kind=NodeKind.DASHBOARD,
                name=dash.get("Title") or dash.get("Name", dash["Id"]),
                source_object="Dashboard",
                source_id=dash["Id"],
                complexity_score=25,
                disposition=Disposition.REDESIGN_FOR_RC,
                target_rc_capability="Cross-System Coexistence Dashboard",
                rationale="Executive dashboard combining CPQ and Revenue Cloud metrics.",
            )
        )

    for ps in snapshot.permission_sets:
        pid = f"permset:{ps['Id']}"
        add_node(
            EstateNode(
                id=pid,
                kind=NodeKind.PERMISSION_SET,
                name=ps.get("Label") or ps["Name"],
                source_object="PermissionSet",
                source_id=ps["Id"],
                complexity_score=15,
                disposition=Disposition.MIGRATE_MINIMAL,
                target_rc_capability="Revenue Cloud PSL & Personas Security Model",
                rationale="Map legacy CPQ permissions to Revenue Cloud permission set groups.",
            )
        )

    # SFI / Vlocity CME EPC, Pricing Matrices, Decomposition, and OmniStudio graphs
    sfi = snapshot.vlocity_epc_details
    if sfi:
        for cat in sfi.get("catalogs", []):
            cid = f"vlocity:{cat['Id']}"
            add_node(
                EstateNode(
                    id=cid,
                    kind=NodeKind.VLOCITY_EPC,
                    name=cat["Name"],
                    source_object="vlocity_cmt__Catalog__c",
                    source_id=cat["Id"],
                    complexity_score=45,
                    disposition=Disposition.REDESIGN_FOR_RC,
                    target_rc_capability="Revenue Cloud PCM Catalog Classification",
                    rationale="SFI catalog translates to Core Revenue Cloud PCM catalog.",
                )
            )
        for pci in sfi.get("product_child_items", []):
            parent_sku = pci.get("ParentSKU", "")
            child_sku = pci.get("ChildSKU", "")
            add_edge(
                _product_node_id(parent_sku),
                _product_node_id(child_sku),
                EdgeRelation.HAS_OPTION,
                "vlocity_cmt__ProductChildItem__c",
            )
        for crule in sfi.get("context_rules", []):
            crid = f"sfirule:{crule['Id']}"
            src_sku = crule.get("SourceSKU", "")
            tgt_sku = crule.get("TargetSKU", "")
            add_node(
                EstateNode(
                    id=crid,
                    kind=NodeKind.PRODUCT_RULE,
                    name=crule["Name"],
                    source_object="vlocity_cmt__ContextRule__c",
                    source_id=crule["Id"],
                    family=_parent_family(nodes, src_sku),
                    active=bool(crule.get("Active", True)),
                    complexity_score=40,
                    disposition=Disposition.MIGRATE_MINIMAL,
                    target_rc_capability="PCM Constraint & Qualification Rule",
                    rationale=crule.get("ConditionSummary", ""),
                )
            )
            add_edge(crid, _product_node_id(src_sku), EdgeRelation.CONSTRAINS, "SFI ContextRule")
            add_edge(crid, _product_node_id(tgt_sku), EdgeRelation.CONSTRAINS, "SFI ContextRule")
        for matrix in sfi.get("calculation_matrices", []):
            mid = f"sfimatrix:{matrix['Id']}"
            targets = matrix.get("TargetSKUs", [])
            fam = _parent_family(nodes, targets[0]) if targets else None
            add_node(
                EstateNode(
                    id=mid,
                    kind=NodeKind.LOOKUP_QUERY,
                    name=matrix["Name"],
                    source_object="vlocity_cmt__CalculationMatrix__c",
                    source_id=matrix["Id"],
                    family=fam,
                    complexity_score=35,
                    disposition=Disposition.MIGRATE_MINIMAL,
                    target_rc_capability="Revenue Cloud DecisionMatrixDefinition",
                    rationale=(
                        "Vlocity Calculation Matrix maps directly to DecisionMatrixDefinition."
                    ),
                )
            )
            for sku in targets:
                add_edge(mid, _product_node_id(sku), EdgeRelation.PRICES, "SFI CalculationMatrix")
        for decomp in sfi.get("decomposition_relationships", []):
            did = f"sfidecomp:{decomp['Id']}"
            src_sku = decomp.get("SourceSKU", "")
            add_node(
                EstateNode(
                    id=did,
                    kind=NodeKind.INTEGRATION,
                    name=decomp["Name"],
                    source_object="vlocity_cmt__DecompositionRelationship__c",
                    source_id=decomp["Id"],
                    family=_parent_family(nodes, src_sku),
                    complexity_score=50,
                    disposition=Disposition.REDESIGN_FOR_RC,
                    target_rc_capability=f"DRO Fulfillment -> {decomp.get('TmfApi', 'TMF641')}",
                    rationale=f"Target CFS: {decomp.get('TargetCFSTag', '')}",
                )
            )
            add_edge(
                _product_node_id(src_sku),
                did,
                EdgeRelation.INTEGRATES_WITH,
                "SFI OM Decomposition",
            )
        for omni in sfi.get("omnistudio_components", []):
            oid = f"omni:{omni['Id']}"
            active = bool(omni.get("Active", True))
            targets = omni.get("TargetSKUs", [])
            fam = _parent_family(nodes, targets[0]) if targets else None
            add_node(
                EstateNode(
                    id=oid,
                    kind=NodeKind.FLOW,
                    name=omni["Name"],
                    source_object=omni.get("ComponentType", "OmniProcess"),
                    source_id=omni["Id"],
                    family=fam,
                    active=active,
                    complexity_score=65 if active else 15,
                    disposition=(
                        Disposition.REDESIGN_FOR_RC
                        if active
                        else Disposition.RETIRE_OR_CONSOLIDATE
                    ),
                    target_rc_capability=(
                        "RLM Guided Configurator / Integration Procedure"
                        if active
                        else "Retire inactive OmniStudio artifact"
                    ),
                    rationale=omni.get("Summary", ""),
                )
            )
            for sku in targets:
                add_edge(oid, _product_node_id(sku), EdgeRelation.TRIGGERS_FLOW, "OmniStudio flow")

    return nodes, edges


def _filter_by_family(
    nodes: dict[str, EstateNode],
    edges: list[EstateEdge],
    family_filter: str,
) -> tuple[dict[str, EstateNode], list[EstateEdge]]:
    """Keep products in `family_filter` and all connected non-product dependencies."""
    nx_graph = nx.DiGraph()
    for node_id in nodes:
        nx_graph.add_node(node_id)
    for edge in edges:
        nx_graph.add_edge(edge.source_id, edge.target_id)

    matching_products = {
        nid
        for nid, node in nodes.items()
        if node.kind == NodeKind.PRODUCT
        and node.family
        and node.family.lower() == family_filter.lower()
    }
    other_products = {
        nid
        for nid, node in nodes.items()
        if node.kind == NodeKind.PRODUCT and nid not in matching_products
    }

    # Include non-product nodes reachable in the undirected projection from matching products
    undirected = nx_graph.to_undirected()
    undirected.remove_nodes_from(other_products)
    kept_ids: set[str] = set()
    for pid in matching_products:
        kept_ids.update(nx.node_connected_component(undirected, pid))

    filtered_nodes = {nid: nodes[nid] for nid in kept_ids if nid in nodes}
    filtered_edges = [
        e for e in edges if e.source_id in filtered_nodes and e.target_id in filtered_nodes
    ]
    return filtered_nodes, filtered_edges


def _compute_clusters(
    nodes: dict[str, EstateNode],
    edges: list[EstateEdge],
) -> list[EstateCluster]:
    nx_graph = nx.DiGraph()
    for nid in nodes:
        nx_graph.add_node(nid)
    for edge in edges:
        nx_graph.add_edge(edge.source_id, edge.target_id)

    clusters: list[EstateCluster] = []
    for idx, component in enumerate(
        sorted(nx.weakly_connected_components(nx_graph), key=lambda c: (-len(c), sorted(c)[0])),
        start=1,
    ):
        comp_ids = sorted(component)
        families = sorted({nodes[nid].family for nid in comp_ids if nodes[nid].family})
        max_comp = max(nodes[nid].complexity_score for nid in comp_ids)
        clusters.append(
            EstateCluster(
                cluster_id=f"cluster-{idx:02d}",
                node_ids=comp_ids,
                primary_families=families,
                max_complexity=max_comp,
            )
        )
    return clusters


def discover_snapshot(
    snapshot: EstateSnapshot,
    family_filter: str | None = None,
) -> EstateGraph:
    """Build an EstateGraph and summary from an in-memory EstateSnapshot."""
    nodes, edges = _build_full_graph(snapshot)

    if family_filter:
        nodes, edges = _filter_by_family(nodes, edges, family_filter)

    clusters = _compute_clusters(nodes, edges)
    node_list = sorted(nodes.values(), key=lambda n: (-n.complexity_score, n.id))

    kind_counts = Counter(n.kind.value for n in node_list)
    disp_counts = Counter(n.disposition.value for n in node_list)
    avg_complexity = (
        round(sum(n.complexity_score for n in node_list) / len(node_list), 1)
        if node_list
        else 0.0
    )

    summary = EstateSummary(
        total_nodes=len(node_list),
        total_edges=len(edges),
        counts_by_kind=dict(sorted(kind_counts.items())),
        counts_by_disposition=dict(sorted(disp_counts.items())),
        average_complexity=avg_complexity,
        cluster_count=len(clusters),
    )

    return EstateGraph(
        estate_name=snapshot.estate_name,
        family_filter=family_filter,
        nodes=node_list,
        edges=edges,
        clusters=clusters,
        summary=summary,
    )


def discover_estate(
    source_dir: Path,
    family_filter: str | None = None,
) -> EstateGraph:
    """Scan a CPQ estate snapshot directory and construct its dependency graph."""
    snapshot = load_estate_snapshot(source_dir)
    return discover_snapshot(snapshot, family_filter=family_filter)


def render_markdown_report(graph: EstateGraph) -> str:
    """Render an executive-friendly Markdown assessment report from an EstateGraph."""
    lines = [
        f"# RISE Discover Assessment - {graph.estate_name}",
        "",
        f"- **Generated:** {graph.generated_at.isoformat()}",
        f"- **Family filter:** {graph.family_filter or 'All families'}",
        f"- **Total components:** {graph.summary.total_nodes}",
        f"- **Dependency edges:** {graph.summary.total_edges}",
        f"- **Connected migration clusters:** {graph.summary.cluster_count}",
        f"- **Average complexity score:** {graph.summary.average_complexity}/100",
        "",
        "## Inventory by Component Type",
        "",
        "| Component Type | Count |",
        "|---|---:|",
    ]
    for kind, count in graph.summary.counts_by_kind.items():
        lines.append(f"| {kind} | {count} |")

    lines.extend(
        [
            "",
            "## Recommended Migration Disposition",
            "",
            "| Disposition | Count |",
            "|---|---:|",
        ]
    )
    for disp, count in graph.summary.counts_by_disposition.items():
        lines.append(f"| {disp} | {count} |")

    lines.extend(
        [
            "",
            "## Highest-Complexity Components",
            "",
            "| Component | Type | Complexity | Disposition | Target Revenue Cloud Capability |",
            "|---|---|---:|---|---|",
        ]
    )
    for node in graph.nodes[:10]:
        lines.append(
            f"| {node.name} (`{node.id}`) | {node.kind.value} | {node.complexity_score} | "
            f"{node.disposition.value} | {node.target_rc_capability} |"
        )

    return "\n".join(lines) + "\n"
