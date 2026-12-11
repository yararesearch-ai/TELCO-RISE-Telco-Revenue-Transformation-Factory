<script lang="ts">
	import { onMount } from 'svelte';
	import DependencyFlow from '$lib/DependencyFlow.svelte';
	import type {
		AssuranceRunResult,
		EstateGraph,
		EstateNode,
		RegistryRecord,
		RoiEstimate
	} from '$lib/types';

	type ViewId = 'roi' | 'graph' | 'registry' | 'assure';

	let activeView = $state<ViewId>('roi');
	let familyFilter = $state('Enterprise Connectivity');
	let loading = $state(false);
	let errorMsg = $state<string | null>(null);

	let graph = $state<EstateGraph | null>(null);
	let selectedNode = $state<EstateNode | null>(null);
	let registry = $state<RegistryRecord[]>([]);
	let assurance = $state<AssuranceRunResult | null>(null);
	let roi = $state<RoiEstimate | null>(null);

	let roiForm = $state({
		scenario: 'selective_transformation',
		product_count: 400,
		annual_quotes: 2400,
		avg_quote_turnaround_days: '5.0',
		manual_approvals_pct: '35.0',
		order_fallout_pct: '8.0',
		annual_cpq_maintenance_eur: '850000.00',
		annual_revenue_eur: '120000000.00'
	});

	async function loadAll() {
		loading = true;
		errorMsg = null;
		try {
			const qs = familyFilter ? `?family=${encodeURIComponent(familyFilter)}` : '';
			const [gRes, rRes, aRes, roiRes] = await Promise.all([
				fetch(`/api/discover${qs}`),
				fetch('/api/registry'),
				fetch('/api/assure', {
					method: 'POST',
					headers: { 'content-type': 'application/json' },
					body: JSON.stringify({ use_registry: true })
				}),
				fetch('/api/roi/estimate', {
					method: 'POST',
					headers: { 'content-type': 'application/json' },
					body: JSON.stringify(roiForm)
				})
			]);
			if (!gRes.ok) throw new Error('Failed to load discovery graph from API.');
			graph = await gRes.json();
			registry = rRes.ok ? await rRes.json() : [];
			assurance = aRes.ok ? await aRes.json() : null;
			roi = roiRes.ok ? await roiRes.json() : null;
		} catch (err) {
			errorMsg = err instanceof Error ? err.message : 'Unable to reach TELCO RISE API.';
		} finally {
			loading = false;
		}
	}

	async function syncRegistry() {
		loading = true;
		try {
			const res = await fetch('/api/registry/sync', {
				method: 'POST',
				headers: { 'content-type': 'application/json' },
				body: JSON.stringify({ family: familyFilter || null })
			});
			if (res.ok) {
				registry = await res.json();
			}
		} finally {
			loading = false;
		}
	}

	async function approveEntity(entityId: string) {
		const res = await fetch('/api/registry/approve', {
			method: 'POST',
			headers: { 'content-type': 'application/json' },
			body: JSON.stringify({ entity_id: entityId, actor: 'control-tower-architect' })
		});
		if (res.ok) {
			await loadAll();
		}
	}

	async function recalculateRoi(event: SubmitEvent) {
		event.preventDefault();
		const res = await fetch('/api/roi/estimate', {
			method: 'POST',
			headers: { 'content-type': 'application/json' },
			body: JSON.stringify(roiForm)
		});
		if (res.ok) {
			roi = await res.json();
		}
	}

	onMount(() => {
		loadAll();
	});
</script>

<div class="min-h-screen bg-slate-950 text-slate-100">
	<header class="border-b border-slate-800 bg-slate-900/70 px-6 py-4">
		<div class="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4">
			<div>
				<h1 class="text-lg font-semibold text-sky-400">
					TELCO RISE — Transformation Control Tower
				</h1>
				<p class="text-xs text-slate-400">
					{graph ? graph.estate_name : 'Connecting to Python Core API...'}
				</p>
			</div>
			<div class="flex items-center gap-2">
				<label class="text-xs text-slate-400" for="family-filter">Family</label>
				<input
					id="family-filter"
					bind:value={familyFilter}
					class="rounded border border-slate-700 bg-slate-950 px-2.5 py-1 text-sm"
				/>
				<button
					type="button"
					onclick={loadAll}
					class="rounded bg-sky-500 px-3 py-1.5 text-xs font-semibold text-slate-950 hover:bg-sky-400"
				>
					{loading ? 'Refreshing...' : 'Refresh'}
				</button>
			</div>
		</div>
		<nav aria-label="Control Tower Sections" class="mx-auto mt-4 flex max-w-7xl gap-2 overflow-x-auto">
			{#each [
				['roi', '1. Business Value & ROI'],
				['graph', '2. Dependency Graph'],
				['registry', '3. Control Plane & Approvals'],
				['assure', '4. Revenue Equivalence']
			] as [id, label]}
				<button
					type="button"
					aria-current={activeView === id ? 'page' : undefined}
					onclick={() => (activeView = id as ViewId)}
					class={`shrink-0 border-b-2 px-3 py-2 text-sm font-medium ${
						activeView === id
							? 'border-sky-400 text-sky-300'
							: 'border-transparent text-slate-400 hover:text-slate-200'
					}`}
				>
					{label}
				</button>
			{/each}
		</nav>
	</header>

	<main class="mx-auto max-w-7xl px-6 py-6">
		{#if errorMsg}
			<div role="alert" class="mb-4 rounded-lg border border-amber-700 bg-amber-950/60 p-3 text-sm text-amber-200">
				{errorMsg} Start the backend with <code>uv run rise-api</code>.
			</div>
		{/if}

		{#if graph}
			<section class="mb-6 grid grid-cols-2 gap-4 sm:grid-cols-4">
				<div class="rounded-lg border border-slate-800 bg-slate-900/60 p-4">
					<div class="text-xs text-slate-400">Discovered Components</div>
					<div class="mt-1 text-2xl font-semibold">{graph.summary.total_nodes}</div>
				</div>
				<div class="rounded-lg border border-slate-800 bg-slate-900/60 p-4">
					<div class="text-xs text-slate-400">Dependency Edges</div>
					<div class="mt-1 text-2xl font-semibold">{graph.summary.total_edges}</div>
				</div>
				<div class="rounded-lg border border-slate-800 bg-slate-900/60 p-4">
					<div class="text-xs text-slate-400">Average Complexity</div>
					<div class="mt-1 text-2xl font-semibold">{graph.summary.average_complexity}/100</div>
				</div>
				<div class="rounded-lg border border-slate-800 bg-slate-900/60 p-4">
					<div class="text-xs text-slate-400">Migration Clusters</div>
					<div class="mt-1 text-2xl font-semibold">{graph.summary.cluster_count}</div>
				</div>
			</section>
		{/if}

		{#if activeView === 'roi'}
			<div class="grid gap-6 lg:grid-cols-2">
				<form onsubmit={recalculateRoi} class="space-y-3 rounded-lg border border-slate-800 bg-slate-900/60 p-5">
					<h2 class="text-base font-semibold">Editable Business Case Inputs</h2>
					<div class="grid gap-3 sm:grid-cols-2">
						<label class="text-xs text-slate-300">
							Transformation Scenario
							<select bind:value={roiForm.scenario} class="mt-1 w-full rounded border border-slate-700 bg-slate-950 p-2 text-sm">
								<option value="minimal_migration">Minimal Migration</option>
								<option value="selective_transformation">Selective Transformation</option>
								<option value="business_reinvention">Business Reinvention</option>
							</select>
						</label>
						<label class="text-xs text-slate-300">
							Products
							<input type="number" bind:value={roiForm.product_count} class="mt-1 w-full rounded border border-slate-700 bg-slate-950 p-2 text-sm" />
						</label>
						<label class="text-xs text-slate-300">
							Annual Quotes
							<input type="number" bind:value={roiForm.annual_quotes} class="mt-1 w-full rounded border border-slate-700 bg-slate-950 p-2 text-sm" />
						</label>
						<label class="text-xs text-slate-300">
							Quote Turnaround (Days)
							<input type="text" bind:value={roiForm.avg_quote_turnaround_days} class="mt-1 w-full rounded border border-slate-700 bg-slate-950 p-2 text-sm" />
						</label>
					</div>
					<button type="submit" class="rounded bg-sky-500 px-4 py-2 text-xs font-semibold text-slate-950 hover:bg-sky-400">
						Recalculate ROI
					</button>
				</form>

				{#if roi}
					<div class="rounded-lg border border-slate-800 bg-slate-900/60 p-5">
						<h2 class="text-base font-semibold">Projected Business Value</h2>
						<dl class="mt-3 grid grid-cols-2 gap-3 text-sm">
							<div><dt class="text-xs text-slate-400">Est. Investment</dt><dd class="font-semibold">EUR {roi.estimated_investment_eur}</dd></div>
							<div><dt class="text-xs text-slate-400">Payback Period</dt><dd class="font-semibold">{roi.payback_months} months</dd></div>
							<div><dt class="text-xs text-slate-400">Annual Op Savings</dt><dd class="font-semibold text-emerald-400">EUR {roi.annual_operational_savings_eur}</dd></div>
							<div><dt class="text-xs text-slate-400">Target Quote Time</dt><dd class="font-semibold">{roi.projected_quote_turnaround_days} days</dd></div>
						</dl>
						<p class="mt-3 text-xs text-slate-300"><strong>Confidence:</strong> {roi.confidence_level}</p>
						<ul class="mt-2 list-disc space-y-1 pl-4 text-xs text-slate-400">
							{#each roi.assumptions as item}
								<li>{item}</li>
							{/each}
						</ul>
					</div>
				{/if}
			</div>
		{:else if activeView === 'graph' && graph}
			<div class="grid gap-4 lg:grid-cols-[1fr_320px]">
				<DependencyFlow {graph} onSelectNode={(n) => (selectedNode = n)} />
				<aside class="rounded-lg border border-slate-800 bg-slate-900/60 p-4 text-sm">
					<h2 class="font-semibold text-sky-400">Component Inspector</h2>
					{#if selectedNode}
						<p class="mt-2 font-semibold">{selectedNode.name}</p>
						<p class="text-xs text-slate-400">{selectedNode.kind} · {selectedNode.disposition}</p>
						<p class="mt-2 text-xs"><strong>Complexity:</strong> {selectedNode.complexity_score}/100</p>
						<p class="mt-1 text-xs"><strong>Target RC:</strong> {selectedNode.target_rc_capability}</p>
						<p class="mt-2 text-xs text-slate-300">{selectedNode.rationale}</p>
					{:else}
						<p class="mt-2 text-xs text-slate-400">Click any node in the Svelte Flow graph to inspect its target Revenue Cloud mapping.</p>
					{/if}
				</aside>
			</div>
		{:else if activeView === 'registry'}
			<div class="space-y-4">
				<div class="flex items-center justify-between">
					<h2 class="text-base font-semibold">Migration Control Plane Registry</h2>
					<button
						type="button"
						onclick={syncRegistry}
						class="rounded border border-sky-500 px-3 py-1.5 text-xs font-semibold text-sky-300 hover:bg-sky-950"
					>
						Sync Registry from Estate
					</button>
				</div>
				<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
				<div tabindex="0" role="region" aria-label="Migration Registry Table" class="table-wrapper rounded-lg border border-slate-800 bg-slate-900/60">
					<table class="rise-table text-sm">
						<thead>
							<tr class="border-b border-slate-800 text-left text-xs text-slate-400">
								<th class="p-3">Entity</th>
								<th class="p-3">Type</th>
								<th class="p-3">State</th>
								<th class="p-3">Target Capability</th>
								<th class="p-3">Action</th>
							</tr>
						</thead>
						<tbody>
							{#each registry as rec}
								<tr class="border-b border-slate-800/70">
									<th class="p-3">{rec.name}</th>
									<td data-label="Type" class="p-3 text-slate-300">{rec.entity_kind}</td>
									<td data-label="State" class="p-3">
										<span class="rounded bg-slate-800 px-2 py-0.5 text-xs">{rec.state}</span>
									</td>
									<td data-label="Target Capability" class="p-3 text-xs text-slate-300">{rec.target_capability}</td>
									<td data-label="Action" class="p-3">
										{#if rec.state === 'awaiting_approval'}
											<button
												type="button"
												onclick={() => approveEntity(rec.entity_id)}
												class="rounded bg-emerald-500 px-2.5 py-1 text-xs font-semibold text-slate-950 hover:bg-emerald-400"
											>
												Approve
											</button>
										{:else}
											<span class="text-xs text-slate-500">{rec.approved_by || '—'}</span>
										{/if}
									</td>
								</tr>
							{/each}
						</tbody>
					</table>
				</div>
			</div>
		{:else if activeView === 'assure' && assurance}
			<div class="space-y-4">
				<p class="text-xs text-slate-400">
					Approved QCP Proposals: {assurance.approved_proposal_ids.join(', ') || 'None (baseline)'}
				</p>
				<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
				<div tabindex="0" role="region" aria-label="Revenue Equivalence Table" class="table-wrapper rounded-lg border border-slate-800 bg-slate-900/60">
					<table class="rise-table text-sm">
						<thead>
							<tr class="border-b border-slate-800 text-left text-xs text-slate-400">
								<th class="p-3">Scenario</th>
								<th class="p-3">CPQ MRC</th>
								<th class="p-3">RC MRC</th>
								<th class="p-3">CPQ NRC</th>
								<th class="p-3">RC NRC</th>
								<th class="p-3">TCV Delta</th>
								<th class="p-3">Status</th>
							</tr>
						</thead>
						<tbody>
							{#each assurance.outcomes as item}
								<tr class="border-b border-slate-800/70">
									<th class="p-3">{item.scenario_id}: {item.scenario_name}</th>
									<td data-label="CPQ MRC" class="p-3">{item.source_snapshot.total_mrc}</td>
									<td data-label="RC MRC" class="p-3">{item.target_snapshot.total_mrc}</td>
									<td data-label="CPQ NRC" class="p-3">{item.source_snapshot.total_nrc}</td>
									<td data-label="RC NRC" class="p-3">{item.target_snapshot.total_nrc}</td>
									<td data-label="TCV Delta" class="p-3">{item.report.tcv_delta}</td>
									<td data-label="Status" class="p-3">
										<span class={`rounded px-2 py-0.5 text-xs font-semibold ${
											item.report.status === 'matched'
												? 'bg-emerald-950 text-emerald-300'
												: 'bg-amber-950 text-amber-300'
										}`}>
											{item.report.status}
										</span>
									</td>
								</tr>
							{/each}
						</tbody>
					</table>
				</div>
			</div>
		{/if}
	</main>
</div>
