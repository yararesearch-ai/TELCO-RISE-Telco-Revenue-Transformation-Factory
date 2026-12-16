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

export interface TargetArchitectureSpec {
	estate_name: string;
	family_filter: string | null;
	recommended_platform: string;
	platform_rationale: string;
	rollout_pattern: string;
	tmf_mappings: Array<{
		tmf_id: string;
		tmf_name: string;
		layer: string;
		system_owner: string;
		source_entities: string[];
		target_capability: string;
		notes: string;
	}>;
	data_ownership_matrix: Array<{
		domain: string;
		system_of_record: string;
		coexistence_rule: string;
		sync_pattern: string;
	}>;
	mermaid_architecture: string;
	mermaid_sequence: string;
	architecture_decisions: string[];
}

export interface SfdmuDataPlan {
	bundle_name: string;
	estate_name: string;
	family_filter: string | null;
	output_dir: string;
	required_org_features: string[];
	gated_approvals: string[];
	csv_files: Record<string, number>;
	deployment_steps: Array<{
		step_order: number;
		phase: string;
		target_object: string;
		operation: string;
		record_count: number;
		command: string;
		rollback_hint: string;
	}>;
	rollback_plan: string[];
}

export interface CoexistenceAssessment {
	estate_name: string;
	family_filter: string | null;
	rollout_pattern: string;
	decomposition_plans: Array<{
		scenario_id: string;
		scenario_name: string;
		primary_sku: string;
		site_count: number;
		split_order_strategy: string;
		split_order_groups: string[];
		steps: Array<{
			sequence_order: number;
			task_name: string;
			layer: string;
			target_system: string;
			tmf_api: string;
			cfs_tag: string;
		}>;
	}>;
	macd_mappings: Array<{
		macd_operation: string;
		legacy_source: string;
		target_rc_model: string;
		coexistence_note: string;
	}>;
	coexistence_checks: Array<{
		check_id: string;
		domain: string;
		status: string;
		rule: string;
		remediation: string;
	}>;
}

export interface ReconciliationReport {
	estate_name: string;
	total_contracts: number;
	active_migrate_count: number;
	renewal_cohort_count: number;
	archive_only_count: number;
	variance_count: number;
	total_cpq_mrc: string;
	total_billing_mrc: string;
	total_variance_mrc: string;
	items: Array<{
		contract_id: string;
		account_name: string;
		primary_sku: string;
		disposition: string;
		status: string;
		cpq_mrc: string;
		billing_mrc: string;
		variance_mrc: string;
		notes: string;
	}>;
}

export interface InnovationPack {
	pack_id: string;
	name: string;
	category: string;
	summary: string;
	revenue_cloud_capabilities: string[];
	tm_forum_apis: string[];
	sample_offer: {
		sku: string;
		name: string;
	};
}

export interface DigitalMigrationTwin {
	estate_name: string;
	recommended_platform: string;
	rollout_pattern: string;
	total_discovered_components: number;
	mapped_offers_count: number;
	approved_proposals: string[];
	equivalence_scenarios_total: number;
	equivalence_matched_count: number;
	reconciled_contracts_count: number;
	variance_contracts_count: number;
	tm_forum_apis_covered: string[];
	readiness_score_pct: number;
	signoff_blockers: string[];
}

export interface AgentWorkforceReport {
	estate_name: string;
	executed_agents: string[];
	discovered_nodes: number;
	mapped_offers: number;
	proposals: Array<{
		agent_role: string;
		entity_id: string;
		entity_name: string;
		detected_hooks_or_callouts: string[];
		knowledge_sources: string[];
		proposal_summary: string;
		requires_human_approval: boolean;
	}>;
	modernisation_recommendations: Array<{
		component_id: string;
		component_name: string;
		component_type: string;
		action: string;
		target_capability: string;
		rationale: string;
	}>;
	reporting_items_count: number;
	tmf_apis_count: number;
	dro_scenarios_count: number;
	roi_payback_months: number;
	equivalence_matched: number;
	equivalence_total: number;
	reconciliation_variances: number;
	gate_status: string;
	next_action: string;
}

export interface TelecomScenarioLibraryReport {
	estate_name: string;
	total_scenarios: number;
	verified_count: number;
	attention_needed_count: number;
	counts_by_category: Record<string, number>;
	outcomes: Array<{
		scenario_id: string;
		category: string;
		name: string;
		status: string;
		evidence: string;
	}>;
}

export interface CustomerWorkshopPack {
	estate_name: string;
	executive_proposition: string;
	readiness_score_pct: number;
	selective_roi_payback_months: number;
	demo_moments: Array<{
		step_number: number;
		title: string;
		studio: string;
		evidence_summary: string;
	}>;
	mvp_scorecard: Array<{
		capability: string;
		criteria: string;
		status: string;
	}>;
}

export interface FederatedConsolidationPlan {
	source_orgs: string[];
	total_input_offers: number;
	global_master_count: number;
	duplicate_clusters_count: number;
	duplicate_clusters: Array<{
		cluster_key: string;
		recommended_master_sku: string;
		overlapping_skus: string[];
		rationale: string;
	}>;
}

export interface ExecutionEvent {
	timestamp: string;
	trace_id: string;
	operation: string;
	status: string;
	duration_ms: number;
	otel_enabled: boolean;
}

export interface OmniRuntimeItem {
	component_id: string;
	component_name: string;
	component_type: string;
	active: boolean;
	runtime_disposition: string;
	target_core_capability: string;
	notes: string;
}

export interface SfiCoreRuntimeReport {
	estate_name: string;
	managed_catalog_count: number;
	total_omnistudio_components: number;
	active_components_to_migrate: number;
	retire_candidates_count: number;
	recommended_strategy: string;
	prerequisite_checks: string[];
	items: OmniRuntimeItem[];
}

export interface TenantConnectionSummary {
	tenant_id: string;
	alias: string;
	org_type: string;
	login_url: string;
	username: string;
	has_secret: boolean;
	updated_at: string;
}

export interface RateCardIngestResult {
	estate_name: string;
	offer_sku: string;
	install_sku: string;
	output_dir: string;
	row_count: number;
	matched_fields: string[];
}
