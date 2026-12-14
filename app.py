"""
Disaster Rescue Coordination System
------------------------------------
A Streamlit dashboard demonstrating Queue, Min-Heap, Linked List, Graph +
Dijkstra, binary-tree traversals, stack-based DFS, Merge Sort, Quick Sort,
Linear Search, Binary Search and Knapsack optimization in a rescue workflow.

Run with:  streamlit run app.py
"""

import streamlit as st
import pandas as pd
import db

from structures import (
    RescueRequest, RescueTeam,
    RescueQueue, RescueMinHeap, RescueHistoryLinkedList, RescueRequestBST,
    RescueBinaryTree, RescueGraph,
    merge_sort, quick_sort, linear_search_by_id, binary_search_by_id,
    knapsack_optimize, fractional_knapsack,
    evaluate_expression,
    SEVERITY_LEVELS, DISASTER_TYPES, RESOURCE_REQUIREMENTS,
    new_id, now_str,
)

st.set_page_config(
    page_title="Disaster Rescue Coordination System",
    page_icon="🚨",
    layout="wide",
)

# ---------------------------------------------------------------------------
# Session-state initialisation with sample data
# ---------------------------------------------------------------------------

def build_sample_graph() -> RescueGraph:
    g = RescueGraph()
    g.add_node("Command Base", "Base")
    g.add_node("Zone A - Riverside", "Disaster Zone")
    g.add_node("Zone B - Hillside", "Disaster Zone")
    g.add_node("Zone C - Downtown", "Disaster Zone")
    g.add_node("Zone D - Coastal", "Disaster Zone")
    g.add_node("Shelter 1", "Shelter")
    g.add_node("Shelter 2", "Shelter")
    g.add_node("Hospital 1", "Hospital")
    g.add_node("Hospital 2", "Hospital")

    edges = [
        ("Command Base", "Zone A - Riverside", 8),
        ("Command Base", "Zone C - Downtown", 5),
        ("Command Base", "Hospital 1", 6),
        ("Zone A - Riverside", "Shelter 1", 4),
        ("Zone A - Riverside", "Zone B - Hillside", 7),
        ("Zone B - Hillside", "Shelter 1", 6),
        ("Zone B - Hillside", "Hospital 2", 9),
        ("Zone C - Downtown", "Shelter 2", 3),
        ("Zone C - Downtown", "Hospital 1", 4),
        ("Zone C - Downtown", "Zone D - Coastal", 10),
        ("Zone D - Coastal", "Shelter 2", 5),
        ("Zone D - Coastal", "Hospital 2", 7),
        ("Shelter 1", "Hospital 1", 5),
        ("Shelter 2", "Hospital 2", 4),
        ("Hospital 1", "Hospital 2", 8),
    ]
    for a, b, w in edges:
        g.add_edge(a, b, w)

    return g


def build_sample_binary_tree() -> RescueBinaryTree:
    tree = RescueBinaryTree()
    for unit in [
        "Rescue Command",
        "Field Operations",
        "Logistics",
        "Medical Team",
        "Fire and Rescue",
        "Supply Unit",
        "Shelter Coordination",
    ]:
        tree.insert_level_order(unit)
    return tree


def init_state():
    if st.session_state.get("database_loaded"):
        return

    db.init_db()
    st.session_state.graph = build_sample_graph()   # network layout is static/code-defined

    st.session_state.queue = RescueQueue()
    st.session_state.heap = RescueMinHeap()
    st.session_state.history = RescueHistoryLinkedList()
    st.session_state.all_requests = {}
    loaded_requests = db.load_requests()
    for request in loaded_requests:
        st.session_state.all_requests[request.req_id] = request
        if request.status == "Pending":
            st.session_state.queue.enqueue(request)
            st.session_state.heap.push(request)

    completed_requests = sorted(
        (request for request in loaded_requests if request.status == "Completed"),
        key=lambda request: (
            request.history_seq is None,
            request.history_seq if request.history_seq is not None else 0,
            request.completed_at or "",
            request.req_id,
        ),
    )
    for request in completed_requests:
        st.session_state.history.append(request)

    st.session_state.teams = db.load_teams()
    if not st.session_state.teams:
        sample_teams = [
            ("Alpha Medical", "Medical"),
            ("Bravo Fire", "Fire"),
            ("Charlie Water", "Water"),
            ("Delta General", "General"),
        ]
        for name, team_type in sample_teams:
            team = RescueTeam(team_id=new_id("TEAM"), name=name, team_type=team_type)
            st.session_state.teams.append(team)
            db.save_team(team)

    default_resources = {
        "Ambulance": {"total": 6, "available": 6},
        "Boat": {"total": 4, "available": 4},
        "Medical Kit": {"total": 10, "available": 10},
    }
    st.session_state.resources = db.load_resources() or {}
    for resource_name, pool in default_resources.items():
        if resource_name not in st.session_state.resources:
            st.session_state.resources[resource_name] = pool
            db.save_resource(resource_name, pool["total"], pool["available"])

    st.session_state.database_loaded = True
    st.session_state.initialized = True


init_state()

# ---------------------------------------------------------------------------
# Helper functions shared across pages
# ---------------------------------------------------------------------------

def available_teams():
    return [t for t in st.session_state.teams if t.status == "Available"]


def find_team(team_id):
    for t in st.session_state.teams:
        if t.team_id == team_id:
            return t
    return None


def consume_resources(disaster_type):
    """Try to consume the resources a disaster type needs. Returns the list
    actually consumed (some may be skipped if unavailable)."""
    needed = RESOURCE_REQUIREMENTS.get(disaster_type, ["Medical Kit"])
    used = []
    for r in needed:
        pool = st.session_state.resources.get(r)
        if pool and pool["available"] > 0:
            pool["available"] -= 1
            used.append(r)
            db.save_resource(r, pool["total"], pool["available"])
    return used


def release_resources(resource_list):
    for r in resource_list:
        pool = st.session_state.resources.get(r)
        if pool:
            pool["available"] = min(pool["total"], pool["available"] + 1)
            db.save_resource(r, pool["total"], pool["available"])


def severity_badge(sev):
    colors = {"Critical": "🔴", "High": "🟠", "Medium": "🟡", "Low": "🟢"}
    return f"{colors.get(sev,'⚪')} {sev}"


def dispatch_request(request: RescueRequest, team: RescueTeam, progress_callback=None):
    if progress_callback:
        progress_callback(0.1, "Allocating required resources...")
    used = consume_resources(request.disaster_type)
    if progress_callback:
        progress_callback(0.4, "Resources allocated.")
    request.status = "Dispatched"
    request.assigned_team = team.name
    request.dispatched_at = now_str()
    request.resources_used = used
    team.status = "Deployed"
    team.assigned_request = request.req_id
    if progress_callback:
        progress_callback(0.7, "Saving request and team status...")
    db.save_request(request)
    db.save_team(team)
    if progress_callback:
        progress_callback(1, "Dispatch complete.")


def complete_request(request: RescueRequest, progress_callback=None):
    request.status = "Completed"
    request.completed_at = now_str()
    try:
        t0 = pd.to_datetime(request.created_at)
        t1 = pd.to_datetime(request.completed_at)
        request.response_time_min = round((t1 - t0).total_seconds() / 60.0, 1)
    except Exception:
        request.response_time_min = None
    if progress_callback:
        progress_callback(0.35, "Recording completion details...")

    team = None
    for t in st.session_state.teams:
        if t.assigned_request == request.req_id:
            team = t
            break
    if team:
        release_resources(request.resources_used or [])
        team.status = "Available"
        team.assigned_request = None
    if progress_callback:
        progress_callback(0.7, "Releasing resources and team...")

    request.history_seq = db.next_history_seq()
    st.session_state.history.append(request)
    db.save_request(request)
    if team:
        db.save_team(team)
    if progress_callback:
        progress_callback(1, "Rescue marked complete.")


def refresh_operational_state():
    """Reload request and team status so this session sees other users' updates."""
    loaded_requests = db.load_requests()
    st.session_state.all_requests = {request.req_id: request for request in loaded_requests}
    st.session_state.queue = RescueQueue()
    st.session_state.heap = RescueMinHeap()
    st.session_state.history = RescueHistoryLinkedList()

    for request in loaded_requests:
        if request.status == "Pending":
            st.session_state.queue.enqueue(request)
            st.session_state.heap.push(request)

    completed_requests = sorted(
        (request for request in loaded_requests if request.status == "Completed"),
        key=lambda request: (
            request.history_seq is None,
            request.history_seq if request.history_seq is not None else 0,
            request.completed_at or "",
            request.req_id,
        ),
    )
    for request in completed_requests:
        st.session_state.history.append(request)

    st.session_state.teams = db.load_teams()
    resources = db.load_resources()
    if resources is not None:
        st.session_state.resources = resources


@st.fragment(run_every=5)
def render_process_requests_page():
    refresh_operational_state()
    st.title("🚦 Process Rescue Requests")

    all_requests = list(st.session_state.all_requests.values())
    pending = [request for request in all_requests if request.status == "Pending"]
    in_progress = [request for request in all_requests if request.status == "Dispatched"]
    completed = st.session_state.history.to_list()

    metrics = st.columns(3)
    metrics[0].metric("Pending", len(pending))
    metrics[1].metric("In progress", len(in_progress))
    metrics[2].metric("Completed", len(completed))
    st.caption("Request statuses refresh automatically every 5 seconds.")

    status_history = st.session_state.setdefault("request_status_history", [])
    update_number = st.session_state.get("request_status_update", 0) + 1
    st.session_state.request_status_update = update_number
    status_history.append({
        "Update": update_number,
        "Pending": len(pending),
        "In progress": len(in_progress),
        "Completed": len(completed),
    })
    del status_history[:-20]
    st.subheader("Live request processing")
    st.line_chart(
        pd.DataFrame(status_history).set_index("Update"),
        y=["Pending", "In progress", "Completed"],
        height=260,
    )
    st.caption("Trend over the latest 20 updates.")

    tab_fifo, tab_priority = st.tabs(["📥 Arrival Queue (FIFO)", "⛑️ Priority Dispatch (Min-Heap)"])

    with tab_fifo:
        st.caption("Requests in the exact order they were registered (front of queue = next arrival to review).")
        q_list = [request for request in st.session_state.queue.to_list() if request.status == "Pending"]
        if q_list:
            df = pd.DataFrame([{
                "Position": i + 1, "ID": request.req_id, "Name": request.name,
                "Severity": request.severity, "Location": request.location,
                "Registered": request.created_at,
            } for i, request in enumerate(q_list)])
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.info("Arrival queue is empty.")

    with tab_priority:
        st.caption("The Min-Heap always keeps Critical cases at the top, "
                   "so the next dispatch is the most urgent one, not just the oldest.")
        heap_list = [request for request in st.session_state.heap.to_list() if request.status == "Pending"]
        if heap_list:
            df = pd.DataFrame([{
                "Priority Order": i + 1, "ID": request.req_id, "Name": request.name,
                "Severity": request.severity, "Location": request.location,
            } for i, request in enumerate(heap_list)])
            st.dataframe(df, use_container_width=True, hide_index=True)

            st.markdown("#### Dispatch the next most urgent request")
            next_request = heap_list[0]
            st.write(
                f"**Next up:** {next_request.name} — "
                f"{severity_badge(next_request.severity)} at {next_request.location}"
            )

            teams = available_teams()
            if not teams:
                st.warning("No rescue teams currently available. Free one up in **Rescue Teams**.")
            else:
                team_choice = st.selectbox(
                    "Assign rescue team",
                    options=[team.team_id for team in teams],
                    format_func=lambda team_id: (
                        find_team(team_id).name + f" ({find_team(team_id).team_type})"
                    ),
                )
                if st.button("🚀 Dispatch this request", use_container_width=True):
                    popped = st.session_state.heap.pop()
                    while popped is not None and popped.status != "Pending":
                        popped = st.session_state.heap.pop()
                    if popped is not None:
                        team = find_team(team_choice)
                        if team is None:
                            st.error("The selected team is no longer available. Refresh and try again.")
                        else:
                            st.session_state.queue.remove(popped.req_id)
                            progress = st.progress(0, text="Starting dispatch...")

                            def update_dispatch_progress(value, message):
                                progress.progress(value, text=message)

                            dispatch_request(popped, team, update_dispatch_progress)
                            st.success(f"Dispatched {team.name} to {popped.name} at {popped.location}.")
                            st.rerun()
        else:
            st.info("No pending requests to prioritize.")

    st.markdown("---")
    st.markdown("### 🚑 Requests currently in progress — mark complete")
    if in_progress:
        for request in in_progress:
            with st.container(border=True):
                cols = st.columns([3, 2, 2, 2, 2])
                cols[0].write(f"**{request.name}** — {request.location}")
                cols[1].write(severity_badge(request.severity))
                cols[2].write(f"Team: {request.assigned_team}")
                cols[3].write(f"Resources: {', '.join(request.resources_used) or '—'}")
                if cols[4].button("✅ Complete", key=f"complete-{request.req_id}"):
                    progress = st.progress(0, text="Completing rescue...")

                    def update_completion_progress(value, message):
                        progress.progress(value, text=message)

                    complete_request(request, update_completion_progress)
                    st.rerun()
    else:
        st.caption("No requests currently dispatched.")

    st.markdown("### ✅ Recently completed")
    if completed:
        recent = completed[-5:][::-1]
        st.dataframe(pd.DataFrame([{
            "ID": request.req_id,
            "Name": request.name,
            "Location": request.location,
            "Team": request.assigned_team,
            "Completed At": request.completed_at,
        } for request in recent]), use_container_width=True, hide_index=True)
    else:
        st.caption("No completed rescues yet.")


# ---------------------------------------------------------------------------
# Sidebar navigation
# ---------------------------------------------------------------------------

st.sidebar.title("🚨 Rescue Coordination")
page = st.sidebar.radio(
    "Navigate",
    [
        "🏠 Dashboard",
        "📝 Register Request",
        "🚦 Process Requests",
        "🚑 Rescue Teams",
        "🗺️ Route Finder",
        "🌳 Tree Traversals",
        "📜 Rescue History",
        "📦 Resource Optimization",
        "🧮 Stack Calculator",
        "⚙️ Resources",
    ],
)

st.sidebar.markdown("---")
st.sidebar.caption(
    "Demonstrates: Queue · Min-Heap · Linked List · Binary Tree · BST · "
    "Graph + Dijkstra · Stack algorithms · Merge Sort · Quick Sort · "
    "Linear Search · Binary Search · Knapsack"
)

# ---------------------------------------------------------------------------
# PAGE: Dashboard
# ---------------------------------------------------------------------------

if page == "🏠 Dashboard":
    st.title("🏠 Live Operations Dashboard")

    all_reqs = list(st.session_state.all_requests.values())
    pending = [r for r in all_reqs if r.status == "Pending"]
    dispatched = [r for r in all_reqs if r.status == "Dispatched"]
    completed = st.session_state.history.to_list()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Pending Requests", len(pending))
    c2.metric("Active / Dispatched", len(dispatched))
    c3.metric("Completed Rescues", len(completed))
    c4.metric("Teams Available", len(available_teams()))

    # st.markdown("### Severity Breakdown (all requests)")
    # if all_reqs:
    #     sev_counts = {s: 0 for s in SEVERITY_LEVELS}
    #     for r in all_reqs:
    #         sev_counts[r.severity] = sev_counts.get(r.severity, 0) + 1
    #     st.bar_chart(pd.DataFrame.from_dict(sev_counts, orient="index", columns=["count"]))
    # else:
    #     st.info("No requests registered yet. Go to **Register Request** to add one.")

    st.markdown("### Resource Availability")
    res_df = pd.DataFrame(
        [{"Resource": k, "Available": v["available"], "Total": v["total"]}
         for k, v in st.session_state.resources.items()]
    )
    st.dataframe(res_df, use_container_width=True, hide_index=True)

    st.markdown("### Recently Completed Rescues")
    if completed:
        recent = completed[-5:][::-1]
        df = pd.DataFrame([{
            "ID": r.req_id, "Name": r.name, "Severity": r.severity,
            "Location": r.location, "Team": r.assigned_team,
            "Response Time (min)": r.response_time_min,
            "Completed At": r.completed_at,
        } for r in recent])
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.caption("No completed rescues yet.")

    with st.expander("ℹ️ How each data structure is being used here"):
        st.markdown("""
- **Queue (FIFO)** – every new request is enqueued in arrival order; shown in *Process Requests → Arrival Queue*.
- **Min-Heap** – the same request is also pushed onto a severity-ordered heap so Critical cases are dispatched first, regardless of arrival order.
- **Linked List** – every completed rescue is appended as a node to the rescue-history linked list (head = earliest, tail = most recent).
- **BST** – completed requests are indexed by request ID for tree-based lookup in *Rescue History*.
- **Graph + Dijkstra** – disaster zones, shelters and hospitals are nodes in a weighted graph; Dijkstra finds the fastest route between any two of them.
- **Stack-based DFS** – an explicit stack explores alternate routes/paths through the same graph.
- **Expression Stack** – converts infix arithmetic to postfix, then evaluates it with an operand stack in *Stack Calculator*.
- **Merge Sort / Quick Sort / Binary Search** – used in *Rescue History* to sort records and look one up by ID in O(log n).
- **0/1 Knapsack DP** – used in *Resource Optimization* to choose which pending cases to serve first under a limited resource budget.
        """)

# ---------------------------------------------------------------------------
# PAGE: Register Request
# ---------------------------------------------------------------------------

elif page == "📝 Register Request":
    st.title("📝 Register Disaster / Victim Rescue Request")

    with st.form("register_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            name = st.text_input("Victim / Reporter name*")
            location = st.selectbox("Disaster location", st.session_state.graph.nodes())
            disaster_type = st.selectbox("Disaster type", DISASTER_TYPES)
        with col2:
            severity = st.selectbox("Severity level", SEVERITY_LEVELS)
            details = st.text_area("Emergency details", height=110)

        submitted = st.form_submit_button("🚨 Submit Rescue Request", use_container_width=True)

        if submitted:
            if not name.strip():
                st.error("Please enter a name before submitting.")
            else:
                req = RescueRequest(
                    req_id=new_id("REQ"),
                    name=name.strip(),
                    location=location,
                    disaster_type=disaster_type,
                    severity=severity,
                    details=details.strip(),
                    created_at=now_str(),
                )
                st.session_state.all_requests[req.req_id] = req
                st.session_state.queue.enqueue(req)     # FIFO intake log
                st.session_state.heap.push(req)          # priority dispatch order
                db.save_request(req)
                st.success(f"Request **{req.req_id}** registered for **{name}** "
                           f"({severity_badge(severity)}) at {location}.")

    st.markdown("### Currently Pending (unassigned) Requests")
    pending = [r for r in st.session_state.all_requests.values() if r.status == "Pending"]
    if pending:
        df = pd.DataFrame([{
            "ID": r.req_id, "Name": r.name, "Location": r.location,
            "Type": r.disaster_type, "Severity": r.severity,
            "Registered At": r.created_at,
        } for r in pending])
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.caption("No pending requests.")

# ---------------------------------------------------------------------------
# PAGE: Process Requests  (Queue view + Heap-driven dispatch)
# ---------------------------------------------------------------------------

elif page == "🚦 Process Requests":
    render_process_requests_page()

# ---------------------------------------------------------------------------
# PAGE: Rescue Teams
# ---------------------------------------------------------------------------

elif page == "🚑 Rescue Teams":
    st.title("🚑 Rescue Team Management")

    with st.form("add_team_form", clear_on_submit=True):
        c1, c2, c3 = st.columns([3, 2, 1])
        tname = c1.text_input("Team name")
        ttype = c2.selectbox("Team type", ["Medical", "Fire", "Water", "General"])
        add = c3.form_submit_button("➕ Add Team", use_container_width=True)
        if add:
            if tname.strip():
                new_team = RescueTeam(team_id=new_id("TEAM"), name=tname.strip(), team_type=ttype)
                st.session_state.teams.append(new_team)
                db.save_team(new_team)
                st.success(f"Team '{tname}' added.")
                st.rerun()
            else:
                st.error("Enter a team name.")

    st.markdown("### All Teams")
    rows = []
    for t in st.session_state.teams:
        req = st.session_state.all_requests.get(t.assigned_request) if t.assigned_request else None
        rows.append({
            "Team": t.name, "Type": t.team_type, "Status": t.status,
            "Assigned To": f"{req.name} @ {req.location}" if req else "—",
        })
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    n_avail = len(available_teams())
    n_total = len(st.session_state.teams)
    st.progress(n_avail / n_total if n_total else 0, text=f"{n_avail}/{n_total} teams available")

# ---------------------------------------------------------------------------
# PAGE: Route Finder (Graph, Dijkstra, BFS, stack-based DFS)
# ---------------------------------------------------------------------------

elif page == "🗺️ Route Finder":
    st.title("🗺️ Route Finder")
    st.caption("Weighted graph of zones, shelters and hospitals — edge weight = travel minutes.")

    graph = st.session_state.graph
    nodes = graph.nodes()

    if "route_highlight" not in st.session_state:
        st.session_state.route_highlight = []

    c1, c2 = st.columns(2)
    start = c1.selectbox("From", nodes, index=0)
    end = c2.selectbox("From → To", nodes, index=min(1, len(nodes) - 1))

    tab_dij, tab_bfs, tab_dfs = st.tabs(
        ["⚡ Shortest Route (Dijkstra)", "🌊 BFS Traversal", "📚 Stack-based DFS"]
    )

    with tab_dij:
        if st.button("Find Shortest Route", key="dij_btn"):
            dist, path = graph.dijkstra(start, end)
            if path:
                st.success(f"Shortest time: **{dist[end]:.0f} minutes**")
                st.write(" → ".join(path))
                st.session_state.route_highlight = path
            else:
                st.error("No path found between these locations.")
                st.session_state.route_highlight = []

    with tab_bfs:
        if st.button("Run BFS from source", key="bfs_btn"):
            order = graph.bfs(start)
            st.write("Visit order: " + " → ".join(order))
            st.session_state.route_highlight = order

    with tab_dfs:
        st.caption("Explores as deep as possible along one branch before backtracking, "
                   "using an explicit stack (LIFO).")
        if st.button("Run stack-based DFS", key="dfs_btn"):
            order, path = graph.dfs_stack(start, end)
            st.write("Visit order: " + " → ".join(order))
            if path:
                st.success(f"Path found via DFS: {' → '.join(path)}")
                st.session_state.route_highlight = path
            else:
                st.info("Target not reached on this DFS branch (try different nodes).")
                st.session_state.route_highlight = order

    st.markdown("### 🗺️ Network Map")
    legend_cols = st.columns(4)
    legend_items = [
        ("🔵 Base", "#3B82F6"), ("🔴 Disaster Zone", "#EF4444"),
        ("🟢 Shelter", "#10B981"), ("🟠 Hospital", "#F59E0B"),
    ]
    for col, (label, _) in zip(legend_cols, legend_items):
        col.caption(label)
    if st.session_state.route_highlight:
        st.caption("Highlighted in **red** = the route/traversal from your last search above.")
        if st.button("Clear highlight"):
            st.session_state.route_highlight = []
            st.rerun()

    dot_source = graph.to_dot(highlight_path=st.session_state.route_highlight)
    st.graphviz_chart(dot_source, use_container_width=True)

    with st.expander("View full road network as a table"):
        edge_rows = []
        seen = set()
        for a in graph.adj:
            for b, w in graph.adj[a].items():
                key = tuple(sorted([a, b]))
                if key not in seen:
                    seen.add(key)
                    edge_rows.append({"From": a, "To": b, "Travel time (min)": w})
        st.dataframe(pd.DataFrame(edge_rows), use_container_width=True, hide_index=True)

# ---------------------------------------------------------------------------
# PAGE: Binary tree traversal demonstration
# ---------------------------------------------------------------------------

elif page == "🌳 Tree Traversals":
    st.title("🌳 Rescue Unit Binary Tree")
    st.caption(
        "A plain binary tree models the sample rescue organization. "
        "Unlike a BST, its nodes are not ordered by value."
    )
    tree = build_sample_binary_tree()
    st.code(
        """Rescue Command
├── Field Operations
│   ├── Medical Team
│   └── Fire and Rescue
└── Logistics
    ├── Supply Unit
    └── Shelter Coordination""",
        language="text",
    )

    traversal_columns = st.columns(2)
    traversals = [
        ("Inorder (Left, Root, Right)", tree.inorder()),
        ("Preorder (Root, Left, Right)", tree.preorder()),
        ("Postorder (Left, Right, Root)", tree.postorder()),
        ("Level Order (Breadth First)", tree.level_order()),
    ]
    for column, (name, values) in zip(traversal_columns * 2, traversals):
        with column:
            st.markdown(f"**{name}**")
            st.write(" → ".join(values))

# ---------------------------------------------------------------------------
# PAGE: Rescue History (Linked List + Merge/Quick Sort + Searching)
# ---------------------------------------------------------------------------

elif page == "📜 Rescue History":
    st.title("📜 Rescue History")
    st.caption(
        "Completed rescues are stored in a linked list with append, prepend, "
        "search, remove, and traversal operations."
    )

    completed = st.session_state.history.to_list()

    if not completed:
        st.info("No completed rescues yet.")
    else:
        sort_algorithm = st.selectbox(
            "Sorting algorithm",
            ["Merge Sort", "Quick Sort"],
        )
        sort_key = st.selectbox(
            "Sort history by",
            ["Completed At", "Response Time", "Severity", "Name"],
        )
        key_funcs = {
            "Completed At": lambda r: r.completed_at or "",
            "Response Time": lambda r: r.response_time_min or 0,
            "Severity": lambda r: {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}.get(r.severity, 9),
            "Name": lambda r: r.name.lower(),
        }
        sorting_function = merge_sort if sort_algorithm == "Merge Sort" else quick_sort
        sorted_records = sorting_function(completed, key_funcs[sort_key])

        df = pd.DataFrame([{
            "ID": r.req_id, "Name": r.name, "Severity": r.severity,
            "Location": r.location, "Team": r.assigned_team,
            "Response Time (min)": r.response_time_min,
            "Completed At": r.completed_at,
        } for r in sorted_records])
        st.dataframe(df, use_container_width=True, hide_index=True)

        linear_tab, binary_tab, bst_tab = st.tabs(
            ["Linear Search", "Binary Search", "BST Search"]
        )
        with linear_tab:
            st.caption("Scans completed records in order; the list does not need to be sorted.")
            linear_search_id = st.text_input(
                "Enter request ID", key="history_linear_search_id"
            )
            if st.button("Search history linearly", key="history_linear_search"):
                result = linear_search_by_id(completed, linear_search_id.strip())
                if result:
                    st.success(
                        f"Found: **{result.name}** — {severity_badge(result.severity)} at "
                        f"{result.location}, handled by {result.assigned_team}, "
                        f"response time {result.response_time_min} min."
                    )
                else:
                    st.error("No completed rescue found with that ID.")

        with binary_tab:
            st.caption("History is sorted by ID, then searched in O(log n).")
            search_id = st.text_input(
                "Enter request ID (e.g. REQ-XXXXXXXX)", key="history_binary_search_id"
            )
            if st.button("Search sorted history", key="history_binary_search"):
                id_sorted = sorting_function(completed, lambda r: r.req_id)
                result = binary_search_by_id(id_sorted, search_id.strip())
                if result:
                    st.success(
                        f"Found: **{result.name}** — {severity_badge(result.severity)} at "
                        f"{result.location}, handled by {result.assigned_team}, "
                        f"response time {result.response_time_min} min."
                    )
                else:
                    st.error("No completed rescue found with that ID.")

        with bst_tab:
            request_bst = RescueRequestBST()
            for request in completed:
                request_bst.insert(request)
            st.caption(
                f"{len(request_bst)} completed requests indexed by ID in a binary search tree."
            )
            bst_search_id = st.text_input(
                "Enter request ID", key="history_bst_search_id"
            )
            if st.button("Search BST", key="history_bst_search"):
                result = request_bst.search(bst_search_id.strip())
                if result:
                    st.success(
                        f"Found: **{result.name}** — {severity_badge(result.severity)} at "
                        f"{result.location}, handled by {result.assigned_team}, "
                        f"response time {result.response_time_min} min."
                    )
                else:
                    st.error("No completed rescue found with that ID.")

# ---------------------------------------------------------------------------
# PAGE: Resource Optimization (0/1 and fractional Knapsack)
# ---------------------------------------------------------------------------

elif page == "📦 Resource Optimization":
    st.title("📦 Resource Optimization")
    st.caption(
        "When resources are scarce, choose which pending cases to serve to "
        "maximize total urgency coverage. Compare indivisible and fractional allocation."
    )

    pending = [r for r in st.session_state.all_requests.values() if r.status == "Pending"]

    if not pending:
        st.info("No pending requests to optimize over.")
    else:
        st.markdown("#### Pending requests (cost = resource units required)")
        cost_map = {"Critical": 3, "High": 2, "Medium": 1, "Low": 1}
        value_map = {"Critical": 10, "High": 7, "Medium": 4, "Low": 2}
        df = pd.DataFrame([{
            "ID": r.req_id, "Name": r.name, "Severity": r.severity,
            "Resource Cost": cost_map[r.severity], "Urgency Value": value_map[r.severity],
        } for r in pending])
        st.dataframe(df, use_container_width=True, hide_index=True)

        capacity = st.slider(
            "Available resource-unit capacity right now",
            min_value=0, max_value=max(10, sum(cost_map[r.severity] for r in pending)),
            value=min(6, sum(cost_map[r.severity] for r in pending)),
        )

        if st.button("🧮 Optimize Coverage", use_container_width=True):
            dp_progress = st.progress(0, text="0/1 Knapsack: processing requests...")

            def update_dp_progress(completed_count, total_count):
                dp_progress.progress(
                    completed_count / total_count,
                    text=f"0/1 Knapsack: processed {completed_count}/{total_count} requests",
                )

            selected, total_value, _ = knapsack_optimize(
                pending, capacity, progress_callback=update_dp_progress
            )

            fractional_progress = st.progress(0, text="Fractional Knapsack: processing requests...")

            def update_fractional_progress(completed_count, total_count):
                fractional_progress.progress(
                    completed_count / total_count,
                    text=(
                        "Fractional Knapsack: processed "
                        f"{completed_count}/{total_count} requests"
                    ),
                )

            fractional_selected, fractional_value, fractional_steps = fractional_knapsack(
                pending, capacity, progress_callback=update_fractional_progress
            )
            dp_column, fractional_column = st.columns(2)

            with dp_column:
                st.markdown("#### 0/1 Knapsack (Dynamic Programming)")
                st.metric("Urgency value", total_value)
                if selected:
                    sdf = pd.DataFrame([{
                        "ID": r.req_id, "Name": r.name, "Severity": r.severity,
                        "Location": r.location, "Resource Cost": cost_map[r.severity],
                    } for r in selected])
                    st.dataframe(sdf, use_container_width=True, hide_index=True)
                else:
                    st.info("No whole requests fit within this capacity.")

            with fractional_column:
                st.markdown("#### Fractional Knapsack (Greedy)")
                st.metric("Urgency value", round(fractional_value, 2))
                if fractional_selected:
                    fractional_df = pd.DataFrame([{
                        "ID": record["item"].req_id,
                        "Name": record["name"],
                        "Fraction": f'{record["fraction"]:.1%}',
                        "Resource Used": round(record["cost"], 2),
                        "Value Added": round(record["value"], 2),
                    } for record in fractional_selected])
                    st.dataframe(fractional_df, use_container_width=True, hide_index=True)
                else:
                    st.info("No resource units were allocated.")

                st.caption(
                    "Greedy is optimal here because divisible items let each resource "
                    "unit go to the highest value-per-cost item first."
                )
                st.markdown("##### Greedy steps")
                st.dataframe(
                    pd.DataFrame(fractional_steps),
                    use_container_width=True,
                    hide_index=True,
                )

# ---------------------------------------------------------------------------
# PAGE: Stack-based expression calculator
# ---------------------------------------------------------------------------

elif page == "🧮 Stack Calculator":
    st.title("🧮 Stack Expression Calculator")
    st.caption(
        "Enter a numeric infix expression. The app converts it to postfix notation "
        "and evaluates it with stacks."
    )
    expression = st.text_input(
        "Expression",
        value="100 * (1 - 0.15)",
        help="Supports +, -, *, /, ^, parentheses, decimals, and unary +/-. ",
    )
    if st.button("Evaluate expression", use_container_width=True):
        try:
            postfix, result = evaluate_expression(expression)
            st.code(" ".join(postfix), language="text")
            st.metric("Calculated value", f"{result:,.2f}")
        except (ValueError, OverflowError) as error:
            st.error(str(error))

# ---------------------------------------------------------------------------
# PAGE: Resources
# ---------------------------------------------------------------------------

elif page == "⚙️ Resources":
    st.title("⚙️ Emergency Resource Pool")

    for rname, pool in st.session_state.resources.items():
        with st.container(border=True):
            c1, c2, c3, c4 = st.columns([2, 2, 2, 2])
            c1.markdown(f"**{rname}**")
            c2.metric("Available", pool["available"])
            c3.metric("Total", pool["total"])
            new_total = c4.number_input(
                f"Set total for {rname}", min_value=0, value=pool["total"],
                key=f"tot-{rname}",
            )
            if new_total != pool["total"]:
                diff = new_total - pool["total"]
                pool["total"] = new_total
                pool["available"] = max(0, min(new_total, pool["available"] + diff))
                db.save_resource(rname, pool["total"], pool["available"])
                st.rerun()

    st.markdown("---")
    with st.expander("⚠️ Danger zone"):
        st.write("This resets the current session back to the sample data.")
        confirm = st.checkbox("I understand this cannot be undone")
        if st.button("🗑️ Reset all demo data", disabled=not confirm):
            db.reset_all()
            for key in ["initialized", "database_loaded", "queue", "heap", "history", "all_requests",
                        "teams", "resources", "graph"]:
                st.session_state.pop(key, None)
            st.success("All data reset. Reloading…")
            st.rerun()
