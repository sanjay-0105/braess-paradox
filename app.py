import random

import plotly.graph_objects as go
import streamlit as st

from network import (ROUTES, Params, best_response, driver_times, edge_cost,
                     edge_flows, regretful, route_times)

st.set_page_config(page_title="Braess's Paradox", page_icon="🚗", layout="wide",
                   initial_sidebar_state="collapsed")

NODE_POS = {1: (0, 0), 2: (1, 1), 3: (1, -1), 4: (2, 0)}
EDGE_PTS = {  # connector drawn as two parallel one-way lanes
    "1-2": (NODE_POS[1], NODE_POS[2]), "2-4": (NODE_POS[2], NODE_POS[4]),
    "1-3": (NODE_POS[1], NODE_POS[3]), "3-4": (NODE_POS[3], NODE_POS[4]),
    "2-3": ((0.9, 1), (0.9, -1)), "3-2": ((1.1, -1), (1.1, 1)),
}
ROUTE_COLOR = {"A": "#2a78c2", "B": "#e07b00", "C": "#c0392b", "D": "#8e44ad"}
ROUTE_DOT = {"A": "blue", "B": "orange", "C": "red", "D": "violet"}
WAIT_COLOR = "#95a5a6"
TINY = {"A": "A · 1→2→4", "B": "B · 1→3→4", "C": "C · 1→2→3→4 ↓", "D": "D · 1→3→2→4 ↑"}
BTN = {"A": "A", "B": "B", "C": "C ↓", "D": "D ↑"}


# ----------------------------------------------------------------- state
def init_state(n: int):
    st.session_state.n = n
    st.session_state.phase = 1                       # 1 = two roads, 2 = connector built
    st.session_state.assign = {d: None for d in range(1, n + 1)}   # nobody on the road yet
    st.session_state.before = None                   # average time before the new road


with st.sidebar:
    st.header("Setup")
    n_veh = st.number_input("Number of vehicles", 2, 20, 6, step=2,
                            help="The 83 → 92 numbers hold for 6 vehicles.")
    st.caption("Edge costs in minutes (x = vehicles on that road)")
    c_slope = st.number_input("Roads 1→2, 3→4:  slope × x", 0.0, 50.0, 10.0, step=1.0)
    l_base = st.number_input("Roads 2→4, 1→3:  base + x", 0.0, 300.0, 50.0, step=1.0)
    k_base = st.number_input("Connector (either way):  base + x", 0.0, 100.0, 10.0, step=1.0)
    if st.button("🔄 Restart demo", width="stretch"):
        init_state(n_veh)
        st.rerun()

P = Params(congested_slope=c_slope, long_base=l_base, conn_base=k_base)

if "n" not in st.session_state or st.session_state.n != n_veh:
    init_state(n_veh)

N = st.session_state.n
phase = st.session_state.phase
ALLOWED = ["A", "B"] if phase == 1 else ["A", "B", "C", "D"]
DRIVERS = list(range(1, N + 1))


# ------------------------------------------------------------- callbacks
def set_route(d, r):
    st.session_state.assign[d] = r


def cb_random():
    for d in DRIVERS:
        if st.session_state.assign[d] is None:
            st.session_state.assign[d] = random.choice(ALLOWED)


def cb_settle():
    a = {d: r for d, r in st.session_state.assign.items() if r}
    for _ in range(200):
        reg = regretful(a, P, ALLOWED)
        if not reg:
            break
        d, r, _ = reg[0]
        a[d] = r
    st.session_state.assign.update(a)


def cb_build():
    t = driver_times({d: r for d, r in st.session_state.assign.items() if r}, P)
    st.session_state.before = sum(t.values()) / len(t)
    st.session_state.phase = 2


def cb_reset():
    init_state(N)


def cb_close():
    st.session_state.phase = 1
    st.session_state.before = None
    a = st.session_state.assign
    for d in DRIVERS:
        if a[d] in ("C", "D"):
            a[d] = best_response(d, {k: v for k, v in a.items() if v}, P, ["A", "B"])[0]


# ---------------------------------------------------------------- figure
def build_figure(assign: dict) -> go.Figure:
    placed = {d: r for d, r in assign.items() if r}
    waiting = [d for d, r in assign.items() if not r]
    flows = edge_flows(placed)
    fig = go.Figure()
    shown = [e for e in EDGE_PTS if phase == 2 or e not in ("2-3", "3-2")]

    for e in shown:
        (x0, y0), (x1, y1) = EDGE_PTS[e]
        f = flows[e]
        cost = edge_cost(e, f, P)
        col = {"2-3": ROUTE_COLOR["C"], "3-2": ROUTE_COLOR["D"]}.get(e, "#7f8c8d")
        fig.add_trace(go.Scatter(
            x=[x0, x1], y=[y0, y1], mode="lines", hoverinfo="skip", showlegend=False,
            line=dict(color=col, width=5 + 2 * f, dash="dot" if e in ("2-3", "3-2") else "solid"),
            opacity=0.3 if f == 0 else 0.8))
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        ox, oy = {"1-2": (-0.17, 0.12), "2-4": (0.17, 0.12), "1-3": (-0.17, -0.12),
                  "3-4": (0.17, -0.12), "2-3": (-0.3, 0), "3-2": (0.3, 0)}[e]
        formula = {"1-2": f"{P.congested_slope:g}x", "3-4": f"{P.congested_slope:g}x",
                   "2-4": f"{P.long_base:g}+x", "1-3": f"{P.long_base:g}+x",
                   "2-3": f"{P.conn_base:g}+x ↓", "3-2": f"{P.conn_base:g}+x ↑"}[e]
        fig.add_annotation(x=mx + ox, y=my + oy, showarrow=False, align="center",
                           text=f"<b>{cost:g} min</b><br><span style='font-size:11px'>{formula} · x={f}</span>",
                           bgcolor="rgba(255,255,255,.88)", bordercolor="#bbb", borderpad=3)

    for e in shown:                      # vehicles on the road
        (x0, y0), (x1, y1) = EDGE_PTS[e]
        on_edge = [d for d, r in placed.items() if e in ROUTES[r]]
        m = len(on_edge)
        for i, d in enumerate(on_edge):
            t = (i + 1) / (m + 1)
            fig.add_trace(go.Scatter(
                x=[x0 + (x1 - x0) * t], y=[y0 + (y1 - y0) * t], mode="markers+text",
                text=[str(d)], textfont=dict(color="white", size=12),
                marker=dict(size=26, color=ROUTE_COLOR[placed[d]], line=dict(color="white", width=2)),
                hovertext=f"Driver {d}: {TINY[placed[d]]}", hoverinfo="text", showlegend=False))

    for i, d in enumerate(waiting):      # vehicles still waiting at the start node
        y = (len(waiting) - 1) / 2 * 0.3 - i * 0.3
        fig.add_trace(go.Scatter(
            x=[-0.5], y=[y], mode="markers+text", text=[str(d)],
            textfont=dict(color="white", size=12),
            marker=dict(size=26, color=WAIT_COLOR, line=dict(color="white", width=2)),
            hovertext=f"Driver {d}: has not chosen yet", hoverinfo="text", showlegend=False))
    if waiting:
        fig.add_annotation(x=-0.5, y=(len(waiting) - 1) / 2 * 0.3 + 0.3, text="waiting",
                           showarrow=False, font=dict(color="#7f8c8d", size=12))

    for k, (x, y) in NODE_POS.items():
        label = {1: "1<br>Start", 4: "4<br>Destination"}.get(k, str(k))
        fig.add_trace(go.Scatter(
            x=[x], y=[y], mode="markers+text", text=[label], textposition="middle center",
            marker=dict(size=52, color="#2c3e50", line=dict(color="white", width=3)),
            textfont=dict(color="white", size=11), hoverinfo="skip", showlegend=False))

    fig.update_layout(height=520, margin=dict(l=10, r=10, t=10, b=10),
                      xaxis=dict(visible=False, range=[-0.8, 2.5]),
                      yaxis=dict(visible=False, range=[-1.45, 1.45]),
                      plot_bgcolor="rgba(0,0,0,0)")
    return fig


# ------------------------------------------------------------------- page
assign = st.session_state.assign
placed = {d: r for d, r in assign.items() if r}
all_placed = len(placed) == N
times = driver_times(placed, P)
reg = regretful(placed, P, ALLOWED) if all_placed else []
at_eq = all_placed and not reg
avg = sum(times.values()) / len(times) if times else 0

if phase == 1 and not all_placed:
    cur, msg = 1, "Each driver chooses a road to get from **1** to **4**."
elif phase == 1 and not at_eq:
    cur, msg = 2, "Some drivers can do better by switching. Who wants to change?"
elif phase == 1:
    cur, msg = 3, ("Equilibrium! Nobody wants to change. "
                   "👉 *Would one more road help everybody?*")
elif not at_eq:
    cur, msg = 4, "The new road is open. Who wants to switch now?"
else:
    cur, msg = 4, "Equilibrium again — look at the travel times."

STEPS = ["① Choose routes", "② Switch to equilibrium", "③ Build the new road", "④ Switch again"]
st.markdown("### 🚗 Braess's Paradox")
st.markdown(" &nbsp;→&nbsp; ".join(f"**:red[{s}]**" if i + 1 == cur else f":gray[{s}]"
                                  for i, s in enumerate(STEPS)))
st.info(msg)

left, right = st.columns([5, 5], gap="medium")

with left:
    st.plotly_chart(build_figure(assign), width="stretch", key="net")

with right:
    # ---------------- dashboard
    rt = route_times(placed, P, ALLOWED)
    cols = st.columns(len(ALLOWED))
    for c, r in zip(cols, ALLOWED):
        k = sum(1 for v in placed.values() if v == r)
        c.metric(f"{BTN[r]} ({k} 🚗)", f"{rt[r]:g} min",
                 help=f"Route {TINY[r]}: its travel time with the vehicles on the "
                      "network right now. A driver who joins adds one more vehicle "
                      "to each road they use.")
    if placed:
        st.markdown(f"**Average trip: {avg:.1f} min** &nbsp;|&nbsp; slowest: "
                    f"{max(times.values()):g} min")

    # ---------------- drivers panel
    st.markdown("##### Drivers — tap a road to choose or switch")
    st.caption("  ".join(f":{ROUTE_DOT[r]}[●] {TINY[r]}" for r in ALLOWED))
    for d in DRIVERS:
        c = st.columns([1.1] + [1] * len(ALLOWED) + [2.6])
        c[0].markdown(f"**🚗 {d}**")
        for j, r in enumerate(ALLOWED):
            c[1 + j].button(BTN[r], key=f"b_{d}_{r}", on_click=set_route, args=(d, r),
                            type="primary" if assign[d] == r else "secondary",
                            width="stretch")
        if not assign[d]:
            c[-1].caption("⏳ waiting to choose")
        else:
            note = f"**{times[d]:g} min**"
            if all_placed:
                r, t = best_response(d, placed, P, ALLOWED)
                note += f" · 😕 {BTN[r]} → {t:g}" if t < times[d] - 1e-9 else " · 😌"
            c[-1].markdown(note)

    # ---------------- state-dependent actions
    if not all_placed:
        st.button("🎲 Let remaining drivers choose randomly", on_click=cb_random,
                  width="stretch")
    elif reg:
        st.markdown("##### Switch requests")
        for d, r, g in reg:
            st.button(f"✋ Driver {d} wants to switch to {BTN[r]}  (saves {g:g} min)",
                      key=f"sw_{d}", on_click=set_route, args=(d, r), width="stretch")
        st.button("⏩ Let everyone settle automatically", on_click=cb_settle,
                  width="stretch")
    else:
        st.success(f"✅ **Equilibrium** — nobody can improve. "
                   f"Everyone: {min(times.values()):g} min.")
        if phase == 1:
            st.button("🛣️ Build one more road (2↔3 connector)", on_click=cb_build,
                      type="primary", width="stretch")

    if phase == 2:
        if st.session_state.before is not None and at_eq:
            diff = avg - st.session_state.before
            st.metric("Average trip vs. before the new road", f"{avg:.1f} min",
                      delta=f"{diff:+.1f} min", delta_color="inverse")
            if diff > 0:
                st.error(f"🤯 **Braess's paradox:** adding a road made every driver "
                         f"**{diff:g} min slower**.")
        st.button("🚧 Close the new road again", on_click=cb_close, width="stretch")

    st.divider()
    st.button("🔁 Start over with a new set of drivers", on_click=cb_reset,
              type="primary" if (phase == 2 and at_eq) else "secondary",
              width="stretch",
              help="Removes all vehicles and returns to the original two-road network.")
