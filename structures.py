"""
structures.py
--------------
Core data-structure & algorithm implementations for the
Disaster Rescue Coordination System.

Every class here is written explicitly (rather than just using a plain
Python list/dict) so the underlying DSA concept is visible and testable:

    Queue            -> RescueQueue            (FIFO intake log)
    Min-Heap         -> RescueMinHeap           (severity based dispatch)
    Linked List      -> RescueHistoryLinkedList (completed rescue log)
    Binary Tree      -> RescueBinaryTree        (hierarchy traversals)
    Binary Search Tree -> RescueRequestBST      (request ID lookup)
    Graph + Dijkstra -> RescueGraph             (routes between places)
    Stack (DFS)      -> RescueGraph.dfs_stack
    Merge Sort       -> merge_sort
    Quick Sort       -> quick_sort
    Linear Search    -> linear_search_by_id
    Binary Search    -> binary_search_by_id
    0/1 Knapsack DP  -> knapsack_optimize
    Fractional Greedy -> fractional_knapsack
"""

import heapq
import re
import uuid
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, List, Optional, Dict, Tuple


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

SEVERITY_LEVELS = ["Critical", "High", "Medium", "Low"]

# Lower number = served first out of the Min-Heap
SEVERITY_PRIORITY = {"Critical": 1, "High": 2, "Medium": 3, "Low": 4}

# Relative "value" used by the 0/1 Knapsack resource optimizer
SEVERITY_VALUE = {"Critical": 10, "High": 7, "Medium": 4, "Low": 2}

# Resource "cost" (in generic units) consumed by a rescue of a given severity
SEVERITY_RESOURCE_COST = {"Critical": 3, "High": 2, "Medium": 1, "Low": 1}

DISASTER_TYPES = ["Flood", "Earthquake", "Fire", "Cyclone", "Building Collapse", "Other"]

# Which physical resources a disaster type typically consumes
RESOURCE_REQUIREMENTS = {
    "Flood": ["Boat", "Medical Kit"],
    "Cyclone": ["Boat", "Ambulance"],
    "Earthquake": ["Ambulance", "Medical Kit"],
    "Fire": ["Ambulance", "Medical Kit"],
    "Building Collapse": ["Ambulance", "Medical Kit"],
    "Other": ["Medical Kit"],
}


def new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8].upper()}"


def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ---------------------------------------------------------------------------
# Domain objects
# ---------------------------------------------------------------------------

@dataclass
class RescueRequest:
    req_id: str
    name: str
    location: str
    disaster_type: str
    severity: str
    details: str
    created_at: str
    status: str = "Pending"          # Pending -> Dispatched -> Completed
    assigned_team: Optional[str] = None
    dispatched_at: Optional[str] = None
    completed_at: Optional[str] = None
    response_time_min: Optional[float] = None
    resources_used: Optional[List[str]] = field(default_factory=list)
    history_seq: Optional[int] = None   # insertion order into the history linked list


@dataclass
class RescueTeam:
    team_id: str
    name: str
    team_type: str                    # Medical, Fire, Water, General
    status: str = "Available"         # Available / Deployed
    assigned_request: Optional[str] = None


# ---------------------------------------------------------------------------
# 1) QUEUE  -> Rescue Request intake (FIFO)
# ---------------------------------------------------------------------------

class RescueQueue:
    """Plain FIFO queue. New requests join the rear; the system always
    looks at / removes the request at the front first."""

    def __init__(self):
        self._q = deque()

    def enqueue(self, request: RescueRequest):
        self._q.append(request)

    def dequeue(self) -> Optional[RescueRequest]:
        return self._q.popleft() if self._q else None

    def peek(self) -> Optional[RescueRequest]:
        return self._q[0] if self._q else None

    def is_empty(self) -> bool:
        return len(self._q) == 0

    def remove(self, req_id: str):
        self._q = deque(r for r in self._q if r.req_id != req_id)

    def to_list(self) -> List[RescueRequest]:
        return list(self._q)

    def __len__(self):
        return len(self._q)


# ---------------------------------------------------------------------------
# 2) MIN-HEAP  -> Emergency prioritization (Critical served before Low)
# ---------------------------------------------------------------------------

class RescueMinHeap:
    """Binary min-heap keyed on severity. Ties are broken by arrival order
    so the heap still behaves fairly (like a priority queue should)."""

    def __init__(self):
        self._heap: List[Tuple[int, int, RescueRequest]] = []
        self._counter = 0

    def push(self, request: RescueRequest):
        priority = SEVERITY_PRIORITY.get(request.severity, 5)
        heapq.heappush(self._heap, (priority, self._counter, request))
        self._counter += 1

    def pop(self) -> Optional[RescueRequest]:
        if not self._heap:
            return None
        return heapq.heappop(self._heap)[2]

    def peek(self) -> Optional[RescueRequest]:
        return self._heap[0][2] if self._heap else None

    def remove(self, req_id: str):
        self._heap = [t for t in self._heap if t[2].req_id != req_id]
        heapq.heapify(self._heap)

    def is_empty(self) -> bool:
        return len(self._heap) == 0

    def to_list(self) -> List[RescueRequest]:
        # sorted() view without mutating the actual heap
        return [t[2] for t in sorted(self._heap, key=lambda t: (t[0], t[1]))]

    def __len__(self):
        return len(self._heap)


# ---------------------------------------------------------------------------
# 3) LINKED LIST -> Rescue history log
# ---------------------------------------------------------------------------

class _HistoryNode:
    __slots__ = ("request", "next")

    def __init__(self, request: RescueRequest):
        self.request = request
        self.next: Optional["_HistoryNode"] = None


class RescueHistoryLinkedList:
    """Singly linked list. Completed rescues are appended at the tail so the
    list reads head(earliest) -> tail(most recent)."""

    def __init__(self):
        self.head: Optional[_HistoryNode] = None
        self.tail: Optional[_HistoryNode] = None
        self._size = 0

    def append(self, request: RescueRequest):
        node = _HistoryNode(request)
        if self.head is None:
            self.head = node
            self.tail = node
        else:
            self.tail.next = node
            self.tail = node
        self._size += 1

    def prepend(self, request: RescueRequest):
        node = _HistoryNode(request)
        node.next = self.head
        self.head = node
        if self.tail is None:
            self.tail = node
        self._size += 1

    def find_by_id(self, req_id: str) -> Optional[RescueRequest]:
        current = self.head
        while current is not None:
            if current.request.req_id == req_id:
                return current.request
            current = current.next
        return None

    def remove_by_id(self, req_id: str) -> bool:
        previous = None
        current = self.head
        while current is not None:
            if current.request.req_id == req_id:
                if previous is None:
                    self.head = current.next
                else:
                    previous.next = current.next
                if current is self.tail:
                    self.tail = previous
                current.next = None
                self._size -= 1
                return True
            previous = current
            current = current.next
        return False

    def to_list(self) -> List[RescueRequest]:
        out = []
        cur = self.head
        while cur:
            out.append(cur.request)
            cur = cur.next
        return out

    def __len__(self):
        return self._size


class _BinaryTreeNode:
    __slots__ = ("value", "left", "right")

    def __init__(self, value: str):
        self.value = value
        self.left: Optional["_BinaryTreeNode"] = None
        self.right: Optional["_BinaryTreeNode"] = None


class RescueBinaryTree:
    """General binary tree populated level by level, without BST ordering."""

    def __init__(self):
        self.root: Optional[_BinaryTreeNode] = None
        self._size = 0

    def insert_level_order(self, value: str):
        node = _BinaryTreeNode(value)
        if self.root is None:
            self.root = node
            self._size = 1
            return

        pending = deque([self.root])
        while pending:
            current = pending.popleft()
            if current.left is None:
                current.left = node
                break
            pending.append(current.left)
            if current.right is None:
                current.right = node
                break
            pending.append(current.right)
        self._size += 1

    def inorder(self) -> List[str]:
        values = []

        def visit(node: Optional[_BinaryTreeNode]):
            if node is not None:
                visit(node.left)
                values.append(node.value)
                visit(node.right)

        visit(self.root)
        return values

    def preorder(self) -> List[str]:
        values = []

        def visit(node: Optional[_BinaryTreeNode]):
            if node is not None:
                values.append(node.value)
                visit(node.left)
                visit(node.right)

        visit(self.root)
        return values

    def postorder(self) -> List[str]:
        values = []

        def visit(node: Optional[_BinaryTreeNode]):
            if node is not None:
                visit(node.left)
                visit(node.right)
                values.append(node.value)

        visit(self.root)
        return values

    def level_order(self) -> List[str]:
        if self.root is None:
            return []
        values = []
        pending = deque([self.root])
        while pending:
            node = pending.popleft()
            values.append(node.value)
            if node.left is not None:
                pending.append(node.left)
            if node.right is not None:
                pending.append(node.right)
        return values

    def __len__(self):
        return self._size


class _RequestBSTNode:
    __slots__ = ("request", "left", "right")

    def __init__(self, request: RescueRequest):
        self.request = request
        self.left: Optional["_RequestBSTNode"] = None
        self.right: Optional["_RequestBSTNode"] = None


class RescueRequestBST:
    """Binary search tree indexing rescue requests by request ID."""

    def __init__(self):
        self.root: Optional[_RequestBSTNode] = None
        self._size = 0

    def insert(self, request: RescueRequest):
        if self.root is None:
            self.root = _RequestBSTNode(request)
            self._size = 1
            return

        current = self.root
        while True:
            if request.req_id == current.request.req_id:
                current.request = request
                return
            if request.req_id < current.request.req_id:
                if current.left is None:
                    current.left = _RequestBSTNode(request)
                    self._size += 1
                    return
                current = current.left
            else:
                if current.right is None:
                    current.right = _RequestBSTNode(request)
                    self._size += 1
                    return
                current = current.right

    def search(self, req_id: str) -> Optional[RescueRequest]:
        current = self.root
        while current is not None:
            if req_id == current.request.req_id:
                return current.request
            current = current.left if req_id < current.request.req_id else current.right
        return None

    def to_list(self) -> List[RescueRequest]:
        ordered = []
        stack = []
        current = self.root
        while current is not None or stack:
            while current is not None:
                stack.append(current)
                current = current.left
            current = stack.pop()
            ordered.append(current.request)
            current = current.right
        return ordered

    def __len__(self):
        return self._size


# ---------------------------------------------------------------------------
# 4) GRAPH + DIJKSTRA, plus BFS and stack-based DFS
# ---------------------------------------------------------------------------

class RescueGraph:
    """Weighted, undirected graph of disaster zones, shelters, hospitals and
    roads between them. Edge weight = travel time in minutes."""

    def __init__(self):
        self.adj: Dict[str, Dict[str, float]] = {}
        self.node_type: Dict[str, str] = {}

    def add_node(self, node: str, node_type: str = "Location"):
        self.adj.setdefault(node, {})
        self.node_type.setdefault(node, node_type)

    def add_edge(self, a: str, b: str, weight: float):
        self.add_node(a)
        self.add_node(b)
        self.adj[a][b] = weight
        self.adj[b][a] = weight

    def nodes(self) -> List[str]:
        return list(self.adj.keys())

    # --- Dijkstra's shortest path -----------------------------------------
    def dijkstra(self, start: str, end: Optional[str] = None):
        dist = {n: float("inf") for n in self.adj}
        prev = {n: None for n in self.adj}
        dist[start] = 0
        pq = [(0.0, start)]
        visited = set()

        while pq:
            d, u = heapq.heappop(pq)
            if u in visited:
                continue
            visited.add(u)
            if end is not None and u == end:
                break
            for v, w in self.adj.get(u, {}).items():
                nd = d + w
                if nd < dist[v]:
                    dist[v] = nd
                    prev[v] = u
                    heapq.heappush(pq, (nd, v))

        path = []
        if end is not None:
            if dist.get(end, float("inf")) < float("inf"):
                cur = end
                while cur is not None:
                    path.append(cur)
                    cur = prev[cur]
                path.reverse()
        return dist, path

    # --- BFS traversal -------------------------------------------------
    def bfs(self, start: str) -> List[str]:
        visited = {start}
        order = []
        q = deque([start])
        while q:
            u = q.popleft()
            order.append(u)
            for v in sorted(self.adj.get(u, {}).keys()):
                if v not in visited:
                    visited.add(v)
                    q.append(v)
        return order

    # --- Stack based DFS -------------------------------------------------
    def dfs_stack(self, start: str, end: Optional[str] = None):
        """Explicit stack (LIFO) DFS. Returns (visit_order, path_to_end)."""
        visited = set()
        stack = [(start, [start])]
        order = []
        found_path: List[str] = []

        while stack:
            node, path = stack.pop()          # LIFO: pop the top
            if node in visited:
                continue
            visited.add(node)
            order.append(node)
            if end is not None and node == end:
                found_path = path
                break
            neighbours = sorted(self.adj.get(node, {}).keys(), reverse=True)
            for v in neighbours:
                if v not in visited:
                    stack.append((v, path + [v]))   # push deeper

        return order, found_path

    # --- Visualization: render as Graphviz DOT source ---------------------
    NODE_COLORS = {
        "Base": "#3B82F6",
        "Disaster Zone": "#EF4444",
        "Shelter": "#10B981",
        "Hospital": "#F59E0B",
        "Location": "#9CA3AF",
    }

    def to_dot(self, highlight_path: Optional[List[str]] = None) -> str:
        """Build Graphviz DOT source for the network. If highlight_path is
        given (a list of nodes in order), those nodes/edges are drawn in a
        highlighted color so the chosen route stands out."""
        highlight_path = highlight_path or []
        highlight_nodes = set(highlight_path)
        highlight_edges = set()
        for i in range(len(highlight_path) - 1):
            highlight_edges.add(tuple(sorted([highlight_path[i], highlight_path[i + 1]])))

        lines = [
            "graph RescueNetwork {",
            "  layout=neato;",
            "  overlap=false;",
            "  splines=true;",
            '  node [style=filled, fontname="Helvetica", fontsize=11, fontcolor=white, shape=ellipse];',
            '  edge [fontname="Helvetica", fontsize=9, fontcolor="#374151"];',
        ]

        for n in self.nodes():
            ntype = self.node_type.get(n, "Location")
            fill = self.NODE_COLORS.get(ntype, "#9CA3AF")
            is_hl = n in highlight_nodes
            border = "#111827" if is_hl else fill
            penwidth = 3 if is_hl else 1
            label = n.replace(" - ", "\\n")
            lines.append(
                f'  "{n}" [label="{label}", fillcolor="{fill}", color="{border}", penwidth={penwidth}];'
            )

        seen = set()
        for a in self.adj:
            for b, w in self.adj[a].items():
                key = tuple(sorted([a, b]))
                if key in seen:
                    continue
                seen.add(key)
                is_hl = key in highlight_edges
                color = "#DC2626" if is_hl else "#9CA3AF"
                penwidth = 3 if is_hl else 1
                lines.append(f'  "{a}" -- "{b}" [label="{w} min", color="{color}", penwidth={penwidth}];')

        lines.append("}")
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# 5) MERGE SORT, QUICK SORT + BINARY SEARCH -> rescue record ordering/lookups
# ---------------------------------------------------------------------------

def merge_sort(records: List, key) -> List:
    if len(records) <= 1:
        return records[:]
    mid = len(records) // 2
    left = merge_sort(records[:mid], key)
    right = merge_sort(records[mid:], key)
    return _merge(left, right, key)


def _merge(left: List, right: List, key) -> List:
    result = []
    i = j = 0
    while i < len(left) and j < len(right):
        if key(left[i]) <= key(right[j]):
            result.append(left[i]); i += 1
        else:
            result.append(right[j]); j += 1
    result.extend(left[i:])
    result.extend(right[j:])
    return result


def quick_sort(records: List, key) -> List:
    """Return a copy of records sorted by key using iterative quick sort."""
    sorted_records = records[:]
    if len(sorted_records) < 2:
        return sorted_records

    pending_ranges = [(0, len(sorted_records) - 1)]
    while pending_ranges:
        low, high = pending_ranges.pop()
        while low < high:
            pivot = key(sorted_records[(low + high) // 2])
            left, right = low, high
            while left <= right:
                while key(sorted_records[left]) < pivot:
                    left += 1
                while key(sorted_records[right]) > pivot:
                    right -= 1
                if left <= right:
                    sorted_records[left], sorted_records[right] = (
                        sorted_records[right], sorted_records[left]
                    )
                    left += 1
                    right -= 1

            if right - low < high - left:
                if left < high:
                    pending_ranges.append((left, high))
                high = right
            else:
                if low < right:
                    pending_ranges.append((low, right))
                low = left

    return sorted_records


def linear_search_by_id(
    records: List[RescueRequest], target_id: str
) -> Optional[RescueRequest]:
    """Return the first record with target_id by scanning records in order."""
    for request in records:
        if request.req_id == target_id:
            return request
    return None


def binary_search_by_id(sorted_records: List[RescueRequest], target_id: str) -> Optional[RescueRequest]:
    """Requires sorted_records to already be sorted ascending by req_id."""
    lo, hi = 0, len(sorted_records) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        mid_id = sorted_records[mid].req_id
        if mid_id == target_id:
            return sorted_records[mid]
        if mid_id < target_id:
            lo = mid + 1
        else:
            hi = mid - 1
    return None


def infix_to_postfix(expression: str) -> List[str]:
    """Convert a numeric infix expression to postfix using an operator stack."""
    token_pattern = re.compile(r"\d+(?:\.\d+)?|\.\d+|[()+*/^-]")
    tokens = []
    position = 0
    for match in token_pattern.finditer(expression):
        if expression[position:match.start()].strip():
            raise ValueError("expression contains an unsupported character")
        tokens.append(match.group())
        position = match.end()
    if expression[position:].strip():
        raise ValueError("expression contains an unsupported character")
    if not tokens:
        raise ValueError("expression cannot be empty")

    precedence = {"+": 1, "-": 1, "*": 2, "/": 2, "u+": 3, "u-": 3, "^": 4}
    right_associative = {"^", "u+", "u-"}
    output = []
    operators = []
    expecting_operand = True

    for token in tokens:
        if re.fullmatch(r"\d+(?:\.\d+)?|\.\d+", token):
            if not expecting_operand:
                raise ValueError("missing operator between numbers")
            output.append(token)
            expecting_operand = False
        elif token == "(":
            if not expecting_operand:
                raise ValueError("missing operator before opening parenthesis")
            operators.append(token)
        elif token == ")":
            if expecting_operand:
                raise ValueError("unexpected closing parenthesis")
            while operators and operators[-1] != "(":
                output.append(operators.pop())
            if not operators:
                raise ValueError("mismatched parentheses")
            operators.pop()
            expecting_operand = False
        else:
            operator = token
            is_unary = False
            if expecting_operand:
                if token not in {"+", "-"}:
                    raise ValueError("operator is missing a left operand")
                operator = "u" + token
                is_unary = True
            while not is_unary and operators and operators[-1] != "(":
                top = operators[-1]
                if precedence[top] > precedence[operator] or (
                    precedence[top] == precedence[operator]
                    and operator not in right_associative
                ):
                    output.append(operators.pop())
                else:
                    break
            operators.append(operator)
            expecting_operand = True

    if expecting_operand:
        raise ValueError("expression ends with an operator")
    while operators:
        operator = operators.pop()
        if operator == "(":
            raise ValueError("mismatched parentheses")
        output.append(operator)
    return output


def evaluate_postfix(tokens: List[str]) -> float:
    """Evaluate a postfix numeric expression using an operand stack."""
    values = []
    for token in tokens:
        if token in {"u+", "u-"}:
            if not values:
                raise ValueError("unary operator is missing an operand")
            value = values.pop()
            values.append(value if token == "u+" else -value)
        elif token in {"+", "-", "*", "/", "^"}:
            if len(values) < 2:
                raise ValueError("binary operator is missing an operand")
            right = values.pop()
            left = values.pop()
            if token == "+":
                result = left + right
            elif token == "-":
                result = left - right
            elif token == "*":
                result = left * right
            elif token == "/":
                if right == 0:
                    raise ValueError("division by zero")
                result = left / right
            else:
                result = left ** right
            if isinstance(result, complex):
                raise ValueError("expression result must be a real number")
            values.append(result)
        else:
            values.append(float(token))

    if len(values) != 1:
        raise ValueError("expression is not a valid postfix expression")
    return values[0]


def evaluate_expression(expression: str) -> Tuple[List[str], float]:
    """Return the postfix form and value of a numeric infix expression."""
    postfix = infix_to_postfix(expression)
    return postfix, evaluate_postfix(postfix)


# ---------------------------------------------------------------------------
# 6) 0/1 KNAPSACK DP -> maximize urgent-case coverage under limited resources
# ---------------------------------------------------------------------------

def knapsack_optimize(
    requests: List[RescueRequest],
    capacity: int,
    progress_callback: Optional[Callable[[int, int], None]] = None,
):
    """Classic 0/1 knapsack. Each pending request 'costs' resource units
    based on its severity and 'earns' value based on how urgent it is.
    Returns (selected_requests, total_value, dp_table_last_row)."""
    n = len(requests)
    costs = [SEVERITY_RESOURCE_COST.get(r.severity, 1) for r in requests]
    values = [SEVERITY_VALUE.get(r.severity, 1) for r in requests]

    dp = [[0] * (capacity + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        for w in range(capacity + 1):
            if costs[i - 1] <= w:
                dp[i][w] = max(dp[i - 1][w], dp[i - 1][w - costs[i - 1]] + values[i - 1])
            else:
                dp[i][w] = dp[i - 1][w]
        if progress_callback:
            progress_callback(i, n)

    # backtrack to find which items were chosen
    selected = []
    w = capacity
    for i in range(n, 0, -1):
        if dp[i][w] != dp[i - 1][w]:
            selected.append(requests[i - 1])
            w -= costs[i - 1]
    selected.reverse()

    return selected, dp[n][capacity], dp


def fractional_knapsack(
    requests: List[Any],
    capacity: float,
    progress_callback: Optional[Callable[[int, int], None]] = None,
):
    """Greedily fill capacity by descending value-to-cost ratio.

    RescueRequest items use the severity value/cost tables. Two-item tuples
    are interpreted as (value, cost), which also makes standard examples easy
    to exercise; mappings may provide value and cost/weight keys.
    Returns (chosen_item_records, total_value, step_records).
    """
    if capacity < 0:
        raise ValueError("capacity must be non-negative")

    items = []
    for index, item in enumerate(requests):
        if isinstance(item, RescueRequest):
            cost = SEVERITY_RESOURCE_COST.get(item.severity, 1)
            value = SEVERITY_VALUE.get(item.severity, 1)
            label = item.name
        elif isinstance(item, dict):
            cost = item.get("cost", item.get("weight"))
            value = item.get("value")
            label = item.get("name", f"Item {index + 1}")
            if cost is None or value is None:
                raise ValueError("mapping items require value and cost or weight")
        elif isinstance(item, (tuple, list)) and len(item) == 2:
            value, cost = item
            label = f"Item {index + 1}"
        else:
            raise TypeError("items must be RescueRequest, mapping, or (value, cost) pairs")

        if cost < 0 or value < 0:
            raise ValueError("item cost and value must be non-negative")
        ratio = float("inf") if cost == 0 and value > 0 else (value / cost if cost else 0)
        items.append((index, item, label, cost, value, ratio))

    items.sort(key=lambda entry: entry[5], reverse=True)
    remaining_capacity = capacity
    total_value = 0.0
    chosen = []
    steps = []

    for index, (_, item, label, cost, value, ratio) in enumerate(items, start=1):
        if cost == 0:
            fraction = 1.0
        elif remaining_capacity <= 0:
            fraction = 0.0
        else:
            fraction = min(1.0, remaining_capacity / cost)

        cost_taken = cost * fraction
        value_gained = value * fraction
        remaining_capacity -= cost_taken
        total_value += value_gained

        if fraction > 0:
            chosen.append({
                "item": item,
                "name": label,
                "fraction": fraction,
                "cost": cost_taken,
                "value": value_gained,
            })
            action = "Taken whole" if fraction == 1 else "Taken fraction"
        else:
            action = "Skipped (capacity full)"

        steps.append({
            "Item": label,
            "Value/Cost": ratio,
            "Fraction Taken": fraction,
            "Cost Used": cost_taken,
            "Value Added": value_gained,
            "Remaining Capacity": max(0.0, remaining_capacity),
            "Action": action,
        })
        if progress_callback:
            progress_callback(index, len(items))

    return chosen, total_value, steps
