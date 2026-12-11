<script lang="ts">
	import { writable } from 'svelte/store';
	import { Background, Controls, SvelteFlow, type Edge, type Node } from '@xyflow/svelte';
	import type { EstateGraph, EstateNode } from './types';

	let {
		graph,
		onSelectNode
	}: {
		graph: EstateGraph;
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
		migrate_minimal: '#22c55e',
		redesign_for_rc: '#f59e0b',
		retire_or_consolidate: '#ef4444',
		coexist_temporarily: '#a855f7'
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
				const border = DISP_BORDER[n.disposition] ?? '#38bdf8';
				nextNodes.push({
					id: n.id,
					position: { x: cIdx * 280 + 24, y: rIdx * 84 + 24 },
					data: { label: `${n.name} (${n.kind})` },
					style: `background:#0f172a;color:#f8fafc;border:2px solid ${border};border-radius:8px;font-size:12px;width:220px;`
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

<div class="h-[540px] w-full rounded-lg border border-slate-800 bg-slate-950">
	<SvelteFlow
		nodes={nodesStore}
		edges={edgesStore}
		fitView
		on:nodeclick={(e) => handleNodeClick(e.detail)}
	>
		<Background />
		<Controls />
	</SvelteFlow>
</div>
