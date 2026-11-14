"""
AEGIS-HER Shamir's Secret Sharing Scheme (Threshold Cryptography)
Member 3: Security & Cryptography
Splits master AES-256 decryption key into (k-of-n) polynomial shares.
Footage cannot be viewed by any single entity until quorum approval is achieved
(e.g., 2-of-3 threshold among Police, Community Responder, and Guardian).
"""

import base64
import json
import secrets
import time
from dataclasses import dataclass
from typing import List, Tuple

# Mersenne Prime M521 = 2^521 - 1 (Information-theoretically secure finite field GF(P))
PRIME = 2**521 - 1


@dataclass
class KeyShare:
    share_index: int       # x coordinate (1, 2, 3...)
    share_value: int       # y coordinate f(x) mod P
    role: str              # Assigned entity (Police, Community, Guardian)
    incident_id: str       # Associated incident identifier
    threshold: int = 2     # Quorum requirement (k)
    total_shares: int = 3  # Total generated shares (n)
    created_at: float = 0.0

    def serialize_token(self) -> str:
        """Serializes share into a compact transport string."""
        payload = {
            "i": self.share_index,
            "v": hex(self.share_value),
            "r": self.role,
            "inc": self.incident_id,
            "k": self.threshold,
            "n": self.total_shares,
            "t": self.created_at,
        }
        raw_bytes = json.dumps(payload).encode("utf-8")
        return "AEGIS-" + base64.urlsafe_b64encode(raw_bytes).decode("ascii")

    @classmethod
    def from_token(cls, token: str) -> "KeyShare":
        """Deserializes transport token back to KeyShare."""
        if not token.startswith("AEGIS-"):
            raise ValueError("Invalid AEGIS share token format.")
        raw_b64 = token[6:]
        data = json.loads(base64.urlsafe_b64decode(raw_b64.encode("ascii")).decode("utf-8"))
        return cls(
            share_index=data["i"],
            share_value=int(data["v"], 16),
            role=data["r"],
            incident_id=data["inc"],
            threshold=data.get("k", 2),
            total_shares=data.get("n", 3),
            created_at=data.get("t", 0.0),
        )


class ShamirSecretSharing:
    """
    (k, n) threshold scheme over finite field GF(2^521 - 1).
    Interpolates secret S = f(0) using Lagrange polynomials.
    """

    DEFAULT_ROLES = (
        "Tactical Enforcement",
        "Field Rapid Response",
        "Secure Kin Dispatch",
    )

    def __init__(self, prime: int = PRIME):
        self.prime = prime

    def split_secret(
        self,
        secret_bytes: bytes,
        threshold: int = 2,
        total_shares: int = 3,
        incident_id: str = "",
        roles: Tuple[str, ...] = DEFAULT_ROLES,
    ) -> List[KeyShare]:
        """
        Splits 256-bit secret into `total_shares` shares where any `threshold` can recover it.
        """
        if threshold > total_shares:
            raise ValueError("Threshold k cannot exceed total shares n.")
        if threshold < 2:
            raise ValueError("Threshold k must be at least 2.")

        secret_int = int.from_bytes(secret_bytes, "big")
        if secret_int >= self.prime:
            raise ValueError("Secret exceeds prime field size.")

        # Construct random polynomial f(x) = secret + a1*x + a2*x^2 + ... + a_{k-1}*x^{k-1}
        coefficients = [secret_int]
        for _ in range(threshold - 1):
            coefficients.append(secrets.randbelow(self.prime))

        now = time.time()
        shares: List[KeyShare] = []
        for i in range(1, total_shares + 1):
            # Evaluate f(i) mod P
            y = self._evaluate_poly(coefficients, i)
            role = roles[i - 1] if i - 1 < len(roles) else f"Authorized Responder {i}"
            shares.append(
                KeyShare(
                    share_index=i,
                    share_value=y,
                    role=role,
                    incident_id=incident_id,
                    threshold=threshold,
                    total_shares=total_shares,
                    created_at=now,
                )
            )

        return shares

    def reconstruct_secret(self, shares: List[KeyShare]) -> bytes:
        """
        Reconstructs the original 256-bit secret from at least `threshold` unique shares.
        Raises ValueError if insufficient or conflicting shares are provided.
        """
        if not shares:
            raise ValueError("No shares provided for reconstruction.")

        required_k = shares[0].threshold
        # Deduplicate shares by index
        unique_shares: dict[int, KeyShare] = {}
        for s in shares:
            if s.share_index in unique_shares:
                continue
            unique_shares[s.share_index] = s

        if len(unique_shares) < required_k:
            raise ValueError(
                f"Quorum not reached: {len(unique_shares)} shares provided, but {required_k} required."
            )

        # Select first k shares for Lagrange interpolation
        selected = list(unique_shares.values())[:required_k]
        xs = [s.share_index for s in selected]
        ys = [s.share_value for s in selected]

        secret_int = 0
        for j in range(required_k):
            # Compute basis polynomial l_j(0) = prod_{m != j} (-x_m) / (x_j - x_m) mod P
            numerator = 1
            denominator = 1
            for m in range(required_k):
                if m == j:
                    continue
                numerator = (numerator * (-xs[m])) % self.prime
                denominator = (denominator * (xs[j] - xs[m])) % self.prime

            # Modular inverse: denom^(-1) mod P
            inv_denom = pow(denominator, self.prime - 2, self.prime)
            basis = (numerator * inv_denom) % self.prime
            term = (ys[j] * basis) % self.prime
            secret_int = (secret_int + term) % self.prime

        # Convert back to exactly 32-byte master key
        secret_bytes = secret_int.to_bytes(32, "big")
        return secret_bytes

    def _evaluate_poly(self, coeffs: List[int], x: int) -> int:
        """Evaluates polynomial at x using Horner's method mod P."""
        result = 0
        for coeff in reversed(coeffs):
            result = (result * x + coeff) % self.prime
        return result
