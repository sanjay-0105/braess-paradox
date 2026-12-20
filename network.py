"""Braess paradox model: pure Python, no UI.

Nodes:  1 (origin) -> 4 (destination), via 2 (top) and 3 (bottom).

Edge costs (x = number of vehicles on the edge):
    1->2 and 3->4 : 10 x          (congestion-sensitive)
    2->4 and 1->3 : 50 + x        (long, barely congestion-sensitive)
    2->3 and 3->2 : 10 + x        (the new connector, usable in either direction)

Routes:
    A  1-2-4        upper
    B  1-3-4        lower
    C  1-2-3-4      connector, top -> bottom  (uses BOTH 10x roads)
    D  1-3-2-4      connector, bottom -> top  (uses BOTH 50+x roads: never worth it)

With 6 vehicles:
    without connector : 3 / 3            -> everyone 83 min
    with connector    : 2 (A) / 2 (B) / 2 (C) -> everyone 92 min   (unique equilibrium)
"""
from dataclasses import dataclass

EDGES = ("1-2", "2-4", "1-3", "3-4", "2-3", "3-2")

ROUTES = {
    "A": ["1-2", "2-4"],
    "B": ["1-3", "3-4"],
    "C": ["1-2", "2-3", "3-4"],
    "D": ["1-3", "3-2", "2-4"],
}


@dataclass
class Params:
    congested_slope: float = 10.0   # 1->2, 3->4 :  slope * x
    long_base: float = 50.0         # 2->4, 1->3 :  base + slope * x
    long_slope: float = 1.0
    conn_base: float = 10.0         # 2->3, 3->2 :  base + slope * x
    conn_slope: float = 1.0


def edge_cost(edge: str, n: int, p: Params) -> float:
    if edge in ("1-2", "3-4"):
        return p.congested_slope * n
    if edge in ("2-4", "1-3"):
        return p.long_base + p.long_slope * n
    if edge in ("2-3", "3-2"):
        return p.conn_base + p.conn_slope * n
    raise KeyError(edge)


def edge_flows(assign: dict) -> dict:
    flows = {e: 0 for e in EDGES}
    for r in assign.values():
        for e in ROUTES[r]:
            flows[e] += 1
    return flows


def route_cost(route: str, flows: dict, p: Params) -> float:
    return sum(edge_cost(e, flows[e], p) for e in ROUTES[route])


def route_times(assign: dict, p: Params, allowed: list) -> dict:
    """Current travel time of each route given the vehicles now on the network
    (an empty network gives 50 on both routes: 10*0 and 50+0)."""
    flows = edge_flows(assign)
    return {r: route_cost(r, flows, p) for r in allowed}


def driver_times(assign: dict, p: Params) -> dict:
    flows = edge_flows(assign)
    return {d: route_cost(r, flows, p) for d, r in assign.items()}


def switch_time(driver: int, new_route: str, assign: dict, p: Params) -> float:
    """Time driver would experience if they alone switched to new_route."""
    trial = dict(assign)
    trial[driver] = new_route
    return route_cost(new_route, edge_flows(trial), p)


def best_response(driver: int, assign: dict, p: Params, allowed: list):
    opts = {r: switch_time(driver, r, assign, p) for r in allowed}
    best = min(opts, key=lambda r: (opts[r], r != assign[driver]))
    return best, opts[best]


def regretful(assign: dict, p: Params, allowed: list, tol: float = 1e-9):
    """Drivers who would gain by switching: list of (driver, route, gain)."""
    cur = driver_times(assign, p)
    out = []
    for d in assign:
        r, t = best_response(d, assign, p, allowed)
        if t < cur[d] - tol:
            out.append((d, r, cur[d] - t))
    return sorted(out, key=lambda x: -x[2])


def is_equilibrium(assign, p, allowed) -> bool:
    return not regretful(assign, p, allowed)
