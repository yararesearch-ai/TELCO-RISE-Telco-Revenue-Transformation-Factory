"""Self-contained interactive HTML dependency graph renderer for EstateGraph."""

import html

from telco_rise.schemas.estate_graph import EstateGraph


def render_html_graph(graph: EstateGraph) -> str:
    """Render a zero-dependency interactive HTML dependency graph for an EstateGraph."""
    title = html.escape(f"TELCO RISE - {graph.estate_name}")
    safe_json = graph.model_dump_json().replace("<", "\\u003c").replace(">", "\\u003e")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
  :root {{
    --bg: #0f172a;
    --panel: #1e293b;
    --border: #334155;
    --text: #f8fafc;
    --muted: #94a3b8;
    --accent: #38bdf8;
    --migrate: #22c55e;
    --redesign: #f59e0b;
    --retire: #ef4444;
    --coexist: #a855f7;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: var(--bg); color: var(--text); height: 100vh; display: flex; flex-direction: column;
  }}
  header {{
    padding: 12px 20px; border-bottom: 1px solid var(--border); background: #0b1220;
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px;
  }}
  header h1 {{ margin: 0; font-size: 16px; font-weight: 600; color: var(--accent); }}
  .stats {{ display: flex; gap: 16px; font-size: 13px; color: var(--muted); }}
  .stats strong {{ color: var(--text); }}
  .toolbar {{
    padding: 10px 20px; border-bottom: 1px solid var(--border); background: var(--panel);
    display: flex; flex-wrap: wrap; gap: 8px; align-items: center;
  }}
  .pill {{
    border: 1px solid var(--border); background: transparent; color: var(--text);
    padding: 5px 10px; border-radius: 999px; font-size: 12px; cursor: pointer;
  }}
  .pill.active {{
    background: var(--accent); color: #0f172a; border-color: var(--accent); font-weight: 600;
  }}
  input[type="search"] {{
    margin-left: auto; background: var(--bg); color: var(--text); border: 1px solid var(--border);
    padding: 6px 10px; border-radius: 6px; font-size: 13px; min-width: 220px;
  }}
  main {{ flex: 1; display: grid; grid-template-columns: 1fr 340px; min-height: 0; }}
  #canvas-wrap {{
    position: relative; overflow: auto; background-size: 20px 20px;
    background-image: radial-gradient(#1e293b 1px, transparent 1px);
  }}
  svg {{ display: block; min-width: 100%; min-height: 100%; }}
  aside {{
    border-left: 1px solid var(--border); background: var(--panel); padding: 16px; overflow-y: auto;
  }}
  aside h2 {{ margin: 0 0 8px; font-size: 15px; }}
  .badge {{
    display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 600;
    margin-bottom: 10px;
  }}
  .meta-row {{ margin: 8px 0; font-size: 13px; }}
  .meta-label {{
    color: var(--muted); font-size: 11px; text-transform: uppercase; letter-spacing: .04em;
  }}
  ul.deps {{ padding-left: 16px; margin: 6px 0; font-size: 12px; color: var(--muted); }}
  .node-box {{ cursor: pointer; }}
  .node-box rect {{ stroke-width: 1.5; rx: 8; }}
  .node-box.selected rect {{ stroke: #ffffff; stroke-width: 2.5; }}
</style>
</head>
<body>
<header>
  <h1 id="estate-title">{title}</h1>
  <div class="stats" id="stats"></div>
</header>
<div class="toolbar">
  <button class="pill active" data-disp="all">All</button>
  <button class="pill" data-disp="migrate_minimal">Migrate Minimal</button>
  <button class="pill" data-disp="redesign_for_rc">Redesign for RC</button>
  <button class="pill" data-disp="coexist_temporarily">Coexist</button>
  <button class="pill" data-disp="retire_or_consolidate">Retire / Consolidate</button>
  <input id="search" type="search" placeholder="Search SKU, rule, QCP, Apex...">
</div>
<main>
  <div id="canvas-wrap"><svg id="graph"></svg></div>
  <aside id="inspector">
    <h2>Component Inspector</h2>
    <p style="color: var(--muted); font-size: 13px;">
      Click any node to inspect dependencies, complexity, and target Revenue Cloud capability.
    </p>
  </aside>
</main>
<script>
const GRAPH = {safe_json};
const COLORS = {{
  migrate_minimal: "#22c55e",
  redesign_for_rc: "#f59e0b",
  retire_or_consolidate: "#ef4444",
  coexist_temporarily: "#a855f7",
}};
const LAYER_COL = {{
  Integration: 0, ApexClass: 0, Flow: 0, QCP: 0,
  PriceRule: 1, LookupQuery: 1, DiscountSchedule: 1, ProductRule: 1,
  ProductFeature: 2, ProductOption: 2,
  Product: 3,
}};

const statsEl = document.getElementById("stats");
[
  ["Nodes", GRAPH.summary.total_nodes],
  ["Edges", GRAPH.summary.total_edges],
  ["Clusters", GRAPH.summary.cluster_count],
  ["Avg Complexity", GRAPH.summary.average_complexity + "/100"],
].forEach(([k, v]) => {{
  const span = document.createElement("span");
  span.textContent = k + ": ";
  const strong = document.createElement("strong");
  strong.textContent = String(v);
  span.appendChild(strong);
  statsEl.appendChild(span);
}});

let activeDisp = "all";
let searchQuery = "";
let selectedId = null;

function computePositions(nodes) {{
  const cols = [[], [], [], []];
  nodes.forEach(n => cols[LAYER_COL[n.kind] ?? 1].push(n));
  const pos = {{}};
  const colWidth = 290, rowHeight = 76, padX = 36, padY = 36;
  let maxRows = 1;
  cols.forEach((col, cIdx) => {{
    col.sort((a, b) => b.complexity_score - a.complexity_score);
    maxRows = Math.max(maxRows, col.length);
    col.forEach((n, rIdx) => {{
      pos[n.id] = {{ x: padX + cIdx * colWidth, y: padY + rIdx * rowHeight, w: 210, h: 52 }};
    }});
  }});
  return {{ pos, width: padX * 2 + 4 * colWidth, height: padY * 2 + maxRows * rowHeight }};
}}

function render() {{
  const svg = document.getElementById("graph");
  svg.replaceChildren();
  const q = searchQuery.trim().toLowerCase();
  const visible = GRAPH.nodes.filter(n => {{
    const dispOk = activeDisp === "all" || n.disposition === activeDisp;
    const textOk = !q || n.name.toLowerCase().includes(q)
      || n.id.toLowerCase().includes(q) || n.kind.toLowerCase().includes(q);
    return dispOk && textOk;
  }});
  const visibleSet = new Set(visible.map(n => n.id));
  const {{ pos, width, height }} = computePositions(visible);
  svg.setAttribute("width", String(width));
  svg.setAttribute("height", String(height));

  const defs = document.createElementNS("http://www.w3.org/2000/svg", "defs");
  const marker = document.createElementNS("http://www.w3.org/2000/svg", "marker");
  marker.setAttribute("id", "arrow");
  marker.setAttribute("viewBox", "0 0 10 10");
  marker.setAttribute("refX", "9");
  marker.setAttribute("refY", "5");
  marker.setAttribute("markerWidth", "6");
  marker.setAttribute("markerHeight", "6");
  marker.setAttribute("orient", "auto-start-reverse");
  const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
  path.setAttribute("d", "M 0 1 L 10 5 L 0 9 z");
  path.setAttribute("fill", "#64748b");
  marker.appendChild(path);
  defs.appendChild(marker);
  svg.appendChild(defs);

  GRAPH.edges.forEach(e => {{
    if (!visibleSet.has(e.source_id) || !visibleSet.has(e.target_id)) return;
    const a = pos[e.source_id], b = pos[e.target_id];
    const line = document.createElementNS("http://www.w3.org/2000/svg", "line");
    const isHi = selectedId && (e.source_id === selectedId || e.target_id === selectedId);
    line.setAttribute("x1", String(a.x + a.w));
    line.setAttribute("y1", String(a.y + a.h / 2));
    line.setAttribute("x2", String(b.x));
    line.setAttribute("y2", String(b.y + b.h / 2));
    line.setAttribute("stroke", isHi ? "#38bdf8" : "#475569");
    line.setAttribute("stroke-width", isHi ? "2.2" : "1.2");
    line.setAttribute("marker-end", "url(#arrow)");
    svg.appendChild(line);
  }});

  visible.forEach(n => {{
    const p = pos[n.id];
    const color = COLORS[n.disposition] || "#38bdf8";
    const g = document.createElementNS("http://www.w3.org/2000/svg", "g");
    g.setAttribute("class", "node-box" + (n.id === selectedId ? " selected" : ""));
    g.addEventListener("click", () => {{ selectedId = n.id; showInspector(n); render(); }});

    const rect = document.createElementNS("http://www.w3.org/2000/svg", "rect");
    rect.setAttribute("x", String(p.x));
    rect.setAttribute("y", String(p.y));
    rect.setAttribute("width", String(p.w));
    rect.setAttribute("height", String(p.h));
    rect.setAttribute("fill", "#0f172a");
    rect.setAttribute("stroke", color);
    g.appendChild(rect);

    const t1 = document.createElementNS("http://www.w3.org/2000/svg", "text");
    t1.setAttribute("x", String(p.x + 10));
    t1.setAttribute("y", String(p.y + 21));
    t1.setAttribute("fill", "#f8fafc");
    t1.setAttribute("font-size", "12");
    t1.setAttribute("font-weight", "600");
    t1.textContent = n.name.length > 26 ? n.name.slice(0, 25) + "…" : n.name;
    g.appendChild(t1);

    const t2 = document.createElementNS("http://www.w3.org/2000/svg", "text");
    t2.setAttribute("x", String(p.x + 10));
    t2.setAttribute("y", String(p.y + 39));
    t2.setAttribute("fill", color);
    t2.setAttribute("font-size", "11");
    t2.textContent = n.kind + " · score " + n.complexity_score;
    g.appendChild(t2);

    svg.appendChild(g);
  }});
}}

function showInspector(n) {{
  const el = document.getElementById("inspector");
  el.replaceChildren();
  const h2 = document.createElement("h2");
  h2.textContent = n.name;
  el.appendChild(h2);

  const badge = document.createElement("span");
  badge.className = "badge";
  badge.style.background = COLORS[n.disposition] || "#38bdf8";
  badge.style.color = "#0f172a";
  badge.textContent = n.disposition;
  el.appendChild(badge);

  [
    ["ID", n.id],
    ["Type", n.kind + " (" + n.source_object + ")"],
    ["Complexity", n.complexity_score + " / 100"],
    ["Target Capability", n.target_rc_capability],
    ["Rationale", n.rationale || " - "],
  ].forEach(([label, val]) => {{
    const row = document.createElement("div");
    row.className = "meta-row";
    const l = document.createElement("div");
    l.className = "meta-label";
    l.textContent = label;
    const v = document.createElement("div");
    v.textContent = String(val);
    row.appendChild(l);
    row.appendChild(v);
    el.appendChild(row);
  }});

  const edges = GRAPH.edges.filter(e => e.source_id === n.id || e.target_id === n.id);
  const depTitle = document.createElement("div");
  depTitle.className = "meta-label";
  depTitle.style.marginTop = "12px";
  depTitle.textContent = "Dependencies (" + edges.length + ")";
  el.appendChild(depTitle);

  const ul = document.createElement("ul");
  ul.className = "deps";
  edges.forEach(e => {{
    const li = document.createElement("li");
    li.textContent = e.source_id === n.id
      ? e.relation + " -> " + e.target_id
      : e.source_id + " -> " + e.relation;
    ul.appendChild(li);
  }});
  el.appendChild(ul);
}}

document.querySelectorAll(".pill").forEach(btn => {{
  btn.addEventListener("click", () => {{
    document.querySelectorAll(".pill").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    activeDisp = btn.dataset.disp;
    render();
  }});
}});
document.getElementById("search").addEventListener("input", e => {{
  searchQuery = e.target.value;
  render();
}});
render();
</script>
</body>
</html>
"""
