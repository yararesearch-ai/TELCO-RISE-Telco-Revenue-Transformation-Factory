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
		RateCardIngestResult,
		ReconciliationReport,
		RegistryRecord,
		RoiEstimate,
		SfdmuDataPlan,
		SfiCoreRuntimeReport,
		TargetArchitectureSpec,
		TelecomScenarioLibraryReport,
		TenantConnectionSummary
	} from '$lib/types';

	type ViewId = 'topology' | 'cutover' | 'executive' | 'about';
	type TopologyTab = 'graph' | 'arch' | 'sfi_ingest';
	type CutoverTab = 'approvals' | 'billing_bundle' | 'dro_agents' | 'connections';
	type ExecutiveTab = 'roi_twin' | 'workshop_packs';

	const NAV_ITEMS: Array<{ id: ViewId; label: string; hint: string }> = [
		{ id: 'topology', label: '1. Topology & Mapping', hint: 'Graph, TMF, SFI & CSV ingest' },
		{ id: 'cutover', label: '2. Cutover Gate', hint: 'Approvals, Equivalence & Bundle' },
		{ id: 'executive', label: '3. Executive Case', hint: 'ROI, Twin & Innovation Packs' }
	];

	const MIGRATION_PATHS: Array<{
		id: string;
		tag: string;
		title: string;
		summary: string;
	}> = [
		{
			id: 'Path 1',
			tag: 'CPQ & Billing',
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

	const ESTATE_OPTIONS = [
		{ path: 'synthetic-data/euroconnect', label: 'EuroConnect CPQ (Default)', defaultFamily: 'Enterprise Connectivity' },
		{ path: 'synthetic-data/sfi-enterprise', label: 'SFI Enterprise CME', defaultFamily: '' }
	];

	const TENANT_OPTIONS = ['default', 'euroconnect-eu', 'sfi-converged'];

	let activeView = $state<ViewId>('topology');
	let topologyTab = $state<TopologyTab>('graph');
	let cutoverTab = $state<CutoverTab>('approvals');
	let executiveTab = $state<ExecutiveTab>('roi_twin');

	let sourceDir = $state('synthetic-data/euroconnect');
	let tenantId = $state('default');
	let familyFilter = $state('Enterprise Connectivity');
	let selectedPattern = $state('hybrid_bridge');
	let colorMode = $state<'dark' | 'light'>('dark');

	let loading = $state(false);
	let actionBusy = $state<string | null>(null);
	let errorMsg = $state<string | null>(null);
	let statusNote = $state<string | null>(null);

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
	let sfiCoreReport = $state<SfiCoreRuntimeReport | null>(null);
	let connections = $state<TenantConnectionSummary[]>([]);
	let rateIngestResult = $state<RateCardIngestResult | null>(null);

	let drawerOpen = $state(false);
	let mobileDrawer = $state<HTMLDialogElement | null>(null);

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

	let rateForm = $state({
		sku: 'FIBER-CUSTOM-DIA',
		offer_name: 'Regional Fiber Custom Rate Card Offer',
		family: 'Fiber & Wholesale',
		csv_text:
			'Site_Zone,Bandwidth_Mbps,Term_Months,MRC,NRC,Carrier_Tail_Markup\nMetro_A,1000,36,480.00,1200.00,45.00\nRural_B,500,24,620.00,1800.00,85.00\nCross_Border,10000,36,1950.00,3500.00,190.00'
	});

	let connForm = $state({
		alias: 'cpq-sandbox',
		org_type: 'sandbox',
		login_url: 'https://test.salesforce.com',
		username: 'architect@euroconnect.example.com',
		secret: ''
	});

	const approvedCount = $derived(registry.filter((r) => r.state === 'approved').length);
	const pendingCount = $derived(registry.filter((r) => r.state === 'awaiting_approval').length);
	const matchedScenariosCount = $derived(
		assurance ? assurance.outcomes.filter((o) => o.report.status === 'matched').length : 0
	);

	function tenantHeaders(extra: Record<string, string> = {}): Record<string, string> {
		return { 'X-Tenant-Id': tenantId, ...extra };
	}

	function syncUrlState() {
		if (typeof window === 'undefined') return;
		const url = new URL(window.location.href);
		url.searchParams.set('view', activeView);
		const sub =
			activeView === 'topology'
				? topologyTab
				: activeView === 'cutover'
					? cutoverTab
					: activeView === 'executive'
						? executiveTab
						: 'overview';
		url.searchParams.set('tab', sub);
		window.history.replaceState({}, '', url);
	}

	function selectView(id: ViewId) {
		activeView = id;
		syncUrlState();
		closeMobileDrawer();
	}

	function selectSubTab(tab: string) {
		if (activeView === 'topology') topologyTab = tab as TopologyTab;
		if (activeView === 'cutover') cutoverTab = tab as CutoverTab;
		if (activeView === 'executive') executiveTab = tab as ExecutiveTab;
		syncUrlState();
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

	function statusBadgeClass(status: string): string {
		if (status === 'matched' || status === 'reconciled' || status === 'pass' || status === 'approved') {
			return 'badge-ok';
		}
		if (status === 'awaiting_approval' || status === 'mismatch' || status === 'variance_detected' || status === 'warn') {
			return 'badge-warn';
		}
		if (status === 'fail' || status === 'blocked') {
			return 'badge-danger';
		}
		return 'badge-neutral';
	}

	function onEstateChange(nextDir: string) {
		sourceDir = nextDir;
		const preset = ESTATE_OPTIONS.find((e) => e.path === nextDir);
		if (preset) {
			familyFilter = preset.defaultFamily;
		}
		selectedNode = null;
		loadAll();
	}

	async function loadAll() {
		loading = true;
		errorMsg = null;
		try {
			const params = new URLSearchParams({ source_dir: sourceDir });
			if (familyFilter) params.set('family', familyFilter);
			const qs = `?${params.toString()}`;
			const droParams = new URLSearchParams(params);
			droParams.set('pattern', selectedPattern);
			const droQs = `?${droParams.toString()}`;

			const [
				gRes,
				rRes,
				aRes,
				roiRes,
				archRes,
				bunRes,
				droRes,
				recRes,
				pRes,
				tRes,
				agRes,
				libRes,
				wsRes,
				evRes,
				connRes
			] = await Promise.all([
				fetch(`/api/discover${qs}`),
				fetch('/api/registry', { headers: tenantHeaders() }),
				fetch('/api/assure', {
					method: 'POST',
					headers: tenantHeaders({ 'content-type': 'application/json' }),
					body: JSON.stringify({ source_dir: sourceDir, use_registry: true })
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
					body: JSON.stringify({ source_dir: sourceDir, family: familyFilter || null })
				}),
				fetch(`/api/fulfillment${droQs}`),
				fetch(`/api/reconciliation?source_dir=${encodeURIComponent(sourceDir)}`),
				fetch('/api/innovation/packs'),
				fetch(`/api/twin${qs}`),
				fetch('/api/agents/run', {
					method: 'POST',
					headers: { 'content-type': 'application/json' },
					body: JSON.stringify({ source_dir: sourceDir, family: familyFilter || null })
				}),
				fetch(`/api/assurance/library?source_dir=${encodeURIComponent(sourceDir)}`),
				fetch(`/api/workshop${qs}`),
				fetch('/api/observability/events?limit=12'),
				fetch('/api/connections', { headers: tenantHeaders() })
			]);
			if (!gRes.ok) throw new Error('Failed to load estate graph from Core API.');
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
			executionEvents = evRes.ok ? await evRes.json() : [];
			connections = connRes.ok ? await connRes.json() : [];
		} catch (err) {
			errorMsg = err instanceof Error ? err.message : 'Unable to reach TELCO RISE API.';
		} finally {
			loading = false;
		}
	}

	async function syncRegistry() {
		actionBusy = 'sync';
		errorMsg = null;
		try {
			const res = await fetch('/api/registry/sync', {
				method: 'POST',
				headers: tenantHeaders({ 'content-type': 'application/json' }),
				body: JSON.stringify({ source_dir: sourceDir, family: familyFilter || null })
			});
			if (!res.ok) throw new Error('Registry sync failed.');
			statusNote = `Synced estate into tenant "${tenantId}".`;
			await loadAll();
		} catch (err) {
			errorMsg = err instanceof Error ? err.message : 'Registry sync error.';
		} finally {
			actionBusy = null;
		}
	}

	async function approveEntity(entityId: string) {
		actionBusy = entityId;
		errorMsg = null;
		try {
			const res = await fetch('/api/registry/approve', {
				method: 'POST',
				headers: tenantHeaders({ 'content-type': 'application/json' }),
				body: JSON.stringify({ entity_id: entityId, actor: 'control-tower-architect' })
			});
			if (!res.ok) throw new Error('Approval request failed.');
			statusNote = `Approved ${entityId} for tenant "${tenantId}".`;
			await loadAll();
		} catch (err) {
			errorMsg = err instanceof Error ? err.message : 'Approval error.';
		} finally {
			actionBusy = null;
		}
	}

	async function recalculateRoi(event: SubmitEvent) {
		event.preventDefault();
		actionBusy = 'roi';
		errorMsg = null;
		try {
			const res = await fetch('/api/roi/estimate', {
				method: 'POST',
				headers: { 'content-type': 'application/json' },
				body: JSON.stringify(roiForm)
			});
			if (res.ok) {
				roi = await res.json();
				statusNote = 'Recalculated business case projections.';
			}
		} finally {
			actionBusy = null;
		}
	}

	async function runSfiAssessment() {
		actionBusy = 'sfi';
		errorMsg = null;
		try {
			const res = await fetch('/api/modernise/sfi-core?source_dir=synthetic-data%2Fsfi-enterprise');
			if (!res.ok) throw new Error('SFI Core runtime assessment failed.');
			sfiCoreReport = await res.json();
			statusNote = 'Evaluated SFI Managed to Core OmniStudio runtime readiness.';
		} catch (err) {
			errorMsg = err instanceof Error ? err.message : 'SFI assessment error.';
		} finally {
			actionBusy = null;
		}
	}

	async function runConsolidation() {
		actionBusy = 'consolidate';
		errorMsg = null;
		try {
			const res = await fetch('/api/consolidate', {
				method: 'POST',
				headers: { 'content-type': 'application/json' },
				body: JSON.stringify({
					source_dirs: ['synthetic-data/euroconnect', 'synthetic-data/sfi-enterprise']
				})
			});
			if (!res.ok) throw new Error('Multi-org consolidation failed.');
			federatedPlan = await res.json();
			statusNote = 'Generated Global-Local TMF620 consolidation plan across snapshots.';
		} catch (err) {
			errorMsg = err instanceof Error ? err.message : 'Consolidation error.';
		} finally {
			actionBusy = null;
		}
	}

	async function submitRateCard(event: SubmitEvent) {
		event.preventDefault();
		actionBusy = 'ingest';
		errorMsg = null;
		try {
			const res = await fetch('/api/ingest/rates', {
				method: 'POST',
				headers: { 'content-type': 'application/json' },
				body: JSON.stringify(rateForm)
			});
			if (!res.ok) {
				const detail = await res.json().catch(() => ({}));
				throw new Error(detail?.detail || 'CSV rate card ingestion failed.');
			}
			rateIngestResult = await res.json();
			statusNote = `Ingested ${rateIngestResult?.row_count ?? 0} rate-card rows into TelcoOfferIR.`;
		} catch (err) {
			errorMsg = err instanceof Error ? err.message : 'Rate ingest error.';
		} finally {
			actionBusy = null;
		}
	}

	async function handleCsvUpload(event: Event) {
		const target = event.currentTarget as HTMLInputElement;
		const file = target.files?.[0];
		if (!file) return;
		rateForm.csv_text = await file.text();
		statusNote = `Loaded ${file.name} into rate-card buffer.`;
	}

	async function rebuildBundle() {
		actionBusy = 'bundle';
		errorMsg = null;
		try {
			const res = await fetch('/api/deployment/bundle', {
				method: 'POST',
				headers: { 'content-type': 'application/json' },
				body: JSON.stringify({ source_dir: sourceDir, family: familyFilter || null })
			});
			if (!res.ok) throw new Error('Bundle generation failed.');
			bundle = await res.json();
			statusNote = `Generated SFDMU bundle (${Object.keys(bundle?.csv_files ?? {}).length} CSV artifacts).`;
		} catch (err) {
			errorMsg = err instanceof Error ? err.message : 'Bundle generation error.';
		} finally {
			actionBusy = null;
		}
	}

	async function saveConnection(event: SubmitEvent) {
		event.preventDefault();
		if (!connForm.secret.trim()) {
			errorMsg = 'Enter an access token or client secret before saving connection.';
			return;
		}
		actionBusy = 'connection';
		errorMsg = null;
		try {
			const res = await fetch('/api/connections', {
				method: 'POST',
				headers: tenantHeaders({ 'content-type': 'application/json' }),
				body: JSON.stringify(connForm)
			});
			if (!res.ok) throw new Error('Failed to store encrypted connection.');
			const saved: TenantConnectionSummary = await res.json();
			connections = [saved, ...connections.filter((c) => c.alias !== saved.alias)];
			connForm.secret = '';
			statusNote = `Encrypted and stored connection "${saved.alias}" for tenant "${tenantId}".`;
		} catch (err) {
			errorMsg = err instanceof Error ? err.message : 'Connection store error.';
		} finally {
			actionBusy = null;
		}
	}

	function applyColorMode(next: 'dark' | 'light', persist = true) {
		colorMode = next;
		if (typeof document === 'undefined') return;
		document.documentElement.classList.toggle('dark', next === 'dark');
		const meta = document.querySelector('meta[name="color-scheme"]');
		if (meta) meta.setAttribute('content', next);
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

		const params = new URLSearchParams(window.location.search);
		const urlView = params.get('view') as ViewId | null;
		const urlTab = params.get('tab');
		if (urlView && ['topology', 'cutover', 'executive', 'about'].includes(urlView)) {
			activeView = urlView;
		}
		if (urlTab) {
			if (activeView === 'topology' && ['graph', 'arch', 'sfi_ingest'].includes(urlTab)) {
				topologyTab = urlTab as TopologyTab;
			}
			if (
				activeView === 'cutover' &&
				['approvals', 'billing_bundle', 'dro_agents', 'connections'].includes(urlTab)
			) {
				cutoverTab = urlTab as CutoverTab;
			}
			if (activeView === 'executive' && ['roi_twin', 'workshop_packs'].includes(urlTab)) {
				executiveTab = urlTab as ExecutiveTab;
			}
		}

		const onStorage = (event: StorageEvent) => {
			if (
				event.key === 'rise-color-scheme' &&
				(event.newValue === 'light' || event.newValue === 'dark')
			) {
				applyColorMode(event.newValue, false);
			}
		};
		window.addEventListener('storage', onStorage);
		loadAll();
		return () => window.removeEventListener('storage', onStorage);
	});
</script>

<div class="flex min-h-dvh flex-col bg-background text-foreground">
	<header class="sticky top-0 z-20 border-b border-border bg-card/95 px-4 py-2.5 backdrop-blur-xs md:px-6">
		<div class="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-3">
			<div class="flex items-center gap-3">
				<button
					type="button"
					onclick={openMobileDrawer}
					aria-label="Open navigation menu"
					aria-expanded={drawerOpen}
					aria-controls="mobile-nav-drawer"
					class="inline-flex h-9 w-9 items-center justify-center rounded-md border border-border bg-card text-foreground shadow-2xs hover:bg-muted md:hidden"
				>
					<svg aria-hidden="true" class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
						<path d="M4 6h16M4 12h16M4 18h16" />
					</svg>
				</button>
				<div>
					<h1 class="text-base font-semibold tracking-tight text-primary md:text-lg">
						TELCO RISE
					</h1>
					<p class="text-xs text-muted-foreground">
						{graph ? graph.estate_name : 'Connecting to Core API'}
					</p>
				</div>
			</div>

			<div class="flex flex-wrap items-center gap-2">
				<label class="flex items-center gap-1.5 text-xs text-muted-foreground">
					<span>Estate</span>
					<select
						aria-label="Source Estate"
						value={sourceDir}
						onchange={(e) => onEstateChange((e.currentTarget as HTMLSelectElement).value)}
						class="h-9 rounded-md border border-input bg-background px-2.5 text-xs text-foreground"
					>
						{#each ESTATE_OPTIONS as opt}
							<option value={opt.path}>{opt.label}</option>
						{/each}
					</select>
				</label>

				<label class="flex items-center gap-1.5 text-xs text-muted-foreground">
					<span>Tenant</span>
					<select
						aria-label="Tenant Workspace"
						bind:value={tenantId}
						onchange={loadAll}
						class="h-9 rounded-md border border-input bg-background px-2.5 text-xs text-foreground"
					>
						{#each TENANT_OPTIONS as t}
							<option value={t}>{t}</option>
						{/each}
					</select>
				</label>

				<label class="flex items-center gap-1.5 text-xs text-muted-foreground">
					<span>Family</span>
					<input
						id="family-filter"
						bind:value={familyFilter}
						placeholder="All families"
						class="h-9 w-40 rounded-md border border-input bg-background px-2.5 text-xs text-foreground"
					/>
				</label>

				<button
					type="button"
					onclick={loadAll}
					class="h-9 rounded-md bg-primary px-3 text-xs font-semibold text-primary-foreground shadow-2xs transition-opacity hover:opacity-90"
				>
					{loading ? 'Loading' : 'Refresh'}
				</button>

				<button
					type="button"
					onclick={toggleColorMode}
					aria-label={colorMode === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'}
					aria-pressed={colorMode === 'dark'}
					class="inline-flex h-9 items-center gap-1.5 rounded-md border border-border bg-card px-2.5 text-xs font-medium text-foreground shadow-2xs transition-colors hover:bg-muted"
				>
					{#if colorMode === 'dark'}
						<svg aria-hidden="true" class="h-3.5 w-3.5 text-accent" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
							<circle cx="12" cy="12" r="4" />
							<path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41" />
						</svg>
						<span>Light</span>
					{:else}
						<svg aria-hidden="true" class="h-3.5 w-3.5 text-primary" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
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
		aria-label="Control Tower Workspaces"
		onclose={() => (drawerOpen = false)}
		onclick={(e) => {
			if (e.target === mobileDrawer) closeMobileDrawer();
		}}
		class="m-0 h-dvh max-h-none w-72 border-r border-border bg-sidebar p-4 text-sidebar-foreground backdrop:bg-black/50"
	>
		<div class="mb-4 flex items-center justify-between border-b border-sidebar-border pb-3">
			<span class="text-xs font-semibold text-primary">Workspaces</span>
			<button
				type="button"
				onclick={closeMobileDrawer}
				aria-label="Close navigation menu"
				class="rounded-md px-2 py-1 text-xs text-muted-foreground hover:bg-muted"
			>
				Close
			</button>
		</div>
		<nav aria-label="Mobile Control Tower Workspaces" class="flex h-[calc(100dvh-5.5rem)] flex-col justify-between">
			<ul class="space-y-1">
				{#each NAV_ITEMS as item}
					<li>
						<button
							type="button"
							aria-current={activeView === item.id ? 'page' : undefined}
							onclick={() => selectView(item.id)}
							class={`w-full rounded-md px-3 py-2 text-left text-sm transition-colors ${
								activeView === item.id
									? 'bg-primary/12 font-semibold text-primary'
									: 'text-sidebar-foreground/85 hover:bg-muted/70 hover:text-foreground'
							}`}
						>
							<div>{item.label}</div>
							<div class="text-xs font-normal text-muted-foreground">{item.hint}</div>
						</button>
					</li>
				{/each}
			</ul>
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
			<nav aria-label="Control Tower Workspaces" class="sticky top-20 flex min-h-[calc(100dvh-7rem)] flex-col justify-between gap-4">
				<div>
					<div class="px-2.5 pb-2 text-xs font-semibold text-muted-foreground">
						Workspaces
					</div>
					<ul class="space-y-1">
						{#each NAV_ITEMS as item}
							<li>
								<button
									type="button"
									aria-current={activeView === item.id ? 'page' : undefined}
									onclick={() => selectView(item.id)}
									class={`w-full rounded-md border-l-2 px-3 py-2 text-left transition-colors ${
										activeView === item.id
											? 'border-primary bg-primary/12 text-primary'
											: 'border-transparent text-foreground/85 hover:bg-muted/70 hover:text-foreground'
									}`}
								>
									<div class="text-sm font-semibold">{item.label}</div>
									<div class="text-xs text-muted-foreground">{item.hint}</div>
								</button>
							</li>
						{/each}
					</ul>
				</div>

				<div class="mt-auto border-t border-sidebar-border pt-2.5">
					<button
						type="button"
						aria-current={activeView === 'about' ? 'page' : undefined}
						onclick={() => selectView('about')}
						class={`flex w-full items-center gap-2 rounded-md border-l-2 px-3 py-2 text-left text-sm transition-colors ${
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

		<main class={`min-w-0 flex-1 px-4 md:px-6 ${activeView === 'about' ? 'py-3' : 'py-5'}`}>
			{#if errorMsg}
				<div role="alert" class="badge-warn mb-4 flex flex-wrap items-center justify-between gap-3 rounded-lg p-3 text-sm">
					<span>{errorMsg} Start the backend with <code>uv run rise-api</code>.</span>
					<button
						type="button"
						onclick={loadAll}
						class="h-8 rounded-md bg-card px-3 text-xs font-semibold text-foreground shadow-2xs hover:bg-muted"
					>
						Retry
					</button>
				</div>
			{/if}

			{#if statusNote && activeView !== 'about'}
				<div role="status" class="mb-4 flex items-center justify-between gap-2 rounded-md border border-border bg-card px-3 py-2 text-xs text-muted-foreground">
					<span>{statusNote}</span>
					<button type="button" onclick={() => (statusNote = null)} class="text-foreground hover:underline">
						Dismiss
					</button>
				</div>
			{/if}

			{#if loading && !graph && activeView !== 'about'}
				<div aria-busy="true" class="space-y-4">
					<div class="h-20 animate-pulse rounded-lg border border-border bg-card"></div>
					<div class="h-72 animate-pulse rounded-lg border border-border bg-card"></div>
				</div>
			{:else if activeView === 'topology'}
				<div class="space-y-4">
					<div class="flex flex-wrap items-center justify-between gap-3 border-b border-border pb-3">
						<div>
							<h2 class="text-base font-semibold text-foreground">Topology & Mapping Workbench</h2>
							<p class="text-xs text-muted-foreground">
								Inspect estate dependency clusters, TM Forum target architecture, SFI Core runtime parity, and CSV rate cards.
							</p>
						</div>
						<div role="tablist" aria-label="Topology views" class="inline-flex rounded-md border border-border bg-card p-0.5 text-xs">
							{#each [['graph', 'Dependency Graph'], ['arch', 'Target Architecture'], ['sfi_ingest', 'SFI & Rate Ingest']] as [tId, tLabel]}
								<button
									type="button"
									role="tab"
									aria-selected={topologyTab === tId}
									onclick={() => selectSubTab(tId)}
									class={`h-8 rounded px-3 font-medium transition-colors ${
										topologyTab === tId ? 'bg-primary text-primary-foreground' : 'text-muted-foreground hover:text-foreground'
									}`}
								>
									{tLabel}
								</button>
							{/each}
						</div>
					</div>

					{#if graph}
						<dl class="grid grid-cols-2 divide-y divide-border rounded-lg border border-border bg-card sm:grid-cols-4 sm:divide-x sm:divide-y-0">
							<div class="px-4 py-3">
								<dt class="text-xs text-muted-foreground">Components</dt>
								<dd class="tabular-nums mt-0.5 text-xl font-semibold">{graph.summary.total_nodes}</dd>
							</div>
							<div class="px-4 py-3">
								<dt class="text-xs text-muted-foreground">Dependency Edges</dt>
								<dd class="tabular-nums mt-0.5 text-xl font-semibold">{graph.summary.total_edges}</dd>
							</div>
							<div class="px-4 py-3">
								<dt class="text-xs text-muted-foreground">Average Complexity</dt>
								<dd class="tabular-nums mt-0.5 text-xl font-semibold">{graph.summary.average_complexity}/100</dd>
							</div>
							<div class="px-4 py-3">
								<dt class="text-xs text-muted-foreground">Migration Clusters</dt>
								<dd class="tabular-nums mt-0.5 text-xl font-semibold">{graph.summary.cluster_count}</dd>
							</div>
						</dl>
					{/if}

					{#if topologyTab === 'graph' && graph}
						<div class="grid gap-4 lg:grid-cols-[minmax(0,1fr)_320px]">
							<DependencyFlow {graph} {colorMode} onSelectNode={(n) => (selectedNode = n)} />
							<aside class="rounded-lg border border-border bg-card p-4 text-sm shadow-2xs">
								<h3 class="font-semibold text-primary">Component Inspector</h3>
								{#if selectedNode}
									<dl class="mt-3 space-y-2 text-xs">
										<div>
											<dt class="text-muted-foreground">Name</dt>
											<dd class="font-semibold text-foreground">{selectedNode.name}</dd>
										</div>
										<div>
											<dt class="text-muted-foreground">Kind & Disposition</dt>
											<dd class="mt-0.5 flex flex-wrap gap-1.5">
												<span class="badge-neutral rounded px-1.5 py-0.5">{selectedNode.kind}</span>
												<span class="badge-accent rounded px-1.5 py-0.5">{selectedNode.disposition}</span>
											</dd>
										</div>
										<div>
											<dt class="text-muted-foreground">Complexity Score</dt>
											<dd class="tabular-nums font-medium">{selectedNode.complexity_score}/100</dd>
										</div>
										<div>
											<dt class="text-muted-foreground">Target Revenue Cloud</dt>
											<dd class="text-foreground">{selectedNode.target_rc_capability}</dd>
										</div>
										<div>
											<dt class="text-muted-foreground">Rationale</dt>
											<dd class="text-muted-foreground">{selectedNode.rationale}</dd>
										</div>
									</dl>
								{:else}
									<p class="mt-2 text-xs text-muted-foreground">
										Select any node in the graph to inspect its complexity score and target Revenue Cloud capability.
									</p>
								{/if}
							</aside>
						</div>
					{:else if topologyTab === 'arch' && arch}
						<div class="space-y-4">
							<div class="rounded-lg border border-border bg-card p-4 shadow-2xs">
								<div class="flex flex-wrap items-center justify-between gap-2">
									<h3 class="text-sm font-semibold text-primary">{arch.recommended_platform}</h3>
									<span class="badge-neutral rounded px-2 py-0.5 text-xs">{arch.rollout_pattern}</span>
								</div>
								<p class="mt-2 text-xs text-muted-foreground">{arch.platform_rationale}</p>
							</div>

							<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
							<div tabindex="0" role="region" aria-label="TM Forum API Mapping" class="table-wrapper rounded-lg border border-border bg-card shadow-2xs">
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
							<div tabindex="0" role="region" aria-label="Data Ownership Matrix" class="table-wrapper rounded-lg border border-border bg-card shadow-2xs">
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
					{:else if topologyTab === 'sfi_ingest'}
						<div class="grid gap-4 lg:grid-cols-2">
							<div class="space-y-4 rounded-lg border border-border bg-card p-4 shadow-2xs">
								<div class="flex flex-wrap items-center justify-between gap-2">
									<div>
										<h3 class="text-sm font-semibold text-foreground">SFI Core & Multi-Org Consolidation</h3>
										<p class="text-xs text-muted-foreground">Assess vlocity_cmt to Standard OmniStudio runtime or consolidate country orgs.</p>
									</div>
									<div class="flex flex-wrap gap-2">
										<button
											type="button"
											disabled={actionBusy === 'sfi'}
											onclick={runSfiAssessment}
											class="h-8 rounded-md bg-primary px-3 text-xs font-semibold text-primary-foreground hover:opacity-90 disabled:opacity-50"
										>
											{actionBusy === 'sfi' ? 'Scanning' : 'Assess SFI Core'}
										</button>
										<button
											type="button"
											disabled={actionBusy === 'consolidate'}
											onclick={runConsolidation}
											class="h-8 rounded-md border border-border bg-background px-3 text-xs font-semibold text-foreground hover:bg-muted disabled:opacity-50"
										>
											{actionBusy === 'consolidate' ? 'Merging' : 'Consolidate Orgs'}
										</button>
									</div>
								</div>

								{#if sfiCoreReport}
									<div class="border-t border-border pt-3 text-xs">
										<p class="font-semibold text-primary">{sfiCoreReport.recommended_strategy}</p>
										<p class="tabular-nums mt-1 text-muted-foreground">
											Active OmniStudio items to migrate: {sfiCoreReport.active_components_to_migrate} / Retire: {sfiCoreReport.retire_candidates_count}
										</p>
										<ul class="mt-2 space-y-1 text-muted-foreground">
											{#each sfiCoreReport.items as item}
												<li class="flex items-center justify-between gap-2 border-b border-border/50 py-1">
													<span class="font-medium text-foreground">{item.component_name} ({item.component_type})</span>
													<span>{item.target_core_capability}</span>
												</li>
											{/each}
										</ul>
									</div>
								{:else}
									<p class="border-t border-border pt-3 text-xs text-muted-foreground">
										Run SFI Core assessment to inspect OmniScript, DataRaptor, and IntegrationProcedure migration dispositions.
									</p>
								{/if}

								{#if federatedPlan}
									<div class="border-t border-border pt-3 text-xs">
										<p class="font-semibold text-primary">
											Federated Consolidation: {federatedPlan.source_orgs.join(' + ')}
										</p>
										<p class="tabular-nums mt-1 text-muted-foreground">
											{federatedPlan.global_master_count} Global TMF620 offers merged from {federatedPlan.total_input_offers} inputs ({federatedPlan.duplicate_clusters_count} duplicate cluster).
										</p>
									</div>
								{/if}
							</div>

							<form onsubmit={submitRateCard} class="space-y-3 rounded-lg border border-border bg-card p-4 shadow-2xs">
								<div class="flex flex-wrap items-center justify-between gap-2">
									<h3 class="text-sm font-semibold text-foreground">CSV Rate Card Ingestion</h3>
									<label class="cursor-pointer rounded-md border border-border bg-background px-2.5 py-1 text-xs font-medium text-foreground hover:bg-muted">
										<span>Upload CSV</span>
										<input type="file" accept=".csv" onchange={handleCsvUpload} class="sr-only" />
									</label>
								</div>
								<div class="grid gap-2 sm:grid-cols-2">
									<label class="text-xs text-muted-foreground">
										Offer SKU
										<input bind:value={rateForm.sku} class="mt-1 h-8 w-full rounded border border-input bg-background px-2 text-xs text-foreground" />
									</label>
									<label class="text-xs text-muted-foreground">
										Product Family
										<input bind:value={rateForm.family} class="mt-1 h-8 w-full rounded border border-input bg-background px-2 text-xs text-foreground" />
									</label>
								</div>
								<label class="block text-xs text-muted-foreground">
									Rate Matrix CSV
									<textarea
										bind:value={rateForm.csv_text}
										rows="4"
										class="mt-1 w-full rounded border border-input bg-background p-2 font-mono text-xs text-foreground"
									></textarea>
								</label>
								<button
									type="submit"
									disabled={actionBusy === 'ingest'}
									class="h-8 rounded-md bg-primary px-3 text-xs font-semibold text-primary-foreground hover:opacity-90 disabled:opacity-50"
								>
									{actionBusy === 'ingest' ? 'Ingesting' : 'Ingest Rate Card'}
								</button>
								{#if rateIngestResult}
									<p class="border-t border-border pt-2 text-xs text-status-ok">
										Ingested {rateIngestResult.row_count} tiers into {rateIngestResult.offer_sku} ({rateIngestResult.matched_fields.join(', ')}).
									</p>
								{/if}
							</form>
						</div>
					{/if}
				</div>
			{:else if activeView === 'cutover'}
				<div class="space-y-4">
					<div class="flex flex-wrap items-center justify-between gap-3 border-b border-border pb-3">
						<div>
							<h2 class="text-base font-semibold text-foreground">Production Cutover Assurance Gate</h2>
							<p class="text-xs text-muted-foreground">
								Tenant-scoped human approvals, exact Decimal equivalence checks, SFDMU bundles, and encrypted org links.
							</p>
						</div>
						<div role="tablist" aria-label="Cutover Gate views" class="inline-flex flex-wrap rounded-md border border-border bg-card p-0.5 text-xs">
							{#each [
								['approvals', 'Approvals & Equivalence'],
								['billing_bundle', 'Billing & Bundle'],
								['dro_agents', 'DRO & Agents'],
								['connections', 'Org Connections']
							] as [tId, tLabel]}
								<button
									type="button"
									role="tab"
									aria-selected={cutoverTab === tId}
									onclick={() => selectSubTab(tId)}
									class={`h-8 rounded px-3 font-medium transition-colors ${
										cutoverTab === tId ? 'bg-primary text-primary-foreground' : 'text-muted-foreground hover:text-foreground'
									}`}
								>
									{tLabel}
								</button>
							{/each}
						</div>
					</div>

					<dl class="grid grid-cols-2 divide-y divide-border rounded-lg border border-border bg-card sm:grid-cols-4 sm:divide-x sm:divide-y-0">
						<div class="px-4 py-3">
							<dt class="text-xs text-muted-foreground">Registry Approvals</dt>
							<dd class="tabular-nums mt-0.5 text-xl font-semibold">
								{approvedCount} approved / {pendingCount} pending
							</dd>
						</div>
						<div class="px-4 py-3">
							<dt class="text-xs text-muted-foreground">Decimal Equivalence</dt>
							<dd class="tabular-nums mt-0.5 text-xl font-semibold text-status-ok">
								{matchedScenariosCount} / {assurance ? assurance.outcomes.length : 0} matched
							</dd>
						</div>
						<div class="px-4 py-3">
							<dt class="text-xs text-muted-foreground">Billing MRC Variance</dt>
							<dd class="tabular-nums mt-0.5 text-xl font-semibold text-status-warn">
								EUR {recon ? recon.total_variance_mrc : '0.00'}
							</dd>
						</div>
						<div class="px-4 py-3">
							<dt class="text-xs text-muted-foreground">Bundle Gate Status</dt>
							<dd class={`tabular-nums mt-0.5 text-xl font-semibold ${bundle?.gated_approvals.length ? 'text-status-warn' : 'text-status-ok'}`}>
								{bundle?.gated_approvals.length ? `${bundle.gated_approvals.length} gated` : 'Cleared'}
							</dd>
						</div>
					</dl>

					{#if cutoverTab === 'approvals'}
						<div class="space-y-4">
							<div class="flex flex-wrap items-center justify-between gap-2">
								<h3 class="text-sm font-semibold text-foreground">Migration Control Plane Registry</h3>
								<button
									type="button"
									disabled={actionBusy === 'sync'}
									onclick={syncRegistry}
									class="h-8 rounded-md bg-primary px-3 text-xs font-semibold text-primary-foreground shadow-2xs hover:opacity-90 disabled:opacity-50"
								>
									{actionBusy === 'sync' ? 'Syncing' : 'Sync Registry from Estate'}
								</button>
							</div>

							{#if registry.length === 0}
								<div class="rounded-lg border border-border bg-card p-6 text-center text-sm text-muted-foreground">
									No entities registered yet for tenant <strong>{tenantId}</strong>. Select <strong>Sync Registry from Estate</strong> to populate human-approval gates.
								</div>
							{:else}
								<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
								<div tabindex="0" role="region" aria-label="Migration Registry Table" class="table-wrapper rounded-lg border border-border bg-card shadow-2xs">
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
														<span class={`rounded px-2 py-0.5 text-xs font-semibold ${statusBadgeClass(rec.state)}`}>
															{rec.state}
														</span>
													</td>
													<td data-label="Target Capability" class="p-3 text-xs text-muted-foreground">{rec.target_capability}</td>
													<td data-label="Action" class="p-3">
														{#if rec.state === 'awaiting_approval'}
															<button
																type="button"
																disabled={actionBusy === rec.entity_id}
																onclick={() => approveEntity(rec.entity_id)}
																class="h-7 rounded bg-secondary px-2.5 text-xs font-semibold text-secondary-foreground hover:opacity-90 disabled:opacity-50"
															>
																Approve
															</button>
														{:else}
															<span class="text-xs text-muted-foreground">{rec.approved_by || 'System'}</span>
														{/if}
													</td>
												</tr>
											{/each}
										</tbody>
									</table>
								</div>
							{/if}

							{#if assurance}
								<div class="space-y-2 pt-2">
									<div class="flex flex-wrap items-center justify-between gap-2">
										<h3 class="text-sm font-semibold text-foreground">Revenue Equivalence Verification</h3>
										<span class="text-xs text-muted-foreground">
											Approved proposals: {assurance.approved_proposal_ids.join(', ') || 'None (baseline)'}
										</span>
									</div>
									<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
									<div tabindex="0" role="region" aria-label="Revenue Equivalence Table" class="table-wrapper rounded-lg border border-border bg-card shadow-2xs">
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
														<td data-label="CPQ MRC" class="tabular-nums p-3">{item.source_snapshot.total_mrc}</td>
														<td data-label="RC MRC" class="tabular-nums p-3">{item.target_snapshot.total_mrc}</td>
														<td data-label="CPQ NRC" class="tabular-nums p-3">{item.source_snapshot.total_nrc}</td>
														<td data-label="RC NRC" class="tabular-nums p-3">{item.target_snapshot.total_nrc}</td>
														<td data-label="TCV Delta" class="tabular-nums p-3">{item.report.tcv_delta}</td>
														<td data-label="Status" class="p-3">
															<span class={`rounded px-2 py-0.5 text-xs font-semibold ${statusBadgeClass(item.report.status)}`}>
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

							{#if scenarioLibrary}
								<div class="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-border bg-card px-4 py-3 text-xs">
									<span class="font-semibold text-foreground">33-Scenario Telecom Library</span>
									<span class="tabular-nums font-semibold text-status-ok">
										{scenarioLibrary.verified_count}/{scenarioLibrary.total_scenarios} scenarios verified
									</span>
								</div>
							{/if}
						</div>
					{:else if cutoverTab === 'billing_bundle'}
						<div class="space-y-4">
							{#if bundle}
								<div class="rounded-lg border border-border bg-card p-4 shadow-2xs">
									<div class="flex flex-wrap items-center justify-between gap-2">
										<div>
											<h3 class="text-sm font-semibold text-primary">SFDMU PCM Bundle: {bundle.bundle_name}</h3>
											<p class="mt-0.5 text-xs text-muted-foreground">Output directory: <code>{bundle.output_dir}</code></p>
										</div>
										<button
											type="button"
											disabled={actionBusy === 'bundle'}
											onclick={rebuildBundle}
											class="h-8 rounded-md bg-primary px-3 text-xs font-semibold text-primary-foreground hover:opacity-90 disabled:opacity-50"
										>
											{actionBusy === 'bundle' ? 'Generating' : 'Rebuild SFDMU Bundle'}
										</button>
									</div>
									<p class="mt-2 text-xs text-muted-foreground">
										<strong>Required Features:</strong> {bundle.required_org_features.join(', ')}
									</p>
								</div>

								<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
								<div tabindex="0" role="region" aria-label="SFDMU Bundle Steps" class="table-wrapper rounded-lg border border-border bg-card shadow-2xs">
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
													<th class="tabular-nums p-3">{step.step_order}</th>
													<td data-label="Phase" class="p-3">{step.phase}</td>
													<td data-label="Target Object" class="p-3 text-muted-foreground">{step.target_object}</td>
													<td data-label="Records" class="tabular-nums p-3">{step.record_count}</td>
													<td data-label="Command" class="p-3 text-xs text-primary"><code>{step.command}</code></td>
												</tr>
											{/each}
										</tbody>
									</table>
								</div>
							{/if}

							{#if recon}
								<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
								<div tabindex="0" role="region" aria-label="Contract and Billing Reconciliation" class="table-wrapper rounded-lg border border-border bg-card shadow-2xs">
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
													<td data-label="CPQ MRC" class="tabular-nums p-3">{item.cpq_mrc}</td>
													<td data-label="Billing MRC" class="tabular-nums p-3">{item.billing_mrc}</td>
													<td data-label="Variance" class="tabular-nums p-3">{item.variance_mrc}</td>
													<td data-label="Status" class="p-3">
														<span class={`rounded px-2 py-0.5 text-xs font-semibold ${statusBadgeClass(item.status)}`}>
															{item.status}
														</span>
													</td>
												</tr>
											{/each}
										</tbody>
									</table>
								</div>
							{/if}
						</div>
					{:else if cutoverTab === 'dro_agents'}
						<div class="space-y-4">
							{#if dro}
								<div class="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-border bg-card p-4 shadow-2xs">
									<div>
										<h3 class="text-sm font-semibold text-primary">DRO Decomposition & Hybrid Coexistence</h3>
										<p class="mt-0.5 text-xs text-muted-foreground">{dro.rollout_pattern}</p>
									</div>
									<label class="flex items-center gap-2 text-xs text-muted-foreground">
										<span>Migration Pattern</span>
										<select
											bind:value={selectedPattern}
											onchange={loadAll}
											class="h-8 rounded-md border border-input bg-background px-2 text-xs text-foreground"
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

								<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
								<div tabindex="0" role="region" aria-label="Coexistence Checks" class="table-wrapper rounded-lg border border-border bg-card shadow-2xs">
									<table class="rise-table text-sm">
										<thead>
											<tr class="border-b border-border text-left text-xs text-muted-foreground">
												<th class="p-3">Check</th>
												<th class="p-3">Domain</th>
												<th class="p-3">Status</th>
												<th class="p-3">Rule</th>
											</tr>
										</thead>
										<tbody>
											{#each dro.coexistence_checks as chk}
												<tr class="border-b border-border/60">
													<th class="p-3 text-primary">{chk.check_id}</th>
													<td data-label="Domain" class="p-3">{chk.domain}</td>
													<td data-label="Status" class="p-3">
														<span class={`rounded px-2 py-0.5 text-xs font-semibold ${statusBadgeClass(chk.status)}`}>
															{chk.status}
														</span>
													</td>
													<td data-label="Rule" class="p-3 text-xs text-muted-foreground">{chk.rule}</td>
												</tr>
											{/each}
										</tbody>
									</table>
								</div>
							{/if}

							{#if agentsReport}
								<div class="rounded-lg border border-border bg-card p-4 shadow-2xs">
									<div class="flex flex-wrap items-center justify-between gap-2">
										<h3 class="text-sm font-semibold text-primary">11-Agent LangGraph Workforce</h3>
										<span class="badge-accent rounded px-2 py-0.5 text-xs font-semibold">
											{agentsReport.gate_status}
										</span>
									</div>
									<p class="mt-2 text-xs text-muted-foreground">
										<strong>Pipeline:</strong> {agentsReport.executed_agents.join(' -> ')}
									</p>
									<p class="mt-1 text-xs text-foreground/90">{agentsReport.next_action}</p>
								</div>
							{/if}

							{#if executionEvents.length}
								<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
								<div tabindex="0" role="region" aria-label="Live Execution Traces" class="table-wrapper rounded-lg border border-border bg-card shadow-2xs">
									<table class="rise-table text-xs">
										<thead>
											<tr class="border-b border-border text-left text-muted-foreground">
												<th class="p-3">Operation</th>
												<th class="p-3">Trace ID</th>
												<th class="p-3">Status</th>
												<th class="p-3">Duration</th>
											</tr>
										</thead>
										<tbody>
											{#each executionEvents.slice(0, 8) as ev}
												<tr class="border-b border-border/60 font-mono">
													<th class="p-3">{ev.operation}</th>
													<td data-label="Trace ID" class="p-3 text-muted-foreground">{ev.trace_id}</td>
													<td data-label="Status" class="p-3">{ev.status}</td>
													<td data-label="Duration" class="tabular-nums p-3">{ev.duration_ms}ms</td>
												</tr>
											{/each}
										</tbody>
									</table>
								</div>
							{/if}
						</div>
					{:else if cutoverTab === 'connections'}
						<div class="grid gap-4 lg:grid-cols-[360px_minmax(0,1fr)]">
							<form onsubmit={saveConnection} class="space-y-3 rounded-lg border border-border bg-card p-4 shadow-2xs">
								<h3 class="text-sm font-semibold text-foreground">
									Save Encrypted Org Connection ({tenantId})
								</h3>
								<label class="block text-xs text-muted-foreground">
									Alias
									<input bind:value={connForm.alias} required class="mt-1 h-8 w-full rounded border border-input bg-background px-2 text-xs text-foreground" />
								</label>
								<label class="block text-xs text-muted-foreground">
									Org Type
									<select bind:value={connForm.org_type} class="mt-1 h-8 w-full rounded border border-input bg-background px-2 text-xs text-foreground">
										<option value="sandbox">Sandbox</option>
										<option value="scratch">Scratch Org</option>
										<option value="production">Production (Read-Only)</option>
									</select>
								</label>
								<label class="block text-xs text-muted-foreground">
									Login URL
									<input bind:value={connForm.login_url} required class="mt-1 h-8 w-full rounded border border-input bg-background px-2 text-xs text-foreground" />
								</label>
								<label class="block text-xs text-muted-foreground">
									Username
									<input bind:value={connForm.username} required class="mt-1 h-8 w-full rounded border border-input bg-background px-2 text-xs text-foreground" />
								</label>
								<label class="block text-xs text-muted-foreground">
									Access Token / Secret (Fernet Encrypted)
									<input
										type="password"
										bind:value={connForm.secret}
										placeholder="Never echoed in API/UI responses"
										required
										class="mt-1 h-8 w-full rounded border border-input bg-background px-2 text-xs text-foreground"
									/>
								</label>
								<button
									type="submit"
									disabled={actionBusy === 'connection'}
									class="h-8 rounded-md bg-primary px-3 text-xs font-semibold text-primary-foreground hover:opacity-90 disabled:opacity-50"
								>
									{actionBusy === 'connection' ? 'Encrypting' : 'Store Connection'}
								</button>
							</form>

							<div class="rounded-lg border border-border bg-card p-4 shadow-2xs">
								<h3 class="text-sm font-semibold text-foreground">Stored Tenant Connections</h3>
								{#if connections.length === 0}
									<p class="mt-3 text-xs text-muted-foreground">
										No encrypted connections stored yet for tenant <strong>{tenantId}</strong>.
									</p>
								{:else}
									<div class="table-wrapper mt-3">
										<table class="rise-table text-xs">
											<thead>
												<tr class="border-b border-border text-left text-muted-foreground">
													<th class="p-2.5">Alias</th>
													<th class="p-2.5">Type</th>
													<th class="p-2.5">Username</th>
													<th class="p-2.5">Login URL</th>
													<th class="p-2.5">Secret</th>
												</tr>
											</thead>
											<tbody>
												{#each connections as conn}
													<tr class="border-b border-border/60">
														<th class="p-2.5 text-primary">{conn.alias}</th>
														<td data-label="Type" class="p-2.5">{conn.org_type}</td>
														<td data-label="Username" class="p-2.5 text-muted-foreground">{conn.username}</td>
														<td data-label="Login URL" class="p-2.5 text-muted-foreground">{conn.login_url}</td>
														<td data-label="Secret" class="p-2.5">
															<span class="badge-ok rounded px-1.5 py-0.5 font-medium">Encrypted</span>
														</td>
													</tr>
												{/each}
											</tbody>
										</table>
									</div>
								{/if}
							</div>
						</div>
					{/if}
				</div>
			{:else if activeView === 'executive'}
				<div class="space-y-4">
					<div class="flex flex-wrap items-center justify-between gap-3 border-b border-border pb-3">
						<div>
							<h2 class="text-base font-semibold text-foreground">Executive Business Case & Readiness</h2>
							<p class="text-xs text-muted-foreground">
								Interactive ROI modeling, Digital Twin cutover readiness, Workshop scorecard, and 8 Telco Innovation Packs.
							</p>
						</div>
						<div role="tablist" aria-label="Executive views" class="inline-flex rounded-md border border-border bg-card p-0.5 text-xs">
							{#each [['roi_twin', 'ROI & Digital Twin'], ['workshop_packs', 'Workshop & Packs']] as [tId, tLabel]}
								<button
									type="button"
									role="tab"
									aria-selected={executiveTab === tId}
									onclick={() => selectSubTab(tId)}
									class={`h-8 rounded px-3 font-medium transition-colors ${
										executiveTab === tId ? 'bg-primary text-primary-foreground' : 'text-muted-foreground hover:text-foreground'
									}`}
								>
									{tLabel}
								</button>
							{/each}
						</div>
					</div>

					{#if executiveTab === 'roi_twin'}
						<div class="grid gap-4 lg:grid-cols-2">
							<form onsubmit={recalculateRoi} class="space-y-3 rounded-lg border border-border bg-card p-4 shadow-2xs">
								<h3 class="text-sm font-semibold text-foreground">Editable Business Case Inputs</h3>
								<div class="grid gap-3 sm:grid-cols-2">
									<label class="text-xs text-muted-foreground">
										Transformation Scenario
										<select bind:value={roiForm.scenario} class="mt-1 h-9 w-full rounded-md border border-input bg-background px-2 text-xs text-foreground">
											<option value="minimal_migration">Minimal Migration</option>
											<option value="selective_transformation">Selective Transformation</option>
											<option value="business_reinvention">Business Reinvention</option>
										</select>
									</label>
									<label class="text-xs text-muted-foreground">
										Products
										<input type="number" bind:value={roiForm.product_count} class="tabular-nums mt-1 h-9 w-full rounded-md border border-input bg-background px-2 text-xs text-foreground" />
									</label>
									<label class="text-xs text-muted-foreground">
										Annual Quotes
										<input type="number" bind:value={roiForm.annual_quotes} class="tabular-nums mt-1 h-9 w-full rounded-md border border-input bg-background px-2 text-xs text-foreground" />
									</label>
									<label class="text-xs text-muted-foreground">
										Quote Turnaround (Days)
										<input type="text" bind:value={roiForm.avg_quote_turnaround_days} class="tabular-nums mt-1 h-9 w-full rounded-md border border-input bg-background px-2 text-xs text-foreground" />
									</label>
								</div>
								<button
									type="submit"
									disabled={actionBusy === 'roi'}
									class="h-9 rounded-md bg-primary px-4 text-xs font-semibold text-primary-foreground shadow-2xs hover:opacity-90 disabled:opacity-50"
								>
									{actionBusy === 'roi' ? 'Calculating' : 'Recalculate ROI'}
								</button>
							</form>

							{#if roi}
								<div class="rounded-lg border border-border bg-card p-4 shadow-2xs">
									<h3 class="text-sm font-semibold text-foreground">Projected Business Value</h3>
									<dl class="mt-3 grid grid-cols-2 gap-3 border-b border-border pb-3 text-sm">
										<div>
											<dt class="text-xs text-muted-foreground">Est. Investment</dt>
											<dd class="tabular-nums font-semibold">EUR {roi.estimated_investment_eur}</dd>
										</div>
										<div>
											<dt class="text-xs text-muted-foreground">Payback Period</dt>
											<dd class="tabular-nums font-semibold">{roi.payback_months} months</dd>
										</div>
										<div>
											<dt class="text-xs text-muted-foreground">Annual Op Savings</dt>
											<dd class="tabular-nums font-semibold text-status-ok">EUR {roi.annual_operational_savings_eur}</dd>
										</div>
										<div>
											<dt class="text-xs text-muted-foreground">Target Quote Time</dt>
											<dd class="tabular-nums font-semibold">{roi.projected_quote_turnaround_days} days</dd>
										</div>
									</dl>
									<p class="mt-2.5 text-xs text-foreground/85"><strong>Confidence:</strong> {roi.confidence_level}</p>
									<ul class="mt-1.5 list-disc space-y-1 pl-4 text-xs text-muted-foreground">
										{#each roi.assumptions as item}
											<li>{item}</li>
										{/each}
									</ul>
								</div>
							{/if}
						</div>

						{#if twin}
							<div class="rounded-lg border border-border bg-card p-4 shadow-2xs">
								<div class="flex flex-wrap items-center justify-between gap-4">
									<div>
										<h3 class="text-sm font-semibold text-primary">Digital Migration Twin: {twin.estate_name}</h3>
										<p class="mt-0.5 text-xs text-muted-foreground">{twin.recommended_platform} ({twin.rollout_pattern})</p>
									</div>
									<div class="text-right">
										<div class="text-xs text-muted-foreground">Cutover Readiness</div>
										<div class="tabular-nums text-2xl font-bold text-status-ok">{twin.readiness_score_pct}%</div>
									</div>
								</div>
								<div class="mt-3 grid gap-2 border-t border-border pt-3 text-xs sm:grid-cols-3">
									<div>Equivalence: <strong class="tabular-nums">{twin.equivalence_matched_count}/{twin.equivalence_scenarios_total}</strong></div>
									<div>Reconciled Contracts: <strong class="tabular-nums">{twin.reconciled_contracts_count}</strong></div>
									<div>TMF Coverage: <strong>{twin.tm_forum_apis_covered.join(', ')}</strong></div>
								</div>
								{#if twin.signoff_blockers.length}
									<ul class="mt-2.5 list-disc space-y-1 border-t border-border pt-2.5 pl-4 text-xs text-status-warn">
										{#each twin.signoff_blockers as b}
											<li>{b}</li>
										{/each}
									</ul>
								{/if}
							</div>
						{/if}
					{:else if executiveTab === 'workshop_packs'}
						<div class="space-y-4">
							{#if workshopPack}
								<div class="rounded-lg border border-border bg-card p-4 shadow-2xs">
									<div class="flex flex-wrap items-center justify-between gap-2">
										<h3 class="text-sm font-semibold text-primary">Customer Assessment Workshop Pack</h3>
										<span class="badge-accent tabular-nums rounded px-2 py-0.5 text-xs font-semibold">
											Readiness {workshopPack.readiness_score_pct}%
										</span>
									</div>
									<p class="mt-1.5 text-xs text-muted-foreground">{workshopPack.executive_proposition}</p>
									<div class="table-wrapper mt-3">
										<table class="rise-table text-xs">
											<thead>
												<tr class="border-b border-border text-left text-muted-foreground">
													<th class="p-2.5">Step</th>
													<th class="p-2.5">Demo Moment</th>
													<th class="p-2.5">Studio</th>
													<th class="p-2.5">Evidence</th>
												</tr>
											</thead>
											<tbody>
												{#each workshopPack.demo_moments as dm}
													<tr class="border-b border-border/60">
														<th class="tabular-nums p-2.5">{dm.step_number}</th>
														<td data-label="Moment" class="p-2.5 font-medium">{dm.title}</td>
														<td data-label="Studio" class="p-2.5 text-primary">{dm.studio}</td>
														<td data-label="Evidence" class="p-2.5 text-muted-foreground">{dm.evidence_summary}</td>
													</tr>
												{/each}
											</tbody>
										</table>
									</div>
								</div>
							{/if}

							<div class="grid gap-3 md:grid-cols-2 lg:grid-cols-4">
								{#each packs as p}
									<article class="rounded-lg border border-border bg-card p-3.5 shadow-2xs">
										<div class="text-xs font-semibold text-primary">{p.category}</div>
										<h3 class="mt-1 text-sm font-semibold">{p.name}</h3>
										<p class="mt-1.5 text-xs text-muted-foreground">{p.summary}</p>
										<p class="mt-2.5 border-t border-border/60 pt-2 text-xs text-muted-foreground">
											<strong>SKU:</strong> {p.sample_offer.sku}
										</p>
									</article>
								{/each}
							</div>
						</div>
					{/if}
				</div>
			{:else if activeView === 'about'}
				<section aria-labelledby="about-heading" class="flex flex-col gap-3">
					<div class="rounded-lg border border-border bg-card p-4 shadow-2xs">
						<div class="flex flex-wrap items-baseline justify-between gap-2">
							<h2 id="about-heading" class="text-base font-semibold text-primary">
								TELCO RISE: Open AI-Led Telecom Revenue Transformation Factory
							</h2>
							<span class="badge-accent rounded px-2 py-0.5 text-xs font-semibold">
								7 Migration Paths / Open Standard
							</span>
						</div>
						<p class="mt-1 text-xs leading-relaxed text-muted-foreground">
							TELCO RISE transforms legacy Salesforce CPQ, Vlocity SFI, spreadsheet rate cards, and monolithic BSS estates into native Salesforce Core Revenue Cloud (RLM + DRO). Every source plugs into one canonical hub, keeping deterministic metadata/AST analysis and exact Decimal revenue parity ahead of human-approved deployment.
						</p>

						<figure class="mt-3 border-t border-border/70 pt-3">
							<svg
								role="img"
								aria-labelledby="rise-infographic-title"
								viewBox="0 0 920 116"
								class="block h-auto w-full"
							>
								<title id="rise-infographic-title">
									TELCO RISE Hub-and-Spoke Architecture linking 7 telco source paths through the canonical EstateGraph and TelcoOfferIR core to Salesforce Revenue Cloud, DRO, and TM Forum OpenAPIs.
								</title>
								<rect x="4" y="8" width="262" height="100" rx="8" class="fill-background stroke-border" stroke-width="1.5" />
								<text x="18" y="28" class="fill-primary text-[11px] font-bold">1. Source Estates (7 Paths)</text>
								<text x="18" y="47" class="fill-foreground text-[11px]">Salesforce CPQ (SBQQ) & Billing</text>
								<text x="18" y="64" class="fill-foreground text-[11px]">SFI / Vlocity CME & OmniStudio</text>
								<text x="18" y="81" class="fill-foreground text-[11px]">Excel/CSV Rates & Multi-Org M&A</text>
								<text x="18" y="98" class="fill-foreground text-[11px]">Legacy BSS (Amdocs / Netcracker)</text>

								<path d="M274 58 H318" stroke="currentColor" class="text-primary" stroke-width="2" />
								<polygon points="318,53 328,58 318,63" class="fill-primary" />

								<rect x="332" y="4" width="256" height="108" rx="8" class="fill-primary/10 stroke-primary" stroke-width="2" />
								<text x="460" y="25" text-anchor="middle" class="fill-primary text-[11px] font-bold">2. Canonical Hub (Deterministic)</text>
								<rect x="348" y="35" width="224" height="22" rx="4" class="fill-card stroke-border" stroke-width="1" />
								<text x="460" y="50" text-anchor="middle" class="fill-foreground text-[11px] font-semibold">EstateGraph + Static AST + PII Scrub</text>
								<rect x="348" y="62" width="224" height="22" rx="4" class="fill-card stroke-border" stroke-width="1" />
								<text x="460" y="77" text-anchor="middle" class="fill-foreground text-[11px] font-semibold">TelcoOfferIR + Decimal Equivalence</text>
								<text x="460" y="100" text-anchor="middle" class="fill-muted-foreground text-[10px]">Tenant-Scoped Registry & 11-Agent Gates</text>

								<path d="M594 58 H638" stroke="currentColor" class="text-primary" stroke-width="2" />
								<polygon points="638,53 648,58 638,63" class="fill-primary" />

								<rect x="652" y="8" width="264" height="100" rx="8" class="fill-background stroke-border" stroke-width="1.5" />
								<text x="666" y="28" class="fill-primary text-[11px] font-bold">3. Target Revenue Cloud</text>
								<text x="666" y="47" class="fill-foreground text-[11px]">PCM Catalog, Context & Pricing XML</text>
								<text x="666" y="64" class="fill-foreground text-[11px]">Ordered SFDMU Data + DRO Fulfillment</text>
								<text x="666" y="81" class="fill-foreground text-[11px]">TMF620-TMF679 Bridge & MuleSoft</text>
								<text x="666" y="98" class="fill-foreground text-[11px]">NaaS / CAMARA & Agentforce Actions</text>
							</svg>
						</figure>
					</div>

					<div class="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
						{#each MIGRATION_PATHS as mp}
							<article class="rounded-lg border border-border bg-card p-3 shadow-2xs">
								<div class="flex items-center justify-between gap-1 text-xs">
									<span class="font-semibold text-primary">{mp.id}</span>
									<span class="badge-neutral rounded px-1.5 py-0.5 text-[11px]">{mp.tag}</span>
								</div>
								<h3 class="mt-1 text-xs font-semibold text-foreground">{mp.title}</h3>
								<p class="mt-1 text-xs leading-snug text-muted-foreground">{mp.summary}</p>
							</article>
						{/each}
						<article class="rounded-lg border border-primary/40 bg-primary/5 p-3 shadow-2xs">
							<div class="flex items-center justify-between gap-1 text-xs">
								<span class="font-semibold text-primary">Core Guarantees</span>
								<span class="badge-accent rounded px-1.5 py-0.5 text-[11px]">CLI / API / MCP</span>
							</div>
							<h3 class="mt-1 text-xs font-semibold text-foreground">Built for Production Cutovers</h3>
							<p class="mt-1 text-xs leading-snug text-muted-foreground">
								Exact Decimal MRC/NRC/TCV verification, tenant-isolated Registry gates, encrypted credentials, and 8 Telco Innovation Packs.
							</p>
						</article>
					</div>
				</section>
			{/if}
		</main>
	</div>
</div>
