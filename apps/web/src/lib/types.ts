export interface EstateNode {
	id: string;
	kind: string;
	name: string;
	source_object: string;
	source_id: string;
	family: string | null;
	active: boolean;
	complexity_score: number;
	disposition: string;
	target_rc_capability: string;
	rationale: string;
}

export interface EstateEdge {
	source_id: string;
	target_id: string;
	relation: string;
	evidence: string;
}

export interface EstateGraph {
	estate_name: string;
	family_filter: string | null;
	nodes: EstateNode[];
	edges: EstateEdge[];
	summary: {
		total_nodes: number;
		total_edges: number;
		counts_by_kind: Record<string, number>;
		counts_by_disposition: Record<string, number>;
		average_complexity: number;
		cluster_count: number;
	};
}

export interface RegistryRecord {
	entity_id: string;
	source_id: string;
	entity_kind: string;
	name: string;
	estate_name: string;
	state: string;
	target_capability: string;
	requires_human_approval: boolean;
	approved_by: string | null;
}

export interface EquivalenceOutcome {
	scenario_id: string;
	scenario_name: string;
	source_snapshot: {
		total_mrc: string;
		total_nrc: string;
		total_tcv: string;
	};
	target_snapshot: {
		total_mrc: string;
		total_nrc: string;
		total_tcv: string;
	};
	report: {
		status: string;
		mrc_delta: string;
		nrc_delta: string;
		tcv_delta: string;
		line_diffs: Array<{ sku: string; mrc_delta: string; nrc_delta: string; reason: string }>;
	};
}

export interface AssuranceRunResult {
	estate_name: string;
	approved_proposal_ids: string[];
	outcomes: EquivalenceOutcome[];
}

export interface RoiEstimate {
	scenario: string;
	estimated_investment_eur: string;
	estimated_duration_months: number;
	annual_operational_savings_eur: string;
	annual_revenue_upside_eur: string;
	projected_quote_turnaround_days: string;
	payback_months: string;
	confidence_level: string;
	assumptions: string[];
}
