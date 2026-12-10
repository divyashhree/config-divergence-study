"""
ConfigDrift — Feature 3: Configuration Impact Graph

Constructs an auditable multi-layered relationship graph connecting configuration files,
configuration paths, Kubernetes resources, environment overlays, and maintenance commits.
"""

from typing import Any
import html
import pandas as pd


# Relationship edge types
EDGE_DIRECT_MATCH = "direct_path_match"
EDGE_RESOURCE_OVERLAP = "resource_overlap"
EDGE_FILE_OVERLAP = "manifest_file_overlap"
EDGE_OVERLAY_HIERARCHY = "overlay_contains_resource"
EDGE_TEMPORAL_ASSOCIATION = "temporal_window_association"
EDGE_INFERRED = "inferred_relationship"

# Node types and styling
NODE_DIVERGENCE = "divergence_signature"
NODE_CONFIG_PATH = "config_path"
NODE_RESOURCE = "kubernetes_resource"
NODE_FILE = "config_file"
NODE_ENVIRONMENT = "environment_overlay"
NODE_MAINTENANCE = "maintenance_commit"


def build_impact_graph(
    df_divergences: pd.DataFrame,
    df_maintenance: pd.DataFrame,
    df_linkage: pd.DataFrame | None = None,
    selected_divergence_id: str | None = None,
    max_nodes: int = 150,
) -> dict[str, Any]:
    """
    Construct a structured knowledge graph of configuration impact.
    Returns:
    - nodes: list of dicts with {id, label, type, category, properties, is_highlighted}
    - edges: list of dicts with {source, target, type, confidence, is_highlighted, label}
    - summary: counts of nodes by type and edges by type
    - selected_subgraph: if selected_divergence_id provided, lists directly connected node IDs
    """
    nodes: dict[str, dict[str, Any]] = {}
    edges: list[dict[str, Any]] = []

    if df_divergences.empty:
        return {"nodes": [], "edges": [], "summary": {}, "selected_subgraph": []}

    # If specific divergence selected, focus on its cluster
    target_divs = df_divergences
    selected_target = None
    if selected_divergence_id:
        match = df_divergences[df_divergences["divergence_id"] == selected_divergence_id]
        if not match.empty:
            selected_target = match.iloc[0]
            # Focus on matching signature or resource
            path = selected_target.get("config_path")
            res_kind = selected_target.get("resource_kind")
            res_name = selected_target.get("resource_name")
            target_divs = df_divergences[
                (df_divergences["config_path"] == path)
                | ((df_divergences["resource_kind"] == res_kind) & (df_divergences["resource_name"] == res_name))
            ]

    # Limit to unique signatures to avoid graph explosion
    subset_cols = [c for c in ["config_path", "env_pair", "resource_kind", "resource_name"] if c in target_divs.columns]
    if subset_cols:
        unique_divs = target_divs.drop_duplicates(subset_cols).head(max_nodes)
    else:
        unique_divs = target_divs.head(max_nodes)

    def _add_node(node_id: str, label: str, node_type: str, category: str = "", props: dict | None = None):
        if node_id not in nodes:
            nodes[node_id] = {
                "id": node_id,
                "label": label,
                "type": node_type,
                "category": category,
                "properties": props or {},
                "is_highlighted": False,
            }

    def _add_edge(src: str, dst: str, edge_type: str, confidence: str = "high", label: str = ""):
        edges.append({
            "source": src,
            "target": dst,
            "type": edge_type,
            "confidence": confidence,
            "is_highlighted": False,
            "label": label or edge_type.replace("_", " "),
        })

    # Build nodes and edges from divergences
    for _, div in unique_divs.iterrows():
        div_id = str(div.get("divergence_id", ""))
        path = str(div.get("config_path", ""))
        env_pair = str(div.get("env_pair", ""))
        env_a = str(div.get("env_a", ""))
        env_b = str(div.get("env_b", ""))
        cat = str(div.get("category", "unknown"))
        res_kind = str(div.get("resource_kind", ""))
        res_name = str(div.get("resource_name", ""))
        src_a = str(div.get("source_file_a", ""))
        src_b = str(div.get("source_file_b", ""))

        # 1. Divergence Node
        div_node_id = f"div:{div_id[:8]}"
        _add_node(div_node_id, f"Drift: {path}", NODE_DIVERGENCE, category=cat, props={"divergence_id": div_id, "category": cat, "env_pair": env_pair})

        # 2. Config Path Node
        path_node_id = f"path:{path}"
        _add_node(path_node_id, path, NODE_CONFIG_PATH, category=cat)
        _add_edge(div_node_id, path_node_id, EDGE_DIRECT_MATCH, confidence="verified", label="affects path")

        # 3. Resource Node
        if res_kind and res_name:
            res_node_id = f"res:{res_kind}/{res_name}"
            _add_node(res_node_id, f"{res_kind}/{res_name}", NODE_RESOURCE, props={"kind": res_kind, "name": res_name})
            _add_edge(path_node_id, res_node_id, EDGE_RESOURCE_OVERLAP, confidence="high", label="belongs to")

        # 4. Environments
        if env_a:
            env_a_id = f"env:{env_a}"
            _add_node(env_a_id, f"Env: {env_a}", NODE_ENVIRONMENT)
            _add_edge(div_node_id, env_a_id, EDGE_OVERLAY_HIERARCHY, confidence="verified", label="spans")
        if env_b:
            env_b_id = f"env:{env_b}"
            _add_node(env_b_id, f"Env: {env_b}", NODE_ENVIRONMENT)
            _add_edge(div_node_id, env_b_id, EDGE_OVERLAY_HIERARCHY, confidence="verified", label="spans")

        # 5. Config Manifest Files
        for src_f in (src_a, src_b):
            if src_f and src_f not in ("nan", "None", ""):
                file_node_id = f"file:{src_f}"
                _add_node(file_node_id, src_f.split("/")[-1], NODE_FILE, props={"full_path": src_f})
                _add_edge(div_node_id, file_node_id, EDGE_FILE_OVERLAP, confidence="verified", label="defined in")

    # Connect Maintenance Commits via Linkage if available
    if df_linkage is not None and not df_linkage.empty:
        active_div_ids = {d.get("properties", {}).get("divergence_id") for d in nodes.values() if d["type"] == NODE_DIVERGENCE}
        matched_linkage = df_linkage[
            (df_linkage["divergence_id"].isin(active_div_ids))
            & (df_linkage["linked_event_count"] > 0)
        ]

        for _, link in matched_linkage.head(50).iterrows():
            d_id = str(link.get("divergence_id", ""))
            d_node_id = f"div:{d_id[:8]}"
            conf = str(link.get("linkage_confidence", "none"))
            ev_ids = str(link.get("linked_event_ids", "")).split("|")
            for ev_id in ev_ids:
                if not ev_id or ev_id == "nan":
                    continue
                m_node_id = f"maint:{ev_id[:16]}"
                _add_node(m_node_id, f"Commit: {ev_id.split(':')[-1][:7]}", NODE_MAINTENANCE, props={"event_id": ev_id})

                edge_type = EDGE_DIRECT_MATCH if conf == "high" else (EDGE_FILE_OVERLAP if conf == "medium" else EDGE_TEMPORAL_ASSOCIATION)
                _add_edge(d_node_id, m_node_id, edge_type, confidence=conf, label=f"linked ({conf})")

    # Highlighting subgraph if selected
    selected_subgraph = set()
    if selected_target is not None:
        sel_id = f"div:{str(selected_target.get('divergence_id'))[:8]}"
        if sel_id in nodes:
            nodes[sel_id]["is_highlighted"] = True
            selected_subgraph.add(sel_id)

            for e in edges:
                if e["source"] == sel_id:
                    e["is_highlighted"] = True
                    selected_subgraph.add(e["target"])
                    if e["target"] in nodes:
                        nodes[e["target"]]["is_highlighted"] = True
                elif e["target"] == sel_id:
                    e["is_highlighted"] = True
                    selected_subgraph.add(e["source"])
                    if e["source"] in nodes:
                        nodes[e["source"]]["is_highlighted"] = True

    # Summaries
    type_counts = {}
    for n in nodes.values():
        t = n["type"]
        type_counts[t] = type_counts.get(t, 0) + 1

    edge_type_counts = {}
    for e in edges:
        et = e["type"]
        edge_type_counts[et] = edge_type_counts.get(et, 0) + 1

    return {
        "nodes": list(nodes.values()),
        "edges": edges,
        "selected_subgraph": list(selected_subgraph),
        "summary": {
            "total_nodes": len(nodes),
            "total_edges": len(edges),
            "nodes_by_type": type_counts,
            "edges_by_type": edge_type_counts,
        },
    }


def generate_svg_impact_graph(graph_data: dict[str, Any], width: int = 900, height: int = 550) -> str:
    """
    Generate a standalone, clean, responsive SVG visualization for the impact graph.
    Renders distinct node shapes/colors and edge styles with tooltips.
    """
    nodes = graph_data.get("nodes", [])
    edges = graph_data.get("edges", [])

    if not nodes:
        return f'<svg width="{width}" height="{height}"><text x="50" y="50" fill="#888">No graph data available</text></svg>'

    # Color palette
    colors = {
        NODE_DIVERGENCE: "#EF5350",     # Red
        NODE_CONFIG_PATH: "#FFA726",     # Orange
        NODE_RESOURCE: "#42A5F5",        # Blue
        NODE_FILE: "#AB47BC",            # Purple
        NODE_ENVIRONMENT: "#26A69A",     # Teal
        NODE_MAINTENANCE: "#66BB6A",     # Green
    }

    # Group nodes by type for columnar/concentric layout
    type_order = [NODE_ENVIRONMENT, NODE_FILE, NODE_DIVERGENCE, NODE_CONFIG_PATH, NODE_RESOURCE, NODE_MAINTENANCE]
    columns: dict[str, list[dict]] = {t: [] for t in type_order}
    for n in nodes:
        t = n.get("type", NODE_CONFIG_PATH)
        if t in columns:
            columns[t].append(n)
        else:
            columns[NODE_CONFIG_PATH].append(n)

    # Compute (x, y) coordinates with dynamic height so dense columns stay readable
    max_col_nodes = max((len(v) for v in columns.values()), default=1)
    effective_height = max(height, max_col_nodes * 32 + 90)

    col_x_offsets = {
        NODE_ENVIRONMENT: 90,
        NODE_FILE: 235,
        NODE_DIVERGENCE: 395,
        NODE_CONFIG_PATH: 555,
        NODE_RESOURCE: 710,
        NODE_MAINTENANCE: 840,
    }

    pos: dict[str, tuple[float, float]] = {}
    for t, col_nodes in columns.items():
        x = col_x_offsets.get(t, 450)
        n_count = len(col_nodes)
        y_step = (effective_height - 90) / max(n_count, 1)
        for i, node in enumerate(col_nodes):
            y = 55 + i * y_step + (y_step / 2 if n_count == 1 else 0)
            pos[node["id"]] = (x, min(y, effective_height - 30))

    # Build SVG
    svg_lines = [
        f'<svg width="100%" height="{effective_height}" viewBox="0 0 {width} {effective_height}" xmlns="http://www.w3.org/2000/svg" style="background:#0f172a; border-radius:10px; font-family: Inter, -apple-system, BlinkMacSystemFont, Segoe UI, Roboto, Helvetica, Arial, sans-serif;">',
        '<defs>',
        '  <marker id="arrow" viewBox="0 0 10 10" refX="16" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">',
        '    <path d="M 0 0 L 10 5 L 0 10 z" fill="#64748b" />',
        '  </marker>',
        '  <marker id="arrow-high" viewBox="0 0 10 10" refX="16" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">',
        '    <path d="M 0 0 L 10 5 L 0 10 z" fill="#FFD54F" />',
        '  </marker>',
        '</defs>',
    ]

    # Draw column guide labels
    for t, x in col_x_offsets.items():
        title = html.escape(t.replace("_", " ").title().replace("Kubernetes", "K8s"))
        svg_lines.append(f'<text x="{x}" y="25" fill="#94a3b8" font-size="11" font-weight="bold" text-anchor="middle">{title}</text>')

    # Draw edges
    for e in edges:
        src = e["source"]
        dst = e["target"]
        if src in pos and dst in pos:
            x1, y1 = pos[src]
            x2, y2 = pos[dst]
            is_hl = e.get("is_highlighted", False)
            color = "#FFD54F" if is_hl else ("#475569" if e.get("type") == EDGE_TEMPORAL_ASSOCIATION else "#64748b")
            width_val = "2.5" if is_hl else "1.1"
            stroke_dash = 'stroke-dasharray="4,4"' if e.get("type") in (EDGE_TEMPORAL_ASSOCIATION, EDGE_INFERRED) else ""
            marker = 'marker-end="url(#arrow-high)"' if is_hl else 'marker-end="url(#arrow)"'
            tooltip = html.escape(f'{e.get("label", "")} ({e.get("type")})')
            svg_lines.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-opacity="0.75" stroke-width="{width_val}" {stroke_dash} {marker}><title>{tooltip}</title></line>')

    # Draw nodes
    for n in nodes:
        nid = n["id"]
        if nid not in pos:
            continue
        x, y = pos[nid]
        t = n.get("type", NODE_CONFIG_PATH)
        fill = colors.get(t, "#888")
        is_hl = n.get("is_highlighted", False)
        stroke = "#FFD54F" if is_hl else "#f8fafc"
        stroke_width = "3" if is_hl else "1.2"
        radius = 9 if is_hl else 6
        raw_label = str(n.get("label", nid))
        short_label = raw_label[:16] + "…" if len(raw_label) > 18 else raw_label
        label = html.escape(short_label)

        tip = html.escape(f"{raw_label} | Type: {t}")
        svg_lines.append(f'<g transform="translate({x},{y})">')
        svg_lines.append(f'  <circle r="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="{stroke_width}"><title>{tip}</title></circle>')
        text_anchor = "end" if x > width - 120 else ("start" if x < 120 else "middle")
        dy = -10 if text_anchor == "middle" else 3
        dx = -12 if text_anchor == "end" else (12 if text_anchor == "start" else 0)
        svg_lines.append(f'  <text x="{dx}" y="{dy}" fill="{stroke}" font-size="9.5" text-anchor="{text_anchor}">{label}</text>')
        svg_lines.append('</g>')

    svg_lines.append('</svg>')
    return "\n".join(svg_lines)
