<script lang="ts">
	import { writable } from 'svelte/store';
	import { Background, Controls, SvelteFlow, type Edge, type Node } from '@xyflow/svelte';
	import type { EstateGraph, EstateNode } from './types';

	let {
		graph,
		colorMode = 'dark',
		onSelectNode
	}: {
		graph: EstateGraph;
		colorMode?: 'light' | 'dark' | 'system';
		onSelectNode?: (node: EstateNode) => void;
	} = $props();

	const LAYER_COL: Record<string, number> = {
		Integration: 0,
		ApexClass: 0,
		Flow: 0,
		QCP: 0,
		PriceRule: 1,
		LookupQuery: 1,
		DiscountSchedule: 1,
		ProductRule: 1,
		ProductFeature: 2,
		ProductOption: 2,
		Product: 3
	};

	const DISP_BORDER: Record<string, string> = {
		migrate_minimal: 'var(--status-ok)',
		redesign_for_rc: 'var(--status-warn)',
		retire_or_consolidate: 'var(--status-danger)',
		coexist_temporarily: 'var(--status-coexist)'
	};

	const nodesStore = writable<Node[]>([]);
	const edgesStore = writable<Edge[]>([]);

	$effect(() => {
		const cols: EstateNode[][] = [[], [], [], []];
		for (const n of graph.nodes) {
			cols[LAYER_COL[n.kind] ?? 1].push(n);
		}
		const nextNodes: Node[] = [];
		cols.forEach((col, cIdx) => {
			col.forEach((n, rIdx) => {
				const border = DISP_BORDER[n.disposition] ?? 'var(--status-info)';
				nextNodes.push({
					id: n.id,
					position: { x: cIdx * 310 + 24, y: rIdx * 92 + 24 },
					data: { label: `${n.name} (${n.kind})` },
					style: `background:var(--card);color:var(--card-foreground);border:2px solid ${border};border-radius:var(--radius-md);font-size:12px;width:250px;padding:8px 10px;overflow-wrap:anywhere;box-shadow:var(--shadow-sm);`
				});
			});
		});
		const nextEdges: Edge[] = graph.edges.map((e, idx) => ({
			id: `e-${idx}`,
			source: e.source_id,
			target: e.target_id,
			label: e.relation,
			animated: e.relation === 'EXECUTES_QCP' || e.relation === 'CALLS_APEX'
		}));
		nodesStore.set(nextNodes);
		edgesStore.set(nextEdges);
	});

	function handleNodeClick({ node }: { node: Node }) {
		const found = graph.nodes.find((n) => n.id === node.id);
		if (found && onSelectNode) {
			onSelectNode(found);
		}
	}
</script>

<div class="h-[540px] w-full rounded-lg border border-border bg-card shadow-xs">
	<SvelteFlow
		nodes={nodesStore}
		edges={edgesStore}
		{colorMode}
		proOptions={{ hideAttribution: true }}
		fitView
		on:nodeclick={(e) => handleNodeClick(e.detail)}
	>
		<Background />
		<Controls />
	</SvelteFlow>
</div>
