from typing import Any, Dict, List, Set

try:
    import networkx as nx
except ImportError:  # pragma: no cover - optional dependency
    class _Graph:
        def __init__(self):
            self.nodes = {}
            self._edges = {}

        def __contains__(self, node_id):
            return node_id in self.nodes

        def add_node(self, node_id, **attrs):
            self.nodes.setdefault(node_id, {}).update(attrs)
            self._edges.setdefault(node_id, set())

        def add_edge(self, left, right, **attrs):
            self.add_node(left)
            self.add_node(right)
            self._edges.setdefault(left, set()).add(right)
            self._edges.setdefault(right, set()).add(left)
            self.nodes[left].setdefault("edges", {})[right] = attrs
            self.nodes[right].setdefault("edges", {})[left] = attrs

        def neighbors(self, node_id):
            return list(self._edges.get(node_id, set()))

    nx = type("_NxShim", (), {"Graph": _Graph, "is_directed_acyclic_graph": lambda *args, **kwargs: True})()


def build_entity_graph(db_conn: Any) -> Any:
    """Extracts entity relationships and shared identifiers from DuckDB to build a NetworkX graph."""
    graph = nx.Graph()
    account_rows = db_conn.execute(
        "SELECT account_id, customer_id, device_fingerprint, ip_address FROM accounts"
    ).fetchall()
    for account_id, customer_id, device_fingerprint, ip_address in account_rows:
        graph.add_node(account_id, kind="account", customer_id=customer_id, device_fingerprint=device_fingerprint, ip_address=ip_address)

    txn_rows = db_conn.execute(
        "SELECT txn_id, account_id, counterparty_id, amount, timestamp, rail, direction, device_fingerprint FROM transactions"
    ).fetchall()
    for txn_id, account_id, counterparty_id, amount, timestamp, rail, direction, device_fingerprint in txn_rows:
        if account_id:
            graph.add_node(account_id, kind="account")
        if counterparty_id:
            graph.add_node(counterparty_id, kind="counterparty")
        if account_id and counterparty_id:
            graph.add_edge(account_id, counterparty_id, txn_id=txn_id, amount=float(amount), timestamp=str(timestamp), rail=rail, direction=direction, device_fingerprint=device_fingerprint)

    return graph


def extract_2_hop_context(graph: Any, subject_account_id: str) -> Dict[str, Any]:
    """Retrieves 2-hop connections around a subject account, flagging shared attributes and loops."""
    if graph is None:
        return {"connected_entities": [], "shared_identifiers": [], "circular_loops_detected": False}

    neighbors = list(graph.neighbors(subject_account_id)) if subject_account_id in graph else []
    two_hop: Set[str] = set()
    for neighbor in neighbors:
        two_hop.update(n for n in graph.neighbors(neighbor) if n != subject_account_id and n not in neighbors)

    connected = sorted(set(neighbors) | two_hop)
    shared_identifiers: List[dict] = []
    seen: Set[str] = set()

    for entity in connected:
        if entity not in graph.nodes:
            continue
        entity_data = graph.nodes[entity]
        for key in ("device_fingerprint", "ip_address"):
            value = entity_data.get(key)
            if not value:
                continue
            for other in connected:
                if other == entity or other not in graph.nodes:
                    continue
                other_data = graph.nodes[other]
                if other_data.get(key) == value and value not in seen:
                    shared_identifiers.append({"type": key.upper(), "entity": other})
                    seen.add(value)

    circular_loops_detected = False
    try:
        if nx is not None and hasattr(nx, "cycle_basis") and subject_account_id in graph:
            ego_nodes = [subject_account_id, *connected]
            subgraph = graph.subgraph(ego_nodes)
            cycles = nx.cycle_basis(subgraph)
            circular_loops_detected = any(subject_account_id in cycle for cycle in cycles)
    except Exception:
        circular_loops_detected = False

    return {
        "connected_entities": connected,
        "shared_identifiers": shared_identifiers,
        "circular_loops_detected": circular_loops_detected,
    }