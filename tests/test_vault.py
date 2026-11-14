"""
Unit Tests for Cryptographic Vault, Shamir Secret Sharing & Merkle Ledger
"""

import sys
import unittest
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from aegis.vault.cipher import AesGcmVault
from aegis.vault.merkle_ledger import MerkleLedger
from aegis.vault.shamir import ShamirSecretSharing


class TestVaultSecurity(unittest.TestCase):
    def setUp(self):
        self.vault = AesGcmVault()
        self.shamir = ShamirSecretSharing()
        self.ledger = MerkleLedger()

    def test_aes_gcm_seal_and_open(self):
        key = self.vault.generate_master_key()
        plaintext = b"AEGIS_SECRET_SURVEILLANCE_EVIDENCE_CLIP_30FPS"
        metadata = {"incident_id": "INC-TEST-99", "severity": "3"}

        sealed = self.vault.seal_evidence(key, plaintext, metadata)
        self.assertEqual(len(sealed.auth_tag), 16)
        self.assertNotEqual(sealed.ciphertext, plaintext)

        decrypted = self.vault.open_evidence(key, sealed)
        self.assertEqual(decrypted, plaintext)

    def test_shamir_quorum_and_single_share_failure(self):
        secret = self.vault.generate_master_key()
        shares = self.shamir.split_secret(secret, threshold=2, total_shares=3)

        # 1 share must fail
        with self.assertRaises(ValueError):
            self.shamir.reconstruct_secret([shares[0]])

        # Any 2 shares must successfully recover the exact 256-bit secret
        recovered_1_2 = self.shamir.reconstruct_secret([shares[0], shares[1]])
        self.assertEqual(recovered_1_2, secret)

        recovered_2_3 = self.shamir.reconstruct_secret([shares[1], shares[2]])
        self.assertEqual(recovered_2_3, secret)

        recovered_1_3 = self.shamir.reconstruct_secret([shares[0], shares[2]])
        self.assertEqual(recovered_1_3, secret)

    def test_merkle_ledger_tamper_detection(self):
        b1 = self.ledger.record_event("SEALED", "INC-01", b"PAYLOAD_1")
        b2 = self.ledger.record_event("SEALED", "INC-02", b"PAYLOAD_2")

        valid, msg = self.ledger.verify_integrity()
        self.assertTrue(valid)

        # Tamper with block payload
        b1.payload_hash = "0" * 64
        valid_after, error_msg = self.ledger.verify_integrity()
        self.assertFalse(valid_after)
        self.assertIn("TAMPER DETECTED", error_msg)


if __name__ == "__main__":
    unittest.main()
