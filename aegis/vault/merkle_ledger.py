"""
AEGIS-HER Cryptographic Merkle Ledger & Hash-Chained Audit Trail
Member 3: Security & Cryptography
Maintains an immutable chain-of-custody ledger for court admissibility
under Section 65B of the Indian Evidence Act.
Ensures any alteration, truncation, or deletion of evidence is mathematically caught.
"""

import hashlib
import json
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class AuditBlock:
    index: int
    prev_hash: str
    timestamp: float
    event_type: str        # e.g., 'INCIDENT_SEALED', 'KEY_QUORUM_APPROVAL', 'EVIDENCE_UNLOCKED'
    incident_id: str
    payload_hash: str      # SHA-256 of the sealed ciphertext or proof payload
    metadata: Dict[str, Any]
    block_hash: str = ""

    def calculate_hash(self) -> str:
        """Computes SHA-256 hash over all canonical block fields."""
        canonical_str = (
            f"{self.index}|{self.prev_hash}|{self.timestamp:.6f}|"
            f"{self.event_type}|{self.incident_id}|{self.payload_hash}|"
            f"{json.dumps(self.metadata, sort_keys=True)}"
        )
        return hashlib.sha256(canonical_str.encode("utf-8")).hexdigest()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "index": self.index,
            "prev_hash": self.prev_hash,
            "timestamp": self.timestamp,
            "event_type": self.event_type,
            "incident_id": self.incident_id,
            "payload_hash": self.payload_hash,
            "metadata": self.metadata,
            "block_hash": self.block_hash,
        }


class MerkleLedger:
    """
    Append-only evidence ledger featuring SHA-256 linear hash chaining
    and Merkle root generation across incident batches.
    """

    GENESIS_PREV_HASH = "0" * 64

    def __init__(self):
        self.chain: List[AuditBlock] = []
        self._init_genesis()

    def _init_genesis(self):
        """Creates immutable Genesis Block."""
        genesis = AuditBlock(
            index=0,
            prev_hash=self.GENESIS_PREV_HASH,
            timestamp=1700000000.0,
            event_type="GENESIS",
            incident_id="SYSTEM-ROOT",
            payload_hash=hashlib.sha256(b"AEGIS-HER GENESIS ROOT").hexdigest(),
            metadata={"system": "AEGIS-HER Court Admissible Ledger v1.0"},
        )
        genesis.block_hash = genesis.calculate_hash()
        self.chain.append(genesis)

    def record_event(
        self,
        event_type: str,
        incident_id: str,
        payload_data: bytes,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> AuditBlock:
        """
        Appends a new cryptographically bound audit block to the chain.
        """
        prev_block = self.chain[-1]
        payload_hash = hashlib.sha256(payload_data).hexdigest()
        now = time.time()

        block = AuditBlock(
            index=len(self.chain),
            prev_hash=prev_block.block_hash,
            timestamp=now,
            event_type=event_type,
            incident_id=incident_id,
            payload_hash=payload_hash,
            metadata=metadata or {},
        )
        block.block_hash = block.calculate_hash()
        self.chain.append(block)
        return block

    def compute_merkle_root(self, blocks: Optional[List[AuditBlock]] = None) -> str:
        """
        Calculates cryptographic Merkle Tree Root over specified blocks (or entire chain).
        """
        target_blocks = blocks if blocks is not None else self.chain
        if not target_blocks:
            return "0" * 64

        current_layer = [b.block_hash for b in target_blocks]

        while len(current_layer) > 1:
            next_layer = []
            for i in range(0, len(current_layer), 2):
                left = current_layer[i]
                right = current_layer[i + 1] if i + 1 < len(current_layer) else left
                combined = left + right
                parent_hash = hashlib.sha256(combined.encode("utf-8")).hexdigest()
                next_layer.append(parent_hash)
            current_layer = next_layer

        return current_layer[0]

    def verify_integrity(self) -> Tuple[bool, Optional[str]]:
        """
        Validates entire ledger from Genesis to Head.
        Returns:
            (True, "All blocks verified") if intact, or
            (False, "Tampering detected at block #X...") if any byte was altered.
        """
        if not self.chain:
            return False, "Ledger is empty."

        # Verify Genesis
        if self.chain[0].prev_hash != self.GENESIS_PREV_HASH:
            return False, "Genesis block prev_hash corrupted."
        if self.chain[0].block_hash != self.chain[0].calculate_hash():
            return False, "Genesis block payload hash mismatch."

        # Verify Sequential Chaining
        for i in range(1, len(self.chain)):
            curr = self.chain[i]
            prev = self.chain[i - 1]

            # Check linear chain linkage
            if curr.prev_hash != prev.block_hash:
                return (
                    False,
                    f"BROKEN CHAIN: Block #{curr.index} prev_hash does not match Block #{prev.index} hash!",
                )

            # Check internal payload tamper resistance
            recalculated = curr.calculate_hash()
            if curr.block_hash != recalculated:
                return (
                    False,
                    f"TAMPER DETECTED: Block #{curr.index} payload has been altered! "
                    f"Recorded: {curr.block_hash[:12]}... vs Recalculated: {recalculated[:12]}...",
                )

        return True, f"Integrity verified: {len(self.chain)} blocks intact. Zero tampering detected."
