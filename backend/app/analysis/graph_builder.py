import networkx as nx
from app.models.code_relationship import CodeRelationship


def build_repository_graph_metrics(
    file_paths: list[str],
    relationships: list[CodeRelationship],
) -> tuple[dict, list[list[str]]]:
    """
    Constructs a NetworkX DiGraph for dependency & call analysis.
    Returns (metrics_dict, circular_dependencies).
    """
    G = nx.DiGraph()
    for fp in file_paths:
        G.add_node(fp, node_type="file")

    for rel in relationships:
        if rel.relationship_type == "imports" and rel.resolution_status == "resolved":
            G.add_edge(rel.source_entity, rel.target_entity, relationship="imports")

    cycles: list[list[str]] = []
    try:
        for idx, cycle in enumerate(nx.simple_cycles(G)):
            if idx >= 20:
                break
            cycles.append(cycle)
    except Exception:
        pass

    isolated = list(nx.isolates(G))
    in_degrees = sorted(G.in_degree(), key=lambda x: x[1], reverse=True)
    most_depended = [{"node": n, "in_degree": deg} for n, deg in in_degrees[:5] if deg > 0]

    metrics = {
        "total_nodes": G.number_of_nodes(),
        "total_edges": G.number_of_edges(),
        "isolated_nodes_count": len(isolated),
        "circular_dependencies_count": len(cycles),
        "most_connected_modules": most_depended,
    }
    return metrics, cycles
