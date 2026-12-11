<script lang="ts">
	import { onMount } from 'svelte';
	import DependencyFlow from '$lib/DependencyFlow.svelte';
	import type {
		AgentWorkforceReport,
		AssuranceRunResult,
		CoexistenceAssessment,
		CustomerWorkshopPack,
		DigitalMigrationTwin,
		EstateGraph,
		EstateNode,
		ExecutionEvent,
		FederatedConsolidationPlan,
		InnovationPack,
		ReconciliationReport,
		RegistryRecord,
		RoiEstimate,
		SfdmuDataPlan,
		TargetArchitectureSpec,
		TelecomScenarioLibraryReport
	} from '$lib/types';

	type ViewId =
		| 'roi'
		| 'graph'
		| 'registry'
		| 'assure'
		| 'architect'
		| 'bundle'
		| 'dro'
		| 'reconcile'
		| 'innovate'
		| 'agents'
		| 'about';

	const MIGRATION_PATHS: Array<{
		id: string;
		tag: string;
		title: string;
		summary: string;
	}> = [
		{
			id: 'Path 1',
			tag: 'CPQ + Billing',
			title: 'SF CPQ to Core RLM + DRO',
			summary: 'Converts SBQQ Price Rules, QCP JS, and Product Rules into PCM, Pricing Procedures, and DRO.'
		},
		{
			id: 'Path 2',
			tag: 'Vlocity CME',
			title: 'SFI Managed to Core RLM',
			summary: 'Translates vlocity_cmt EPC, Context Rules, and OM plans into native Revenue Cloud objects.'
		},
		{
			id: 'Path 3',
			tag: 'Industries Core',
			title: 'SFI to Standard OmniStudio',
			summary: 'Assesses OmniScripts, DataRaptors, and FlexCards for Standard OmniStudio runtime parity.'
		},
		{
			id: 'Path 4',
			tag: 'Rate Cards',
			title: 'Spreadsheets & Custom CPQ',
			summary: 'Ingests CSV telecom rate cards and custom calculators into RLM Decision Matrices.'
		},
		{
			id: 'Path 5',
			tag: 'M&A Federation',
			title: 'Multi-Org Consolidation',
			summary: 'Deduplicates 4-10 country orgs into a Global TMF620 core plus localized OpCo overlays.'
		},
		{
			id: 'Path 6',
			tag: 'Hybrid Bridge',
			title: 'Legacy BSS Coexistence',
			summary: 'Keeps Amdocs/Netcracker OCS billing intact via TMF620-TMF679 OpenAPI/RAML contracts.'
		},
		{
			id: 'Path 7',
			tag: 'Next-Gen',
			title: 'NaaS, CAMARA & Agentforce',
			summary: 'Models pooled/burst usage rating, wholesale splits, and deterministic Agentforce actions.'
		}
	];

	let activeView = $state<ViewId>('roi');
	let colorMode = $state<'dark' | 'light'>('dark');
	let familyFilter = $state('Enterprise Connectivity');
	let loading = $state(false);
	let errorMsg = $state<string | null>(null);

	let graph = $state<EstateGraph | null>(null);
	let selectedNode = $state<EstateNode | null>(null);
	let registry = $state<RegistryRecord[]>([]);
	let assurance = $state<AssuranceRunResult | null>(null);
	let roi = $state<RoiEstimate | null>(null);
	let arch = $state<TargetArchitectureSpec | null>(null);
	let bundle = $state<SfdmuDataPlan | null>(null);
	let dro = $state<CoexistenceAssessment | null>(null);
	let recon = $state<ReconciliationReport | null>(null);
	let packs = $state<InnovationPack[]>([]);
	let twin = $state<DigitalMigrationTwin | null>(null);
	let agentsReport = $state<AgentWorkforceReport | null>(null);
	let scenarioLibrary = $state<TelecomScenarioLibraryReport | null>(null);
	let workshopPack = $state<CustomerWorkshopPack | null>(null);
	let federatedPlan = $state<FederatedConsolidationPlan | null>(null);
	let executionEvents = $state<ExecutionEvent[]>([]);
	let workspaceMode = $state<'all' | 'executive' | 'engineering'>('all');
	let selectedPattern = $state('hybrid_bridge');
	let drawerOpen = $state(false);
	let mobileDrawer = $state<HTMLDialogElement | null>(null);

	const EXEC_VIEWS = new Set<ViewId>(['roi', 'architect', 'assure', 'reconcile', 'innovate']);
	const ENG_VIEWS = new Set<ViewId>(['graph', 'registry', 'assure', 'bundle', 'dro', 'agents']);

	const NAV_GROUPS: Array<{ title: string; items: Array<[ViewId, string]> }> = [
		{
			title: '01 - Discover & Value',
			items: [
				['roi', '1. Business Value & ROI'],
				['graph', '2. Dependency Graph'],
				['registry', '3. Control Plane & Approvals']
			]
		},
		{
			title: '02 - Transform & Migrate',
			items: [
				['architect', '5. Target Architecture'],
				['bundle', '6. Migration Bundle'],
				['dro', '7. DRO & Coexistence']
			]
		},
		{
			title: '03 - Assure & Accelerate',
			items: [
				['assure', '4. Revenue Equivalence'],
				['reconcile', '8. Asset & Billing'],
				['innovate', '9. Innovation & Twin'],
				['agents', '10. Agent Workforce']
			]
		}
	];

	const visibleNavGroups = $derived(
		NAV_GROUPS.map((group) => ({
			title: group.title,
			items: group.items.filter(([id]) => {
				if (workspaceMode === 'executive') return EXEC_VIEWS.has(id);
				if (workspaceMode === 'engineering') return ENG_VIEWS.has(id);
				return true;
			})
		})).filter((g) => g.items.length > 0)
	);

	function selectView(id: ViewId) {
		activeView = id;
		closeMobileDrawer();
	}

	function openMobileDrawer() {
		drawerOpen = true;
		mobileDrawer?.showModal();
	}

	function closeMobileDrawer() {
		drawerOpen = false;
		if (mobileDrawer?.open) {
			mobileDrawer.close();
		}
	}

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
			const droQs = qs
				? `${qs}&pattern=${encodeURIComponent(selectedPattern)}`
				: `?pattern=${encodeURIComponent(selectedPattern)}`;
			const [gRes, rRes, aRes, roiRes, archRes, bunRes, droRes, recRes, pRes, tRes, agRes, libRes, wsRes, fedRes, evRes] =
				await Promise.all([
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
					}),
					fetch(`/api/architect${qs}`),
					fetch('/api/deployment/bundle', {
						method: 'POST',
						headers: { 'content-type': 'application/json' },
						body: JSON.stringify({ family: familyFilter || null })
					}),
					fetch(`/api/fulfillment${droQs}`),
					fetch('/api/reconciliation'),
					fetch('/api/innovation/packs'),
					fetch(`/api/twin${qs}`),
					fetch('/api/agents/run', {
						method: 'POST',
						headers: { 'content-type': 'application/json' },
						body: JSON.stringify({ family: familyFilter || null })
					}),
					fetch('/api/assurance/library'),
					fetch(`/api/workshop${qs}`),
					fetch('/api/consolidate', {
						method: 'POST',
						headers: { 'content-type': 'application/json' },
						body: JSON.stringify({
							source_dirs: ['synthetic-data/euroconnect', 'synthetic-data/sfi-enterprise']
						})
					}),
					fetch('/api/observability/events?limit=15')
				]);
			if (!gRes.ok) throw new Error('Failed to load discovery graph from API.');
			graph = await gRes.json();
			registry = rRes.ok ? await rRes.json() : [];
			assurance = aRes.ok ? await aRes.json() : null;
			roi = roiRes.ok ? await roiRes.json() : null;
			arch = archRes.ok ? await archRes.json() : null;
			bundle = bunRes.ok ? await bunRes.json() : null;
			dro = droRes.ok ? await droRes.json() : null;
			recon = recRes.ok ? await recRes.json() : null;
			packs = pRes.ok ? await pRes.json() : [];
			twin = tRes.ok ? await tRes.json() : null;
			agentsReport = agRes.ok ? await agRes.json() : null;
			scenarioLibrary = libRes.ok ? await libRes.json() : null;
			workshopPack = wsRes.ok ? await wsRes.json() : null;
			federatedPlan = fedRes.ok ? await fedRes.json() : null;
			executionEvents = evRes.ok ? await evRes.json() : [];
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

	function applyColorMode(next: 'dark' | 'light', persist = true) {
		colorMode = next;
		document.documentElement.classList.toggle('dark', next === 'dark');
		const meta = document.querySelector('meta[name="color-scheme"]');
		if (meta) {
			meta.setAttribute('content', next);
		}
		if (persist) {
			try {
				localStorage.setItem('rise-color-scheme', next);
			} catch {
				// Storage unavailable; apply for current session only.
			}
		}
	}

	function toggleColorMode() {
		applyColorMode(colorMode === 'dark' ? 'light' : 'dark');
	}

	onMount(() => {
		const initial = document.documentElement.classList.contains('dark') ? 'dark' : 'light';
		applyColorMode(initial, false);

		const onStorage = (event: StorageEvent) => {
			if (event.key === 'rise-color-scheme' && (event.newValue === 'light' || event.newValue === 'dark')) {
				applyColorMode(event.newValue, false);
			}
		};
		window.addEventListener('storage', onStorage);
		loadAll();
		return () => window.removeEventListener('storage', onStorage);
	});
</script>

<div class="flex min-h-screen flex-col bg-background text-foreground">
	<header class="sticky top-0 z-20 border-b border-border bg-card/95 px-4 py-3 backdrop-blur-xs md:px-6">
		<div class="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-3">
			<div class="flex items-center gap-3">
				<button
					type="button"
					onclick={openMobileDrawer}
					aria-label="Open navigation menu"
					aria-expanded={drawerOpen}
					aria-controls="mobile-nav-drawer"
					class="inline-flex items-center justify-center rounded-md border border-border bg-card p-2 text-foreground shadow-xs hover:bg-muted focus-visible:outline-2 focus-visible:outline-ring md:hidden"
				>
					<svg aria-hidden="true" class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
						<path d="M4 6h16M4 12h16M4 18h16" />
					</svg>
				</button>
				<div>
					<h1 class="text-base font-semibold tracking-tight text-primary md:text-lg">
						TELCO RISE - Transformation Control Tower
					</h1>
					<p class="text-xs text-muted-foreground">
						{graph ? graph.estate_name : 'Connecting to Python Core API...'}
					</p>
				</div>
			</div>
			<div class="flex flex-wrap items-center gap-2">
				<div role="group" aria-label="Workspace mode" class="inline-flex rounded-md border border-border bg-background p-0.5 text-xs">
					{#each [['all', 'All'], ['executive', 'Executive'], ['engineering', 'Engineering']] as [mode, modeLabel]}
						<button
							type="button"
							aria-pressed={workspaceMode === mode}
							onclick={() => (workspaceMode = mode as 'all' | 'executive' | 'engineering')}
							class={`rounded px-2.5 py-1 font-medium transition-colors ${
								workspaceMode === mode
									? 'bg-primary text-primary-foreground'
									: 'text-muted-foreground hover:text-foreground'
							}`}
						>
							{modeLabel}
						</button>
					{/each}
				</div>
				<label class="text-xs text-muted-foreground" for="family-filter">Family</label>
				<input
					id="family-filter"
					bind:value={familyFilter}
					class="rounded-md border border-input bg-background px-2.5 py-1 text-sm text-foreground focus-visible:outline-2 focus-visible:outline-ring"
				/>
				<button
					type="button"
					onclick={loadAll}
					class="rounded-md bg-primary px-3 py-1.5 text-xs font-semibold text-primary-foreground shadow-xs transition-opacity hover:opacity-90 focus-visible:outline-2 focus-visible:outline-ring"
				>
					{loading ? 'Refreshing...' : 'Refresh'}
				</button>
				<button
					type="button"
					onclick={toggleColorMode}
					aria-label={colorMode === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'}
					aria-pressed={colorMode === 'dark'}
					class="inline-flex items-center gap-1.5 rounded-md border border-border bg-card px-2.5 py-1.5 text-xs font-medium text-foreground shadow-xs transition-colors hover:bg-muted focus-visible:outline-2 focus-visible:outline-ring"
				>
					{#if colorMode === 'dark'}
						<svg aria-hidden="true" class="h-3.5 w-3.5 text-accent" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
							<circle cx="12" cy="12" r="4" />
							<path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41" />
						</svg>
						<span>Light</span>
					{:else}
						<svg aria-hidden="true" class="h-3.5 w-3.5 text-primary" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
							<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z" />
						</svg>
						<span>Dark</span>
					{/if}
				</button>
			</div>
		</div>
	</header>

	<dialog
		id="mobile-nav-drawer"
		bind:this={mobileDrawer}
		aria-label="Control Tower Sections"
		onclose={() => (drawerOpen = false)}
		onclick={(e) => {
			if (e.target === mobileDrawer) closeMobileDrawer();
		}}
		class="m-0 h-dvh max-h-none w-72 border-r border-border bg-sidebar p-4 text-sidebar-foreground backdrop:bg-black/50"
	>
		<div class="mb-4 flex items-center justify-between border-b border-sidebar-border pb-3">
			<span class="text-xs font-semibold tracking-wider text-primary uppercase">Studios & Views</span>
			<button
				type="button"
				onclick={closeMobileDrawer}
				aria-label="Close navigation menu"
				class="rounded-md px-2 py-1 text-xs text-muted-foreground hover:bg-muted focus-visible:outline-2 focus-visible:outline-ring"
			>
				Close
			</button>
		</div>
		<nav aria-label="Mobile Control Tower Sections" class="space-y-4">
			{#each visibleNavGroups as group}
				<div>
					<div class="px-2 pb-1 text-[11px] font-semibold tracking-wider text-muted-foreground uppercase">
						{group.title}
					</div>
					<div class="space-y-1">
						{#each group.items as [id, label]}
							<button
								type="button"
								aria-current={activeView === id ? 'page' : undefined}
								onclick={() => selectView(id)}
								class={`w-full rounded-md px-3 py-2 text-left text-sm transition-colors ${
									activeView === id
										? 'bg-primary/12 font-semibold text-primary'
										: 'text-sidebar-foreground/85 hover:bg-muted/70 hover:text-foreground'
								}`}
							>
								{label}
							</button>
						{/each}
					</div>
				</div>
			{/each}
			<div class="border-t border-sidebar-border pt-3">
				<button
					type="button"
					aria-current={activeView === 'about' ? 'page' : undefined}
					onclick={() => selectView('about')}
					class={`flex w-full items-center gap-2 rounded-md px-3 py-2 text-left text-sm transition-colors ${
						activeView === 'about'
							? 'bg-primary/12 font-semibold text-primary'
							: 'text-sidebar-foreground/85 hover:bg-muted/70 hover:text-foreground'
					}`}
				>
					<svg aria-hidden="true" class="h-4 w-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
						<circle cx="12" cy="12" r="10" />
						<path d="M12 16v-4M12 8h.01" />
					</svg>
					<span>About TELCO RISE</span>
				</button>
			</div>
		</nav>
	</dialog>

	<div class="mx-auto flex w-full max-w-[1440px] flex-1">
		<aside
			aria-label="Control Tower Left Navigation"
			class="hidden w-64 shrink-0 border-r border-border bg-sidebar/70 px-3 py-4 md:block"
		>
			<nav aria-label="Control Tower Sections" class="sticky top-20 flex min-h-[calc(100dvh-7rem)] flex-col justify-between gap-4">
				<div class="space-y-4">
					{#each visibleNavGroups as group}
						<div>
							<div class="px-2.5 pb-1 text-[11px] font-semibold tracking-wider text-muted-foreground uppercase">
								{group.title}
							</div>
							<ul class="space-y-0.5">
								{#each group.items as [id, label]}
									<li>
										<button
											type="button"
											aria-current={activeView === id ? 'page' : undefined}
											onclick={() => selectView(id)}
											class={`w-full rounded-md border-l-2 px-3 py-1.5 text-left text-sm transition-colors focus-visible:outline-2 focus-visible:outline-ring ${
												activeView === id
													? 'border-primary bg-primary/12 font-semibold text-primary'
													: 'border-transparent text-muted-foreground hover:bg-muted/70 hover:text-foreground'
											}`}
										>
											{label}
										</button>
									</li>
								{/each}
							</ul>
						</div>
					{/each}
				</div>
				<div class="mt-auto border-t border-sidebar-border pt-2.5">
					<button
						type="button"
						aria-current={activeView === 'about' ? 'page' : undefined}
						onclick={() => selectView('about')}
						class={`flex w-full items-center gap-2 rounded-md border-l-2 px-3 py-1.5 text-left text-sm transition-colors focus-visible:outline-2 focus-visible:outline-ring ${
							activeView === 'about'
								? 'border-primary bg-primary/12 font-semibold text-primary'
								: 'border-transparent text-muted-foreground hover:bg-muted/70 hover:text-foreground'
						}`}
					>
						<svg aria-hidden="true" class="h-4 w-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
							<circle cx="12" cy="12" r="10" />
							<path d="M12 16v-4M12 8h.01" />
						</svg>
						<span>About TELCO RISE</span>
					</button>
				</div>
			</nav>
		</aside>

		<main class={`min-w-0 flex-1 px-4 md:px-6 ${activeView === 'about' ? 'py-3' : 'py-6'}`}>
		{#if errorMsg}
			<div role="alert" class="mb-4 rounded-lg border border-amber-500/40 bg-amber-500/10 p-3 text-sm text-amber-800 dark:text-amber-200">
				{errorMsg} Start the backend with <code>uv run rise-api</code>.
			</div>
		{/if}

		{#if graph && activeView !== 'about'}
			<section class="mb-6 grid grid-cols-2 gap-4 sm:grid-cols-4">
				<div class="rounded-lg border border-border bg-card p-4 shadow-xs">
					<div class="text-xs text-muted-foreground">Discovered Components</div>
					<div class="mt-1 text-2xl font-semibold">{graph.summary.total_nodes}</div>
				</div>
				<div class="rounded-lg border border-border bg-card p-4 shadow-xs">
					<div class="text-xs text-muted-foreground">Dependency Edges</div>
					<div class="mt-1 text-2xl font-semibold">{graph.summary.total_edges}</div>
				</div>
				<div class="rounded-lg border border-border bg-card p-4 shadow-xs">
					<div class="text-xs text-muted-foreground">Average Complexity</div>
					<div class="mt-1 text-2xl font-semibold">{graph.summary.average_complexity}/100</div>
				</div>
				<div class="rounded-lg border border-border bg-card p-4 shadow-xs">
					<div class="text-xs text-muted-foreground">Migration Clusters</div>
					<div class="mt-1 text-2xl font-semibold">{graph.summary.cluster_count}</div>
				</div>
			</section>
		{/if}

		{#if activeView === 'roi'}
			<div class="grid gap-6 lg:grid-cols-2">
				<form onsubmit={recalculateRoi} class="space-y-3 rounded-lg border border-border bg-card p-5 shadow-xs">
					<h2 class="text-base font-semibold">Editable Business Case Inputs</h2>
					<div class="grid gap-3 sm:grid-cols-2">
						<label class="text-xs text-muted-foreground">
							Transformation Scenario
							<select bind:value={roiForm.scenario} class="mt-1 w-full rounded-md border border-input bg-background p-2 text-sm text-foreground">
								<option value="minimal_migration">Minimal Migration</option>
								<option value="selective_transformation">Selective Transformation</option>
								<option value="business_reinvention">Business Reinvention</option>
							</select>
						</label>
						<label class="text-xs text-muted-foreground">
							Products
							<input type="number" bind:value={roiForm.product_count} class="mt-1 w-full rounded-md border border-input bg-background p-2 text-sm text-foreground" />
						</label>
						<label class="text-xs text-muted-foreground">
							Annual Quotes
							<input type="number" bind:value={roiForm.annual_quotes} class="mt-1 w-full rounded-md border border-input bg-background p-2 text-sm text-foreground" />
						</label>
						<label class="text-xs text-muted-foreground">
							Quote Turnaround (Days)
							<input type="text" bind:value={roiForm.avg_quote_turnaround_days} class="mt-1 w-full rounded-md border border-input bg-background p-2 text-sm text-foreground" />
						</label>
					</div>
					<button type="submit" class="rounded-md bg-primary px-4 py-2 text-xs font-semibold text-primary-foreground shadow-xs transition-opacity hover:opacity-90">
						Recalculate ROI
					</button>
				</form>

				{#if roi}
					<div class="rounded-lg border border-border bg-card p-5 shadow-xs">
						<h2 class="text-base font-semibold">Projected Business Value</h2>
						<dl class="mt-3 grid grid-cols-2 gap-3 text-sm">
							<div><dt class="text-xs text-muted-foreground">Est. Investment</dt><dd class="font-semibold">EUR {roi.estimated_investment_eur}</dd></div>
							<div><dt class="text-xs text-muted-foreground">Payback Period</dt><dd class="font-semibold">{roi.payback_months} months</dd></div>
							<div><dt class="text-xs text-muted-foreground">Annual Op Savings</dt><dd class="font-semibold text-emerald-700 dark:text-emerald-400">EUR {roi.annual_operational_savings_eur}</dd></div>
							<div><dt class="text-xs text-muted-foreground">Target Quote Time</dt><dd class="font-semibold">{roi.projected_quote_turnaround_days} days</dd></div>
						</dl>
						<p class="mt-3 text-xs text-foreground/85"><strong>Confidence:</strong> {roi.confidence_level}</p>
						<ul class="mt-2 list-disc space-y-1 pl-4 text-xs text-muted-foreground">
							{#each roi.assumptions as item}
								<li>{item}</li>
							{/each}
						</ul>
					</div>
				{/if}
			</div>

			{#if workshopPack}
				<div class="mt-6 rounded-lg border border-border bg-card p-5 shadow-xs">
					<div class="flex flex-wrap items-center justify-between gap-2">
						<h3 class="text-sm font-semibold text-primary">
							Customer Assessment Workshop Pack (§12–§14)
						</h3>
						<span class="rounded bg-primary/10 px-2 py-0.5 text-xs font-semibold text-primary">
							Readiness {workshopPack.readiness_score_pct}%
						</span>
					</div>
					<p class="mt-2 text-xs text-muted-foreground">{workshopPack.executive_proposition}</p>
					<div class="mt-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
						{#each workshopPack.demo_moments as dm}
							<div class="rounded border border-border/70 bg-background/60 p-2.5 text-xs">
								<div class="font-semibold text-foreground">{dm.step_number}. {dm.title}</div>
								<div class="text-[11px] text-primary">{dm.studio}</div>
								<div class="mt-1 text-muted-foreground">{dm.evidence_summary}</div>
							</div>
						{/each}
					</div>
				</div>
			{/if}
		{:else if activeView === 'graph' && graph}
			<div class="grid gap-4 lg:grid-cols-[1fr_320px]">
				<DependencyFlow {graph} {colorMode} onSelectNode={(n) => (selectedNode = n)} />
				<aside class="rounded-lg border border-border bg-card p-4 text-sm shadow-xs">
					<h2 class="font-semibold text-primary">Component Inspector</h2>
					{#if selectedNode}
						<p class="mt-2 font-semibold">{selectedNode.name}</p>
						<p class="text-xs text-muted-foreground">{selectedNode.kind} · {selectedNode.disposition}</p>
						<p class="mt-2 text-xs"><strong>Complexity:</strong> {selectedNode.complexity_score}/100</p>
						<p class="mt-1 text-xs"><strong>Target RC:</strong> {selectedNode.target_rc_capability}</p>
						<p class="mt-2 text-xs text-muted-foreground">{selectedNode.rationale}</p>
					{:else}
						<p class="mt-2 text-xs text-muted-foreground">Click any node in the Svelte Flow graph to inspect its target Revenue Cloud mapping.</p>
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
						class="rounded-md border border-primary/50 bg-primary/10 px-3 py-1.5 text-xs font-semibold text-primary transition-colors hover:bg-primary/20"
					>
						Sync Registry from Estate
					</button>
				</div>
				<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
				<div tabindex="0" role="region" aria-label="Migration Registry Table" class="table-wrapper rounded-lg border border-border bg-card shadow-xs">
					<table class="rise-table text-sm">
						<thead>
							<tr class="border-b border-border text-left text-xs text-muted-foreground">
								<th class="p-3">Entity</th>
								<th class="p-3">Type</th>
								<th class="p-3">State</th>
								<th class="p-3">Target Capability</th>
								<th class="p-3">Action</th>
							</tr>
						</thead>
						<tbody>
							{#each registry as rec}
								<tr class="border-b border-border/60">
									<th class="p-3">{rec.name}</th>
									<td data-label="Type" class="p-3 text-muted-foreground">{rec.entity_kind}</td>
									<td data-label="State" class="p-3">
										<span class="rounded bg-muted px-2 py-0.5 text-xs text-foreground">{rec.state}</span>
									</td>
									<td data-label="Target Capability" class="p-3 text-xs text-muted-foreground">{rec.target_capability}</td>
									<td data-label="Action" class="p-3">
										{#if rec.state === 'awaiting_approval'}
											<button
												type="button"
												onclick={() => approveEntity(rec.entity_id)}
												class="rounded-md bg-secondary px-2.5 py-1 text-xs font-semibold text-secondary-foreground transition-opacity hover:opacity-90"
											>
												Approve
											</button>
										{:else}
											<span class="text-xs text-muted-foreground">{rec.approved_by || ' - '}</span>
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
				<p class="text-xs text-muted-foreground">
					Approved QCP Proposals: {assurance.approved_proposal_ids.join(', ') || 'None (baseline)'}
				</p>
				<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
				<div tabindex="0" role="region" aria-label="Revenue Equivalence Table" class="table-wrapper rounded-lg border border-border bg-card shadow-xs">
					<table class="rise-table text-sm">
						<thead>
							<tr class="border-b border-border text-left text-xs text-muted-foreground">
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
								<tr class="border-b border-border/60">
									<th class="p-3">{item.scenario_id}: {item.scenario_name}</th>
									<td data-label="CPQ MRC" class="p-3">{item.source_snapshot.total_mrc}</td>
									<td data-label="RC MRC" class="p-3">{item.target_snapshot.total_mrc}</td>
									<td data-label="CPQ NRC" class="p-3">{item.source_snapshot.total_nrc}</td>
									<td data-label="RC NRC" class="p-3">{item.target_snapshot.total_nrc}</td>
									<td data-label="TCV Delta" class="p-3">{item.report.tcv_delta}</td>
									<td data-label="Status" class="p-3">
										<span class={`rounded border px-2 py-0.5 text-xs font-semibold ${
											item.report.status === 'matched'
												? 'border-emerald-500/30 bg-emerald-500/15 text-emerald-700 dark:text-emerald-300'
												: 'border-amber-500/30 bg-amber-500/15 text-amber-800 dark:text-amber-300'
										}`}>
											{item.report.status}
										</span>
									</td>
								</tr>
							{/each}
						</tbody>
					</table>
				</div>

				{#if scenarioLibrary}
					<div class="rounded-lg border border-border bg-card p-4 shadow-xs">
						<div class="flex flex-wrap items-center justify-between gap-2">
							<h3 class="text-sm font-semibold text-primary">
								33-Scenario Telecom Library (§7.2)
							</h3>
							<span class="text-xs font-semibold text-emerald-700 dark:text-emerald-400">
								{scenarioLibrary.verified_count}/{scenarioLibrary.total_scenarios} verified
							</span>
						</div>
						<div class="mt-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
							{#each Object.entries(scenarioLibrary.counts_by_category) as [cat, count]}
								<div class="rounded border border-border/70 bg-background/60 p-2.5 text-xs">
									<div class="font-semibold capitalize text-foreground">{cat}</div>
									<div class="text-muted-foreground">{count} scenarios</div>
								</div>
							{/each}
						</div>
					</div>
				{/if}
			</div>
		{:else if activeView === 'architect' && arch}
			<div class="space-y-6">
				<div class="rounded-lg border border-border bg-card p-5 shadow-xs">
					<h2 class="text-base font-semibold text-primary">{arch.recommended_platform}</h2>
					<p class="mt-1 text-xs text-muted-foreground">
						<strong>Rollout:</strong> {arch.rollout_pattern}
					</p>
					<p class="mt-2 text-sm text-foreground/90">{arch.platform_rationale}</p>
					{#if federatedPlan}
						<p class="mt-3 rounded border border-border/70 bg-background/60 p-2.5 text-xs text-muted-foreground">
							<strong class="text-primary">Multi-Org Consolidation ({federatedPlan.source_orgs.join(' + ')}):</strong>
							{federatedPlan.global_master_count} Global TMF620 offers, {federatedPlan.duplicate_clusters_count} duplicate cluster(s) merged.
						</p>
					{/if}
				</div>

				<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
				<div tabindex="0" role="region" aria-label="TM Forum API Mapping" class="table-wrapper rounded-lg border border-border bg-card shadow-xs">
					<table class="rise-table text-sm">
						<thead>
							<tr class="border-b border-border text-left text-xs text-muted-foreground">
								<th class="p-3">TMF API</th>
								<th class="p-3">Name</th>
								<th class="p-3">System Owner</th>
								<th class="p-3">Target Capability</th>
							</tr>
						</thead>
						<tbody>
							{#each arch.tmf_mappings as row}
								<tr class="border-b border-border/60">
									<th class="p-3 text-primary">{row.tmf_id}</th>
									<td data-label="Name" class="p-3">{row.tmf_name}</td>
									<td data-label="System Owner" class="p-3 text-muted-foreground">{row.system_owner}</td>
									<td data-label="Target Capability" class="p-3 text-xs text-muted-foreground">{row.target_capability}</td>
								</tr>
							{/each}
						</tbody>
					</table>
				</div>

				<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
				<div tabindex="0" role="region" aria-label="Data Ownership Matrix" class="table-wrapper rounded-lg border border-border bg-card shadow-xs">
					<table class="rise-table text-sm">
						<thead>
							<tr class="border-b border-border text-left text-xs text-muted-foreground">
								<th class="p-3">Domain</th>
								<th class="p-3">System of Record</th>
								<th class="p-3">Coexistence Rule</th>
								<th class="p-3">Sync Pattern</th>
							</tr>
						</thead>
						<tbody>
							{#each arch.data_ownership_matrix as rule}
								<tr class="border-b border-border/60">
									<th class="p-3">{rule.domain}</th>
									<td data-label="System of Record" class="p-3 text-muted-foreground">{rule.system_of_record}</td>
									<td data-label="Coexistence Rule" class="p-3 text-xs text-muted-foreground">{rule.coexistence_rule}</td>
									<td data-label="Sync Pattern" class="p-3 text-xs text-primary">{rule.sync_pattern}</td>
								</tr>
							{/each}
						</tbody>
					</table>
				</div>
			</div>
		{:else if activeView === 'bundle' && bundle}
			<div class="space-y-6">
				<div class="rounded-lg border border-border bg-card p-5 shadow-xs">
					<h2 class="text-base font-semibold text-primary">
						SFDMU PCM Bundle: {bundle.bundle_name}
					</h2>
					<p class="mt-1 text-xs text-muted-foreground">Output: <code>{bundle.output_dir}</code></p>
					<p class="mt-2 text-xs text-foreground/90">
						<strong>Required Org Features:</strong> {bundle.required_org_features.join(', ')}
					</p>
					<p class="mt-1 text-xs {bundle.gated_approvals.length ? 'text-amber-800 dark:text-amber-300' : 'text-emerald-700 dark:text-emerald-300'}">
						<strong>Gated Approvals:</strong>
						{bundle.gated_approvals.length ? bundle.gated_approvals.join(', ') : 'None (cleared)'}
					</p>
				</div>

				<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
				<div tabindex="0" role="region" aria-label="SFDMU Bundle Steps" class="table-wrapper rounded-lg border border-border bg-card shadow-xs">
					<table class="rise-table text-sm">
						<thead>
							<tr class="border-b border-border text-left text-xs text-muted-foreground">
								<th class="p-3">Step</th>
								<th class="p-3">Phase</th>
								<th class="p-3">Target Object</th>
								<th class="p-3">Records</th>
								<th class="p-3">Command</th>
							</tr>
						</thead>
						<tbody>
							{#each bundle.deployment_steps as step}
								<tr class="border-b border-border/60">
									<th class="p-3">{step.step_order}</th>
									<td data-label="Phase" class="p-3">{step.phase}</td>
									<td data-label="Target Object" class="p-3 text-muted-foreground">{step.target_object}</td>
									<td data-label="Records" class="p-3">{step.record_count}</td>
									<td data-label="Command" class="p-3 text-xs text-primary"><code>{step.command}</code></td>
								</tr>
							{/each}
						</tbody>
					</table>
				</div>
			</div>
		{:else if activeView === 'dro' && dro}
			<div class="space-y-6">
				<div class="rounded-lg border border-border bg-card p-5 shadow-xs">
					<div class="flex flex-wrap items-center justify-between gap-3">
						<div>
							<h2 class="text-base font-semibold text-primary">
								DRO Order Decomposition & Hybrid Bridge Coexistence
							</h2>
							<p class="mt-1 text-xs text-muted-foreground">{dro.rollout_pattern}</p>
						</div>
						<label class="text-xs text-muted-foreground">
							Migration Pattern (§10.1)
							<select
								bind:value={selectedPattern}
								onchange={loadAll}
								class="ml-2 rounded-md border border-input bg-background px-2.5 py-1 text-xs text-foreground"
							>
								<option value="hybrid_bridge">Hybrid Bridge (1 + 2 + 5)</option>
								<option value="new_business_first">Pattern 1 - New Business First</option>
								<option value="product_family">Pattern 2 - Product Family</option>
								<option value="customer_cohort">Pattern 3 - Customer Cohort</option>
								<option value="commercial_capability">Pattern 4 - Commercial Capability</option>
								<option value="renewal_led">Pattern 5 - Renewal-Led</option>
							</select>
						</label>
					</div>
				</div>

				<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
				<div tabindex="0" role="region" aria-label="Hybrid Bridge Coexistence Checks" class="table-wrapper rounded-lg border border-border bg-card shadow-xs">
					<table class="rise-table text-sm">
						<thead>
							<tr class="border-b border-border text-left text-xs text-muted-foreground">
								<th class="p-3">Check</th>
								<th class="p-3">Domain</th>
								<th class="p-3">Status</th>
								<th class="p-3">Finding</th>
							</tr>
						</thead>
						<tbody>
							{#each dro.coexistence_checks as chk}
								<tr class="border-b border-border/60">
									<th class="p-3 text-primary">{chk.check_id}</th>
									<td data-label="Domain" class="p-3">{chk.domain}</td>
									<td data-label="Status" class="p-3">
										<span class={`rounded border px-2 py-0.5 text-xs font-semibold ${
											chk.status === 'pass'
												? 'border-emerald-500/30 bg-emerald-500/15 text-emerald-700 dark:text-emerald-300'
												: 'border-amber-500/30 bg-amber-500/15 text-amber-800 dark:text-amber-300'
										}`}>
											{chk.status}
										</span>
									</td>
									<td data-label="Finding" class="p-3 text-xs text-muted-foreground">{chk.rule}</td>
								</tr>
							{/each}
						</tbody>
					</table>
				</div>

				<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
				<div tabindex="0" role="region" aria-label="AssetStatePeriod MACD Mapping" class="table-wrapper rounded-lg border border-border bg-card shadow-xs">
					<table class="rise-table text-sm">
						<thead>
							<tr class="border-b border-border text-left text-xs text-muted-foreground">
								<th class="p-3">MACD Operation</th>
								<th class="p-3">Legacy CPQ Source</th>
								<th class="p-3">Revenue Cloud Target</th>
							</tr>
						</thead>
						<tbody>
							{#each dro.macd_mappings as m}
								<tr class="border-b border-border/60">
									<th class="p-3">{m.macd_operation}</th>
									<td data-label="Legacy Source" class="p-3 text-xs text-muted-foreground">{m.legacy_source}</td>
									<td data-label="Target RC" class="p-3 text-xs text-primary">{m.target_rc_model}</td>
								</tr>
							{/each}
						</tbody>
					</table>
				</div>
			</div>
		{:else if activeView === 'reconcile' && recon}
			<div class="space-y-6">
				<div class="grid grid-cols-2 gap-4 sm:grid-cols-4">
					<div class="rounded-lg border border-border bg-card p-4 shadow-xs">
						<div class="text-xs text-muted-foreground">Active Migrate</div>
						<div class="mt-1 text-xl font-semibold text-emerald-700 dark:text-emerald-400">{recon.active_migrate_count}</div>
					</div>
					<div class="rounded-lg border border-border bg-card p-4 shadow-xs">
						<div class="text-xs text-muted-foreground">Renewal Cohort</div>
						<div class="mt-1 text-xl font-semibold text-primary">{recon.renewal_cohort_count}</div>
					</div>
					<div class="rounded-lg border border-border bg-card p-4 shadow-xs">
						<div class="text-xs text-muted-foreground">Archive Only</div>
						<div class="mt-1 text-xl font-semibold text-muted-foreground">{recon.archive_only_count}</div>
					</div>
					<div class="rounded-lg border border-border bg-card p-4 shadow-xs">
						<div class="text-xs text-muted-foreground">Total MRC Variance</div>
						<div class="mt-1 text-xl font-semibold text-amber-800 dark:text-amber-300">EUR {recon.total_variance_mrc}</div>
					</div>
				</div>

				<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
				<div tabindex="0" role="region" aria-label="Contract and Billing Reconciliation" class="table-wrapper rounded-lg border border-border bg-card shadow-xs">
					<table class="rise-table text-sm">
						<thead>
							<tr class="border-b border-border text-left text-xs text-muted-foreground">
								<th class="p-3">Contract</th>
								<th class="p-3">Account</th>
								<th class="p-3">Disposition</th>
								<th class="p-3">CPQ MRC</th>
								<th class="p-3">Billing MRC</th>
								<th class="p-3">Variance</th>
								<th class="p-3">Status</th>
							</tr>
						</thead>
						<tbody>
							{#each recon.items as item}
								<tr class="border-b border-border/60">
									<th class="p-3 text-primary">{item.contract_id}</th>
									<td data-label="Account" class="p-3">{item.account_name}</td>
									<td data-label="Disposition" class="p-3 text-xs text-muted-foreground">{item.disposition}</td>
									<td data-label="CPQ MRC" class="p-3">{item.cpq_mrc}</td>
									<td data-label="Billing MRC" class="p-3">{item.billing_mrc}</td>
									<td data-label="Variance" class="p-3">{item.variance_mrc}</td>
									<td data-label="Status" class="p-3">
										<span class={`rounded border px-2 py-0.5 text-xs font-semibold ${
											item.status === 'reconciled'
												? 'border-emerald-500/30 bg-emerald-500/15 text-emerald-700 dark:text-emerald-300'
												: item.status === 'variance_detected'
													? 'border-amber-500/30 bg-amber-500/15 text-amber-800 dark:text-amber-300'
													: 'border-border bg-muted text-muted-foreground'
										}`}>
											{item.status}
										</span>
									</td>
								</tr>
							{/each}
						</tbody>
					</table>
				</div>
			</div>
		{:else if activeView === 'innovate'}
			<div class="space-y-6">
				{#if twin}
					<div class="rounded-lg border border-border bg-card p-5 shadow-xs">
						<div class="flex flex-wrap items-center justify-between gap-4">
							<div>
								<h2 class="text-base font-semibold text-primary">
									Digital Migration Twin - {twin.estate_name}
								</h2>
								<p class="mt-1 text-xs text-muted-foreground">
									{twin.recommended_platform} · {twin.rollout_pattern}
								</p>
							</div>
							<div class="text-right">
								<div class="text-xs text-muted-foreground">Cutover Readiness</div>
								<div class="text-2xl font-bold text-emerald-700 dark:text-emerald-400">
									{twin.readiness_score_pct}%
								</div>
							</div>
						</div>
						<p class="mt-3 text-xs text-foreground/85">
							Equivalence: {twin.equivalence_matched_count}/{twin.equivalence_scenarios_total}
							· Reconciled Contracts: {twin.reconciled_contracts_count} (Variances:
							{twin.variance_contracts_count}) · TM Forum APIs:
							{twin.tm_forum_apis_covered.join(', ')}
						</p>
						{#if twin.signoff_blockers.length}
							<ul class="mt-3 list-disc space-y-1 pl-4 text-xs text-amber-800 dark:text-amber-300">
								{#each twin.signoff_blockers as b}
									<li>{b}</li>
								{/each}
							</ul>
						{/if}
					</div>
				{/if}

				<div class="grid gap-4 md:grid-cols-3">
					{#each packs as p}
						<article class="rounded-lg border border-border bg-card p-4 shadow-xs">
							<div class="text-xs font-semibold text-primary">{p.category}</div>
							<h3 class="mt-1 text-sm font-semibold">{p.name}</h3>
							<p class="mt-2 text-xs text-muted-foreground">{p.summary}</p>
							<p class="mt-3 text-xs text-muted-foreground">
								<strong>SKU:</strong> {p.sample_offer.sku} · <strong>TMF:</strong>
								{p.tm_forum_apis.join(', ')}
							</p>
						</article>
					{/each}
				</div>
			</div>
		{:else if activeView === 'agents' && agentsReport}
			<div class="space-y-6">
				<div class="rounded-lg border border-border bg-card p-5 shadow-xs">
					<div class="flex flex-wrap items-center justify-between gap-2">
						<h2 class="text-base font-semibold text-primary">
							11-Agent LangGraph Workforce (§9.1) - {agentsReport.gate_status}
						</h2>
						<span class="rounded bg-primary/10 px-2.5 py-0.5 text-xs font-semibold text-primary">
							{agentsReport.executed_agents.length} Agents · {agentsReport.tmf_apis_count} TMF APIs · {agentsReport.roi_payback_months}m ROI Payback
						</span>
					</div>
					<p class="mt-2 text-xs text-muted-foreground">
						<strong>Pipeline:</strong> {agentsReport.executed_agents.join(' -> ')}
					</p>
					<p class="mt-2 text-xs text-foreground/90">{agentsReport.next_action}</p>
				</div>

				<div class="space-y-3">
					{#each agentsReport.proposals as prop}
						<article class="rounded-lg border border-border bg-card p-4 shadow-xs">
							<div class="flex flex-wrap items-center justify-between gap-2">
								<h3 class="text-sm font-semibold text-amber-800 dark:text-amber-300">
									{prop.entity_name} ({prop.entity_id})
								</h3>
								<span class="rounded bg-muted px-2 py-0.5 text-xs text-foreground">
									{prop.agent_role}
								</span>
							</div>
							<p class="mt-2 text-xs text-muted-foreground">{prop.proposal_summary}</p>
							{#if prop.detected_hooks_or_callouts.length}
								<p class="mt-2 text-xs text-primary">
									<strong>Static AST Signals:</strong> {prop.detected_hooks_or_callouts.join(', ')}
								</p>
							{/if}
						</article>
					{/each}
				</div>

				{#if agentsReport.modernisation_recommendations?.length}
					<div class="rounded-lg border border-border bg-card p-4 shadow-xs">
						<h3 class="text-sm font-semibold text-primary">
							Apex, QCP, LWC & Visualforce Modernisation (§6.8)
						</h3>
						<div class="mt-2 grid gap-2 sm:grid-cols-2">
							{#each agentsReport.modernisation_recommendations as rec}
								<div class="rounded border border-border/70 bg-background/60 p-2.5 text-xs">
									<div class="font-semibold text-foreground">{rec.component_name} ({rec.component_type})</div>
									<div class="text-primary">{rec.action}</div>
									<div class="mt-1 text-muted-foreground">{rec.target_capability}</div>
								</div>
							{/each}
						</div>
					</div>
				{/if}

				{#if executionEvents.length}
					<div class="rounded-lg border border-border bg-card p-4 shadow-xs">
						<h3 class="text-sm font-semibold text-primary">
							Live Execution Traces & Audit Events (§11.1)
						</h3>
						<div class="mt-2 space-y-1.5 font-mono text-xs">
							{#each executionEvents.slice(0, 8) as ev}
								<div class="flex flex-wrap items-center justify-between gap-2 rounded border border-border/60 bg-background/60 px-2.5 py-1.5">
									<span class="text-foreground">{ev.operation}</span>
									<span class="text-muted-foreground">trace:{ev.trace_id} · {ev.status} · {ev.duration_ms}ms</span>
								</div>
							{/each}
						</div>
					</div>
				{/if}
			</div>
		{:else if activeView === 'about'}
			<section aria-labelledby="about-heading" class="flex flex-col gap-3">
				<div class="rounded-lg border border-border bg-card p-4 shadow-xs">
					<div class="flex flex-wrap items-baseline justify-between gap-2">
						<h2 id="about-heading" class="text-base font-semibold text-primary">
							TELCO RISE: Open AI-Led Telecom Revenue Transformation Factory
						</h2>
						<span class="rounded bg-primary/10 px-2 py-0.5 text-[11px] font-semibold text-primary">
							Zero Vendor Lock-In · Decimal Precision · 7 Migration Paths
						</span>
					</div>
					<p class="mt-1 text-xs leading-relaxed text-muted-foreground">
						TELCO RISE transforms legacy Salesforce CPQ, Vlocity SFI, spreadsheet rate cards, and monolithic BSS estates into native Salesforce Core Revenue Cloud (RLM + DRO). Every source plugs into one canonical hub, keeping deterministic metadata/AST analysis and exact Decimal revenue parity ahead of human-approved deployment.
					</p>

					<figure class="mt-3 rounded-md border border-border/70 bg-background/60 p-2.5">
						<svg
							role="img"
							aria-labelledby="rise-infographic-title"
							viewBox="0 0 920 118"
							class="block h-auto w-full"
						>
							<title id="rise-infographic-title">
								TELCO RISE Hub-and-Spoke Transformation Architecture connecting 7 telco source estates through the canonical EstateGraph and TelcoOfferIR core to Salesforce Revenue Cloud, DRO, TM Forum OpenAPIs, and Decimal equivalence verification.
							</title>
							<!-- Source Pillar -->
							<rect x="4" y="8" width="262" height="102" rx="10" class="fill-card stroke-border" stroke-width="1.5" />
							<text x="18" y="29" class="fill-primary text-[11px] font-bold">1. SOURCE ESTATES (7 PATHS)</text>
							<text x="18" y="48" class="fill-foreground text-[11px]">Salesforce CPQ (SBQQ) & Billing</text>
							<text x="18" y="65" class="fill-foreground text-[11px]">SFI / Vlocity CME & OmniStudio</text>
							<text x="18" y="82" class="fill-foreground text-[11px]">Excel/CSV Rates & Multi-Org M&A</text>
							<text x="18" y="99" class="fill-foreground text-[11px]">Legacy BSS (Amdocs / Netcracker)</text>

							<!-- Arrow 1 -->
							<path d="M274 59 H318" stroke="currentColor" class="text-primary" stroke-width="2" />
							<polygon points="318,54 328,59 318,64" class="fill-primary" />

							<!-- Canonical Hub Pillar -->
							<rect x="332" y="4" width="256" height="110" rx="10" class="fill-primary/10 stroke-primary" stroke-width="2" />
							<text x="460" y="26" text-anchor="middle" class="fill-primary text-[11px] font-bold">2. CANONICAL HUB (DETERMINISTIC)</text>
							<rect x="348" y="36" width="224" height="22" rx="5" class="fill-card stroke-border" stroke-width="1" />
							<text x="460" y="51" text-anchor="middle" class="fill-foreground text-[11px] font-semibold">EstateGraph + Static AST + PII Scrub</text>
							<rect x="348" y="63" width="224" height="22" rx="5" class="fill-card stroke-border" stroke-width="1" />
							<text x="460" y="78" text-anchor="middle" class="fill-foreground text-[11px] font-semibold">TelcoOfferIR + Decimal Equivalence</text>
							<text x="460" y="102" text-anchor="middle" class="fill-muted-foreground text-[10px]">Tenant-Scoped Registry & 11-Agent Approvals</text>

							<!-- Arrow 2 -->
							<path d="M594 59 H638" stroke="currentColor" class="text-primary" stroke-width="2" />
							<polygon points="638,54 648,59 638,64" class="fill-primary" />

							<!-- Target Pillar -->
							<rect x="652" y="8" width="264" height="102" rx="10" class="fill-card stroke-border" stroke-width="1.5" />
							<text x="666" y="29" class="fill-primary text-[11px] font-bold">3. TARGET REVENUE CLOUD</text>
							<text x="666" y="48" class="fill-foreground text-[11px]">PCM Catalog, Context & Pricing XML</text>
							<text x="666" y="65" class="fill-foreground text-[11px]">Ordered SFDMU Data + DRO Fulfillment</text>
							<text x="666" y="82" class="fill-foreground text-[11px]">TMF620-TMF679 Bridge & MuleSoft</text>
							<text x="666" y="99" class="fill-foreground text-[11px]">NaaS / CAMARA & Agentforce Actions</text>
						</svg>
					</figure>
				</div>

				<div class="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
					{#each MIGRATION_PATHS as mp}
						<article class="rounded-lg border border-border bg-card p-3 shadow-xs">
							<div class="flex items-center justify-between gap-1 text-[11px]">
								<span class="font-semibold text-primary">{mp.id}</span>
								<span class="rounded bg-muted px-1.5 py-0.5 text-muted-foreground">{mp.tag}</span>
							</div>
							<h3 class="mt-1 text-xs font-semibold text-foreground">{mp.title}</h3>
							<p class="mt-1 text-[11px] leading-snug text-muted-foreground">{mp.summary}</p>
						</article>
					{/each}
					<article class="rounded-lg border border-primary/40 bg-primary/5 p-3 shadow-xs">
						<div class="flex items-center justify-between gap-1 text-[11px]">
							<span class="font-semibold text-primary">Core Guarantees</span>
							<span class="rounded bg-primary/15 px-1.5 py-0.5 text-primary">CLI · API · MCP</span>
						</div>
						<h3 class="mt-1 text-xs font-semibold text-foreground">Built for Production Cutovers</h3>
						<p class="mt-1 text-[11px] leading-snug text-muted-foreground">
							Exact Decimal MRC/NRC/TCV verification, tenant-isolated Registry gates, encrypted credentials, and 8 Telco Innovation Packs.
						</p>
					</article>
				</div>
			</section>
		{/if}
		</main>
	</div>
</div>
