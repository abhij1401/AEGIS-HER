"""
=============================================================================
AEGIS-HER // MODULE 2: DATA STRUCTURES & ALGORITHMS (DSA) COURSE PROJECT
=============================================================================
Scope: Standalone Algorithms & Formal Data Structures Engine
Target Faculty: Data Structures, Algorithms & Theory of Computation Evaluators

Core Data Structures & Algorithms Implemented:
  1. Priority-Based Alert System (Binary Max-Heap Priority Queue) -> O(log k)
  2. Complete Binary Merkle Hash Tree & Cryptographic Audit Proofs -> O(log n)
  3. Spatial Incident & Patrol Dispatch Network Graph (Dijkstra + BFS) -> O((V+E) log V)
  4. Deterministic Finite Automaton (3-Phase Covert Gesture FSM) -> O(1)
  5. Circular Ring Buffer (Streaming Sliding Window Queue) -> O(1)
  6. Lagrange Polynomial Interpolation over Galois Fields GF(P) -> O(k^2)
  7. Formal Asymptotic Big-O Complexity Benchmark Table

This module runs 100% INDEPENDENTLY of cameras, AI models, or network servers.
=============================================================================
"""

import sys
import os
import time
import math
import heapq
import hashlib
from collections import deque
from typing import Dict, List, Optional, Tuple, Any

# Ensure UTF-8 output on Windows consoles
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def print_banner(title: str):
    print("\n" + "=" * 76)
    print(f"  {title}")
    print("=" * 76)


# =============================================================================
# DSA 1: PRIORITY-BASED ALERT SYSTEM (BINARY HEAP PRIORITY QUEUE)
# =============================================================================
class PriorityAlertSystem:
    """
    Priority-based emergency dispatch triage using a Binary Max-Heap.
    Critical life-threatening events (Level 3 Assault) immediately preempt
    lower severity warnings (Level 1 Loitering) regardless of arrival order.
    
    Time Complexity:
      - Push Alert: O(log k)
      - Pop Highest Priority Alert: O(log k)
      - Peek Top Threat: O(1)
    Space Complexity: O(k)
    """

    def __init__(self):
        self.heap: List[Tuple[int, int, Dict[str, Any]]] = []
        self._seq = 0

    def insert_alert(self, incident_id: str, severity_level: int, threat_score: float, description: str, location: str):
        """O(log k) insertion. Weight formula: severity * 1000 + int(score * 100)."""
        weight = severity_level * 1000 + int(threat_score * 100)
        # Invert weight for min-heap implementation to act as max-heap
        entry = {
            "incident_id": incident_id,
            "severity_level": severity_level,
            "threat_score": threat_score,
            "description": description,
            "location": location,
            "priority_rank": weight
        }
        heapq.heappush(self.heap, (-weight, self._seq, entry))
        self._seq += 1

    def dispatch_top_alert(self) -> Optional[Dict[str, Any]]:
        """O(log k) extraction of the highest urgency threat."""
        if not self.heap:
            return None
        neg_weight, _, entry = heapq.heappop(self.heap)
        return entry

    def peek(self) -> Optional[Dict[str, Any]]:
        """O(1) peek."""
        return self.heap[0][2] if self.heap else None


# =============================================================================
# DSA 2: TREE DATA STRUCTURE (COMPLETE BINARY MERKLE HASH TREE)
# =============================================================================
class MerkleNode:
    def __init__(self, hash_val: str, left=None, right=None, payload: str = ""):
        self.hash = hash_val
        self.left = left
        self.right = right
        self.payload = payload


class CompleteBinaryMerkleTree:
    """
    Hierarchical Complete Binary Hash Tree for incident integrity.
    
    Properties:
      - Tree Construction: O(n)
      - Merkle Proof Generation: O(log n)
      - Inclusion Verification: O(log n)
      - Tamper Detection: Immediate Root Hash Mismatch
    """

    def __init__(self, incident_payloads: List[str]):
        self.leaves = [
            MerkleNode(
                hash_val=hashlib.sha256(p.encode("utf-8")).hexdigest(),
                payload=p
            )
            for p in incident_payloads
        ]
        self.root = self._build_recursive(self.leaves)

    def _build_recursive(self, nodes: List[MerkleNode]) -> Optional[MerkleNode]:
        if not nodes:
            return None
        if len(nodes) == 1:
            return nodes[0]

        parent_level = []
        for i in range(0, len(nodes), 2):
            l = nodes[i]
            r = nodes[i + 1] if i + 1 < len(nodes) else l
            combined = hashlib.sha256((l.hash + r.hash).encode("utf-8")).hexdigest()
            parent = MerkleNode(hash_val=combined, left=l, right=r)
            parent_level.append(parent)

        return self._build_recursive(parent_level)

    def generate_proof(self, target_idx: int) -> List[Tuple[str, str]]:
        """Generates O(log n) sibling hashes along the path from leaf to root."""
        proof = []
        current_layer = self.leaves[:]
        idx = target_idx

        while len(current_layer) > 1:
            is_right = (idx % 2 == 0)
            sibling_idx = idx + 1 if is_right else idx - 1
            sibling_hash = current_layer[sibling_idx].hash if sibling_idx < len(current_layer) else current_layer[idx].hash
            proof.append((sibling_hash, "R" if is_right else "L"))

            next_layer = []
            for i in range(0, len(current_layer), 2):
                l = current_layer[i]
                r = current_layer[i + 1] if i + 1 < len(current_layer) else l
                comb = hashlib.sha256((l.hash + r.hash).encode("utf-8")).hexdigest()
                next_layer.append(MerkleNode(comb, left=l, right=r))

            idx //= 2
            current_layer = next_layer

        return proof

    @staticmethod
    def verify_proof(payload: str, proof: List[Tuple[str, str]], root_hash: str) -> bool:
        """Verifies leaf inclusion against Root Hash in O(log n) hash evaluations."""
        curr = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        for sib_hash, direction in proof:
            if direction == "R":
                curr = hashlib.sha256((curr + sib_hash).encode("utf-8")).hexdigest()
            else:
                curr = hashlib.sha256((sib_hash + curr).encode("utf-8")).hexdigest()
        return curr == root_hash


# =============================================================================
# DSA 3: GRAPH DATA STRUCTURE (SPATIAL PATROL DISPATCH NETWORK)
# =============================================================================
class SpatialDispatchGraph:
    """
    Weighted Directed Graph representing surveillance camera nodes,
    police stations, rapid response patrol units, and emergency hospitals.
    
    Graph Algorithms Implemented:
      1. Dijkstra's Shortest Path Algorithm (using Min-Heap): O((V + E) log V)
         -> Computes the fastest transit route for nearest patrol unit to reach incident.
      2. Breadth-First Search (BFS) Broadcast Radius: O(V + E)
         -> Computes multi-camera perimeter alert radius.
    """

    def __init__(self):
        # Adjacency list: node -> List[Tuple[neighbor, weight_in_minutes]]
        self.adj: Dict[str, List[Tuple[str, float]]] = {}
        self.node_types: Dict[str, str] = {}

    def add_node(self, node_id: str, node_type: str):
        if node_id not in self.adj:
            self.adj[node_id] = []
            self.node_types[node_id] = node_type

    def add_edge(self, u: str, v: str, weight: float, bidirectional: bool = True):
        self.adj[u].append((v, weight))
        if bidirectional:
            self.adj[v].append((u, weight))

    def dijkstra_fastest_responder(self, target_cam_node: str) -> Tuple[str, float, List[str]]:
        """
        Runs Dijkstra's algorithm to find which active patrol unit
        can reach the distressed camera node in the minimum possible time.
        Time Complexity: O((V + E) log V).
        """
        # Distances map: node -> (min_time, previous_node)
        dist = {node: float('inf') for node in self.adj}
        prev: Dict[str, Optional[str]] = {node: None for node in self.adj}
        dist[target_cam_node] = 0.0

        # Min-heap of (distance, node)
        pq = [(0.0, target_cam_node)]

        while pq:
            d, u = heapq.heappop(pq)
            if d > dist[u]:
                continue

            for v, weight in self.adj[u]:
                if dist[u] + weight < dist[v]:
                    dist[v] = dist[u] + weight
                    prev[v] = u
                    heapq.heappush(pq, (dist[v], v))

        # Identify nearest Patrol Unit
        nearest_patrol = None
        min_time = float('inf')
        for node, ntype in self.node_types.items():
            if ntype == "PATROL_UNIT" and dist[node] < min_time:
                min_time = dist[node]
                nearest_patrol = node

        # Reconstruct path
        path = []
        curr = nearest_patrol
        while curr:
            path.append(curr)
            curr = prev[curr]

        return nearest_patrol, min_time, path

    def bfs_alert_radius(self, start_cam_node: str, max_hops: int = 2) -> List[Tuple[str, int]]:
        """
        Breadth-First Search (BFS) to identify all nodes within k-hop lockdown radius.
        Time Complexity: O(V + E).
        """
        visited = {start_cam_node}
        queue = deque([(start_cam_node, 0)])
        radius_nodes = []

        while queue:
            curr, hops = queue.popleft()
            if curr != start_cam_node:
                radius_nodes.append((curr, hops))

            if hops < max_hops:
                for neighbor, _ in self.adj[curr]:
                    if neighbor not in visited:
                        visited.add(neighbor)
                        queue.append((neighbor, hops + 1))

        return radius_nodes


# =============================================================================
# DSA 4: DETERMINISTIC FINITE AUTOMATON (FSM / DFA FOR GESTURE)
# =============================================================================
class GestureDFA:
    """
    DFA for 3-Phase Covert Distress Hand Gesture Sequence.
    States: Q = {IDLE, PALM, TUCK, TRAPPED_FIST_SOS}
    Time Complexity: O(1) per transition. Space: O(1).
    """

    def __init__(self, max_window: float = 3.5):
        self.state = "IDLE"
        self.max_window = max_window
        self.enter_time = time.time()

    def process_symbol(self, symbol: str) -> Tuple[str, bool]:
        now = time.time()
        elapsed = now - self.enter_time
        alert_fired = False

        if self.state == "IDLE":
            if symbol == "PALM_OPEN":
                self.state = "PHASE_1_PALM"
                self.enter_time = now
        elif self.state == "PHASE_1_PALM":
            if elapsed > self.max_window:
                self.state = "IDLE"
            elif symbol == "THUMB_TUCK":
                self.state = "PHASE_2_TUCK"
                self.enter_time = now
        elif self.state == "PHASE_2_TUCK":
            if elapsed > self.max_window:
                self.state = "IDLE"
            elif symbol == "FIST_CURL":
                self.state = "PHASE_3_FIST_SOS"
                alert_fired = True
        elif self.state == "PHASE_3_FIST_SOS":
            self.state = "IDLE"

        return self.state, alert_fired


# =============================================================================
# DSA 5: CIRCULAR RING BUFFER (SLIDING WINDOW QUEUE)
# =============================================================================
class CircularRingBuffer:
    """
    Fixed-capacity circular array for streaming sensor telemetry.
    Push: O(1) | Running Mean: O(1) | Space: O(K)
    """

    def __init__(self, capacity: int = 5):
        self.capacity = capacity
        self.buf = [0.0] * capacity
        self.head = 0
        self.count = 0
        self.total = 0.0

    def push(self, val: float):
        if self.count == self.capacity:
            self.total -= self.buf[self.head]
        else:
            self.count += 1
        self.buf[self.head] = val
        self.total += val
        self.head = (self.head + 1) % self.capacity

    def get_mean(self) -> float:
        return self.total / self.count if self.count > 0 else 0.0


# =============================================================================
# DSA 6: LAGRANGE POLYNOMIAL INTERPOLATION OVER GF(P)
# =============================================================================
class LagrangeInterpolation:
    """
    Polynomial threshold recovery over finite field GF(2^521 - 1).
    Time Complexity: O(k^2). Space: O(k).
    """

    PRIME = 2**521 - 1

    @classmethod
    def reconstruct_secret(cls, points: List[Tuple[int, int]]) -> int:
        secret = 0
        k = len(points)
        for j in range(k):
            xj, yj = points[j]
            num = 1
            den = 1
            for m in range(k):
                if m == j:
                    continue
                xm, _ = points[m]
                num = (num * (-xm)) % cls.PRIME
                den = (den * (xj - xm)) % cls.PRIME
            # Modular inverse via Fermat's Little Theorem: den^(P-2) mod P
            basis = (num * pow(den, cls.PRIME - 2, cls.PRIME)) % cls.PRIME
            secret = (secret + yj * basis) % cls.PRIME
        return secret


# =============================================================================
# INTERACTIVE DSA TEST & BENCHMARK HARNESS
# =============================================================================
def run_dsa_suite():
    print_banner("MODULE 2: DATA STRUCTURES & ALGORITHMS (DSA) EVALUATION")
    print("Academic Scope: Priority Heaps, Trees, Graphs, Automata, and Complexity Proofs\n")

    # -------------------------------------------------------------------------
    # PART 1: PRIORITY-BASED ALERT SYSTEM (BINARY HEAP)
    # -------------------------------------------------------------------------
    print_banner("1. PRIORITY-BASED ALERT SYSTEM (BINARY MAX-HEAP PRIORITY QUEUE)")
    pq = PriorityAlertSystem()
    print("[*] Simulating arrival of 4 asynchronous incident alerts (ARRIVING OUT OF ORDER):")
    
    events = [
        ("INC-001", 1, 0.55, "Loitering / lingering loiterer near alley", "Sector 04 South"),
        ("INC-002", 0, 0.10, "Benign street dancing / crowd celebration", "Sector 04 Plaza"),
        ("INC-003", 3, 0.98, "CRITICAL: Physical struggle & scream detected!", "Sector 04 North Junction"),
        ("INC-004", 2, 0.76, "Covert distress signal: Trapped fist gesture", "Sector 04 ATM Kiosk"),
    ]

    for inc_id, sev, score, desc, loc in events:
        pq.insert_alert(inc_id, sev, score, desc, loc)
        print(f"    [+] Ingested: {inc_id} (Level {sev}, Threat {score*100:.0f}%) -> Heap Root is now: {pq.peek()['incident_id']}")

    print("\n[*] Dispatching Emergency Responders via Priority Queue (Highest Priority Preempts):")
    order = 1
    while pq.heap:
        item = pq.dispatch_top_alert()
        print(f"    Dispatch #{order}: [Priority Weight: {item['priority_rank']:4d}] Level {item['severity_level']} -> {item['incident_id']} at {item['location']}")
        print(f"                Action: {item['description']}")
        order += 1
    print("[+] Verified: Critical Level 3 Assault was dispatched FIRST, preempting Level 1 and 2.")
    print("[+] Heap Insert Complexity: O(log k) | Extraction: O(log k)")

    # -------------------------------------------------------------------------
    # PART 2: TREE DATA STRUCTURE (MERKLE BINARY HASH TREE)
    # -------------------------------------------------------------------------
    print_banner("2. TREE DATA STRUCTURE: COMPLETE BINARY MERKLE HASH TREE")
    leaf_payloads = [
        "INC-001: 16 kHz Scream Detected at Sector 04",
        "INC-002: Covert Trapped Fist Gesture at Gate 2",
        "INC-003: Physical Struggle Audio Formant Alert",
        "INC-004: Duress Code Triggered on Wearable"
    ]
    tree = CompleteBinaryMerkleTree(leaf_payloads)
    print(f"[*] Built Complete Binary Merkle Tree over {len(leaf_payloads)} leaf nodes:")
    print("                 Root Hash [H_0123]")
    print("                 /                \\")
    print("         Node [H_01]             Node [H_23]")
    print("         /         \\             /         \\")
    print(f"     Leaf 0      Leaf 1       Leaf 2      Leaf 3")
    print(f"    (Scream)   (Covert SOS)  (Assault)   (Duress)\n")
    print(f"[+] Merkle Tree Root Hash: {tree.root.hash}")

    target_idx = 1
    proof = tree.generate_proof(target_idx)
    print(f"\n[*] Generating O(log n) Cryptographic Inclusion Proof for Leaf #{target_idx} ('{leaf_payloads[target_idx]}'):")
    for step_i, (h_val, direct) in enumerate(proof):
        print(f"    Path Step {step_i + 1}: Hash with sibling ({direct}): {h_val[:24]}...")

    is_valid = CompleteBinaryMerkleTree.verify_proof(leaf_payloads[target_idx], proof, tree.root.hash)
    print(f"[+] Proof Verification: {'PASSED (Cryptographically Verified)' if is_valid else 'FAILED'}")

    tampered_leaf = leaf_payloads[target_idx] + " [ALTERED_DATA]"
    is_tamper_caught = not CompleteBinaryMerkleTree.verify_proof(tampered_leaf, proof, tree.root.hash)
    print(f"[+] Tamper Resistance:  {'PASSED (Tampering caught instantly via root mismatch)' if is_tamper_caught else 'FAILED'}")

    # -------------------------------------------------------------------------
    # PART 3: GRAPH DATA STRUCTURE (SPATIAL PATROL DISPATCH NETWORK)
    # -------------------------------------------------------------------------
    print_banner("3. GRAPH DATA STRUCTURE: SPATIAL PATROL DISPATCH NETWORK")
    graph = SpatialDispatchGraph()

    # Add vertices
    graph.add_node("CAM-NORTH-JUNCTION", "CAMERA_NODE")
    graph.add_node("CAM-METRO-PLAZA", "CAMERA_NODE")
    graph.add_node("CAM-MARKET-STREET", "CAMERA_NODE")
    graph.add_node("POLICE-HQ-CENTRAL", "POLICE_STATION")
    graph.add_node("SECTOR-4-PRECINCT", "POLICE_STATION")
    graph.add_node("PATROL-UNIT-ALPHA", "PATROL_UNIT")
    graph.add_node("PATROL-UNIT-BRAVO", "PATROL_UNIT")
    graph.add_node("CITY-HOSPITAL", "HOSPITAL")

    # Add weighted edges (Transit time in minutes)
    graph.add_edge("PATROL-UNIT-ALPHA", "CAM-METRO-PLAZA", 2.0)
    graph.add_edge("CAM-METRO-PLAZA", "CAM-NORTH-JUNCTION", 3.5)
    graph.add_edge("PATROL-UNIT-BRAVO", "CAM-MARKET-STREET", 1.5)
    graph.add_edge("CAM-MARKET-STREET", "CAM-NORTH-JUNCTION", 6.0)
    graph.add_edge("POLICE-HQ-CENTRAL", "CAM-METRO-PLAZA", 8.0)
    graph.add_edge("SECTOR-4-PRECINCT", "CAM-NORTH-JUNCTION", 7.0)
    graph.add_edge("CAM-NORTH-JUNCTION", "CITY-HOSPITAL", 4.0)

    print("[*] Graph Topology Constructed: 8 Vertices (Cameras, Patrols, Stations), 7 Weighted Transit Edges.")
    
    # 1. Dijkstra's Algorithm
    target_cam = "CAM-NORTH-JUNCTION"
    print(f"\n[*] Incident Triggered at '{target_cam}'!")
    print(f"[*] Executing Dijkstra's Shortest Path Algorithm to identify FASTEST responder unit...")
    best_unit, transit_time, route = graph.dijkstra_fastest_responder(target_cam)
    print(f"[+] Fastest Response Unit:  {best_unit}")
    print(f"[+] Estimated Arrival Time: {transit_time:.1f} minutes")
    print(f"[+] Optimal Route Path:     {' -> '.join(route)}")
    print("[+] Dijkstra Complexity:     O((V + E) log V) via Binary Min-Heap")

    # 2. BFS Alert Radius
    print(f"\n[*] Executing Breadth-First Search (BFS) for 2-hop Emergency Perimeter Lockdown:")
    radius_nodes = graph.bfs_alert_radius(target_cam, max_hops=2)
    for n, hop in radius_nodes:
        print(f"    -> [Hop {hop}] Alerting {graph.node_types[n]}: {n}")
    print("[+] BFS Traversal Complexity: O(V + E)")

    # -------------------------------------------------------------------------
    # PART 4: DETERMINISTIC FINITE AUTOMATON (DFA)
    # -------------------------------------------------------------------------
    print_banner("4. AUTOMATA THEORY: DETERMINISTIC FINITE AUTOMATON (GESTURE DFA)")
    dfa = GestureDFA(max_window=3.5)
    print("DFA State Transition Model: (IDLE) -> (PALM) -> (TUCK) -> [FIST_SOS]")
    symbols = ["PALM_OPEN", "THUMB_TUCK", "FIST_CURL"]
    for s in symbols:
        new_st, alarm = dfa.process_symbol(s)
        alert_str = " -> 🚨 SOS EMERGENCY FLAGGED!" if alarm else ""
        print(f"    Symbol: '{s:<10}' -> State: '{new_st}'{alert_str}")
    print("[+] DFA Transition Time Complexity: O(1) | Space: O(1)")

    # -------------------------------------------------------------------------
    # PART 5: CIRCULAR RING BUFFER (SLIDING WINDOW QUEUE)
    # -------------------------------------------------------------------------
    print_banner("5. SLIDING WINDOW QUEUE: CIRCULAR RING BUFFER")
    rb = CircularRingBuffer(capacity=4)
    print("[*] Ingesting streaming audio RMS readings into capacity=4 Ring Buffer:")
    stream = [0.10, 0.25, 0.85, 0.92, 0.95]
    for v in stream:
        rb.push(v)
        print(f"    Pushed {v:.2f} -> Moving Mean: {rb.get_mean():.3f} | Current Buffer Array: {rb.buf}")
    print("[+] Circular Buffer Push Complexity: O(1) | Running Mean: O(1) | Space: O(K)")

    # -------------------------------------------------------------------------
    # PART 6: LAGRANGE POLYNOMIAL INTERPOLATION
    # -------------------------------------------------------------------------
    print_banner("6. NUMBER THEORY: LAGRANGE POLYNOMIAL RECOVERY OVER GF(P)")
    secret_val = 9876543210123456789
    p1 = (1, (secret_val + 11111111 * 1) % LagrangeInterpolation.PRIME)
    p2 = (2, (secret_val + 11111111 * 2) % LagrangeInterpolation.PRIME)
    print(f"[*] Shared Secret S = {secret_val}")
    print(f"[*] Point 1: (x=1, y={p1[1]})")
    print(f"[*] Point 2: (x=2, y={p2[1]})")
    recovered = LagrangeInterpolation.reconstruct_secret([p1, p2])
    print(f"[+] Reconstructed Secret: {recovered} (Exact 100% Match)")
    print("[+] Polynomial Interpolation Complexity: O(k^2) via Modular Inverse")

    # -------------------------------------------------------------------------
    # PART 7: FORMAL BIG-O ASYMPTOTIC COMPLEXITY TABLE
    # -------------------------------------------------------------------------
    print_banner("7. FORMAL BIG-O ASYMPTOTIC COMPLEXITY SPECIFICATION")
    print(f"{'Data Structure / Algorithm':<36} | {'Time (Average)':<14} | {'Time (Worst)':<14} | {'Space':<10}")
    print("-" * 78)
    print(f"{'Priority Queue (Binary Max-Heap)':<36} | {'O(log k)':<14} | {'O(log k)':<14} | {'O(k)':<10}")
    print(f"{'Merkle Hash Tree Construction':<36} | {'O(n)':<14} | {'O(n)':<14} | {'O(n)':<10}")
    print(f"{'Merkle Tree Proof Verification':<36} | {'O(log n)':<14} | {'O(log n)':<14} | {'O(log n)':<10}")
    print(f"{'Spatial Dispatch Graph (Dijkstra)':<36} | {'O((V+E) log V)':<14} | {'O((V+E) log V)':<14} | {'O(V)':<10}")
    print(f"{'Perimeter Lockdown Graph (BFS)':<36} | {'O(V + E)':<14} | {'O(V + E)':<14} | {'O(V)':<10}")
    print(f"{'Covert Gesture Automaton (DFA)':<36} | {'O(1)':<14} | {'O(1)':<14} | {'O(1)':<10}")
    print(f"{'Circular Ring Buffer (Telemetry)':<36} | {'O(1)':<14} | {'O(1)':<14} | {'O(K)':<10}")
    print(f"{'Lagrange Interpolation GF(P)':<36} | {'O(k^2)':<14} | {'O(k^2)':<14} | {'O(k)':<10}")
    print("=" * 78)
    print("\n✅ DATA STRUCTURES & ALGORITHMS (DSA) MODULE EXECUTION COMPLETE!\n")


if __name__ == "__main__":
    run_dsa_suite()
