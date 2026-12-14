# Disaster Rescue Coordination System

A Streamlit dashboard demonstrating core data structures & algorithms
applied to a disaster-rescue workflow.

## Files
- `structures.py` — data-structure / algorithm implementations (Queue, Min-Heap,
   Linked List, Binary Tree, BST, Graph + Dijkstra, DFS, expression stacks,
   Merge Sort, Quick Sort, Linear Search, Binary Search, 0/1 and Fractional Knapsack),
  plus `RescueGraph.to_dot()` for rendering the network as a map
- `db.py` — SQLite persistence layer (write-through: every mutation is saved immediately)
- `app.py` — the Streamlit UI wired up to those structures
- `requirements.txt` — dependencies
- `rescue_data.db` — created automatically on first run; this is where all data lives

## Run it locally

From the workspace root, run:

```bash
streamlit run app.py
```

The root-level `app.py` launcher starts the project in this folder. Alternatively,
run the following from the `files` folder:

```bash
pip install -r requirements.txt
streamlit run app.py
```

Then open the local URL Streamlit prints (usually http://localhost:8501).

## Pages
1. **Dashboard** — live metrics, severity chart, resource availability, recent completions
2. **Register Request** — add a new victim/rescue request (feeds both the Queue and the Heap,
   saved to SQLite immediately)
3. **Process Requests** — view the FIFO arrival queue, dispatch by severity priority (Min-Heap),
   assign a team, then mark rescues complete; request statuses refresh every five seconds,
   with a live chart of pending, in-progress, and completed requests and progress shown
   while dispatching or completing a rescue
4. **Rescue Teams** — add/view rescue teams and their deployment status
5. **Route Finder** — Dijkstra shortest path, BFS traversal, and stack-based DFS over the
   zone/shelter/hospital road network, plus a **visual map** (Graphviz) with the
   computed route/traversal highlighted in red
6. **Tree Traversals** — view inorder, preorder, postorder, and level-order traversals of a sample rescue-unit binary tree
7. **Rescue History** — completed rescues stored in a linked list; sort with Merge Sort
   or Quick Sort, and search by ID with Linear Search, Binary Search, or a BST
8. **Resource Optimization** — compare 0/1 Knapsack DP and Fractional Knapsack Greedy
   for pending cases under an abstract resource-unit capacity, with per-algorithm
   request processing progress
9. **Stack Calculator** — convert numeric infix expressions to postfix and evaluate them
   with stacks
10. **Resources** — adjust total counts of ambulances, boats, and medical kits; also has a
   "Reset all demo data" button (wipes the database) in the Danger Zone

## Persistence

Every write (registering a request, dispatching, completing, adding a team, adjusting
resources) is immediately saved to a local SQLite file, `rescue_data.db`, created next
to `app.py` on first run. Stopping and restarting `streamlit run app.py` — or the whole
machine — will pick up right where you left off: pending requests reload into the Queue
and Min-Heap, completed ones reload into the history Linked List in their original order,
teams and resource pools resume their last known state.

To start fresh, either delete `rescue_data.db` or use the **Reset all demo data** button
on the Resources page.

## Map visualization

The Route Finder page renders the zone/shelter/hospital network as a Graphviz diagram:
- 🔵 Base · 🔴 Disaster Zone · 🟢 Shelter · 🟠 Hospital
- Edge labels show travel time in minutes
- Whichever route you last computed (Dijkstra shortest path, BFS order, or DFS path) is
  highlighted in red on the map so you can see it spatially, not just as a text list

This requires the `graphviz` Python package (bundled in `requirements.txt`); Streamlit
renders it client-side, no separate system install needed for viewing in the browser.
