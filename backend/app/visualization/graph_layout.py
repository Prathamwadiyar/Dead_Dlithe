from pathlib import Path
import math
import networkx as nx
from sqlalchemy.orm import Session

from app.models.code_relationship import CodeRelationship
from app.models.code_symbol import CodeSymbol
from app.models.repository_file import RepositoryFile


def _classify_zone(file_path: str) -> str:
    lp = file_path.lower()
    if any(k in lp for k in ("components/", "pages/", ".tsx", ".jsx", ".vue")):
        return "frontend"
    if any(k in lp for k in ("api/", "routes/", "routers/", "controllers/")):
        return "api"
    if any(k in lp for k in ("services/", "service.", "_service.")):
        return "service"
    if any(k in lp for k in ("models/", "schemas/", "database.py", "migrations/")):
        return "database"
    if any(k in lp for k in ("tests/", "test_", ".test.", ".spec.")):
        return "tests"
    return "core"


def build_spatial_graph(
    db: Session,
    repository_id: str,
    zone_filter: str | None = None,
    limit: int = 180,
) -> dict:
    """
    Computes a 3D neural-network-style force-directed layout using NetworkX
    based on actual Phase 4 import/call relationships and directory cohesion.
    """
    files = (
        db.query(RepositoryFile)
        .filter(
            RepositoryFile.repository_id == repository_id,
            RepositoryFile.is_binary == False,  # noqa: E712
        )
        .limit(limit)
        .all()
    )

    symbols_by_file: dict[str, int] = {}
    for sym in db.query(CodeSymbol).filter(CodeSymbol.repository_id == repository_id).all():
        symbols_by_file[sym.file_path] = symbols_by_file.get(sym.file_path, 0) + 1

    filtered_files: list[RepositoryFile] = []
    zones_set: set[str] = set()
    for f in files:
        z = _classify_zone(f.normalized_path)
        zones_set.add(z)
        if zone_filter and z != zone_filter:
            continue
        filtered_files.append(f)

    node_ids = {f.normalized_path for f in filtered_files}
    G = nx.Graph()
    for f in filtered_files:
        G.add_node(f.normalized_path)

    edges: list[dict] = []
    seen_edges: set[tuple[str, str]] = set()

    # 1. Actual Phase 4 import & call relationships
    rels = (
        db.query(CodeRelationship)
        .filter(
            CodeRelationship.repository_id == repository_id,
            CodeRelationship.resolution_status.in_(["resolved", "inferred"]),
        )
        .limit(600)
        .all()
    )
    for r in rels:
        src = r.evidence_file if r.relationship_type == "calls" else r.source_entity
        dst = r.target_entity
        if src in node_ids and dst in node_ids and src != dst:
            key = (min(src, dst), max(src, dst))
            if key not in seen_edges:
                seen_edges.add(key)
                G.add_edge(src, dst, weight=2.0)
                edges.append(
                    {
                        "source": src,
                        "target": dst,
                        "type": r.relationship_type,
                        "status": r.resolution_status,
                    }
                )

    # 2. Directory/module cohesion edges so related files cluster like a neural network
    dir_groups: dict[str, list[str]] = {}
    for f in filtered_files:
        parent = str(Path(f.normalized_path).parent)
        dir_groups.setdefault(parent, []).append(f.normalized_path)

    for parent, group_paths in dir_groups.items():
        if len(group_paths) > 1:
            hub = group_paths[0]
            for other in group_paths[1:12]:
                key = (min(hub, other), max(hub, other))
                if key not in seen_edges:
                    seen_edges.add(key)
                    G.add_edge(hub, other, weight=0.6)
                    edges.append(
                        {
                            "source": hub,
                            "target": other,
                            "type": "module_group",
                            "status": "structural",
                        }
                    )

    # Connect any remaining isolated nodes to a central hub so the neural web is cohesive
    isolated = [n for n in G.nodes if G.degree(n) == 0]
    if isolated and len(filtered_files) > 1:
        hub = max(G.nodes, key=lambda n: G.degree(n))
        for iso in isolated:
            if iso != hub:
                G.add_edge(hub, iso, weight=0.35)
                edges.append(
                    {
                        "source": hub,
                        "target": iso,
                        "type": "module_group",
                        "status": "structural",
                    }
                )

    # Compute 3D Galaxy / Solar-System spiral layout (true 3D depth, no flat wall)
    pos_3d: dict[str, tuple[float, float, float]] = {}
    if len(G.nodes) > 0:
        sorted_nodes = sorted(G.nodes, key=lambda n: G.degree(n), reverse=True)
        # Central sun/hub
        pos_3d[sorted_nodes[0]] = (0.0, 0.0, 0.0)
        arms = 4
        for idx, node_id in enumerate(sorted_nodes[1:], start=1):
            arm = idx % arms
            t = idx / max(1, len(sorted_nodes))
            radius = 4.5 + t * 22.0
            angle = arm * (2 * math.pi / arms) + t * 4.5 * math.pi
            x = math.cos(angle) * radius
            z = math.sin(angle) * radius
            y = math.sin(t * math.pi * 3.0 + arm) * 6.5
            pos_3d[node_id] = (x, y, z)

    nodes: list[dict] = []
    for rf in filtered_files:
        p = pos_3d.get(rf.normalized_path, (0.0, 0.0, 0.0))
        nodes.append(
            {
                "id": rf.normalized_path,
                "label": rf.file_name,
                "path": rf.normalized_path,
                "zone": _classify_zone(rf.normalized_path),
                "language": rf.language or "Unknown",
                "line_count": rf.line_count,
                "symbols_count": symbols_by_file.get(rf.normalized_path, 0),
                "degree": G.degree(rf.normalized_path) if rf.normalized_path in G else 0,
                "position": [round(float(p[0]), 2), round(float(p[1]), 2), round(float(p[2]), 2)],
            }
        )

    return {"nodes": nodes, "edges": edges, "zones": sorted(zones_set)}
