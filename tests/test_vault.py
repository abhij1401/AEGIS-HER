
import pytest

from aegis.vault.cipher import AesGcmVault
from aegis.vault.shamir import ShamirSecretSharing, KeyShare
from aegis.vault.merkle_ledger import MerkleLedger
from aegis.vault.bystander_blur import (
    BystanderPrivacyFilter,
    BoundingBox,
)


# ==========================================
# 1. AES-GCM VAULT TESTS
# ==========================================

@pytest.fixture
def vault():
    return AesGcmVault()


@pytest.fixture
def master_key(vault):
    return vault.generate_master_key()


def test_generate_master_key(vault):
    key = vault.generate_master_key()

    assert isinstance(key, bytes)
    assert len(key) == 32


def test_seal_and_open_evidence(vault, master_key):
    plaintext = b"AEGIS-HER emergency evidence"

    metadata = {
        "incident_id": "INC-001",
        "node_id": "NODE-01",
        "timestamp": "1700000000"
    }

    sealed = vault.seal_evidence(
        master_key, plaintext, metadata
    )

    recovered = vault.open_evidence(master_key, sealed)

    assert recovered == plaintext
    assert sealed.incident_id == "INC-001"
    assert len(sealed.nonce) == 12
    assert len(sealed.auth_tag) == 16


def test_invalid_key_length(vault):
    with pytest.raises(ValueError):
        vault.seal_evidence(
            b"short-key",
            b"test evidence",
            {}
        )


def test_wrong_key_rejected(vault, master_key):
    sealed = vault.seal_evidence(
        master_key,
        b"confidential evidence",
        {"incident_id": "INC-002"}
    )

    wrong_key = vault.generate_master_key()

    with pytest.raises(Exception):
        vault.open_evidence(wrong_key, sealed)


def test_modified_ciphertext_rejected(vault, master_key):
    sealed = vault.seal_evidence(
        master_key,
        b"important evidence",
        {"incident_id": "INC-003"}
    )

    from dataclasses import replace

    modified = replace(
        sealed,
        ciphertext=bytes([sealed.ciphertext[0] ^ 1])
                    + sealed.ciphertext[1:]
    )

    with pytest.raises(Exception):
        vault.open_evidence(master_key, modified)


def test_evidence_serialization(vault, master_key):
    sealed = vault.seal_evidence(
        master_key,
        b"serialization test",
        {"incident_id": "INC-004"}
    )

    result = sealed.to_dict()

    assert result["incident_id"] == "INC-004"
    assert "ciphertext_hex" in result
    assert "nonce_hex" in result
    assert "auth_tag_hex" in result


# ==========================================
# 2. SHAMIR SECRET SHARING TESTS
# ==========================================

@pytest.fixture
def shamir():
    return ShamirSecretSharing()


def test_split_secret(shamir, master_key):
    shares = shamir.split_secret(
        master_key,
        threshold=2,
        total_shares=3,
        incident_id="INC-100"
    )

    assert len(shares) == 3
    assert all(isinstance(s, KeyShare) for s in shares)
    assert [s.share_index for s in shares] == [1, 2, 3]


def test_reconstruct_with_two_shares(shamir, master_key):
    shares = shamir.split_secret(
        master_key,
        threshold=2,
        total_shares=3
    )

    recovered = shamir.reconstruct_secret(shares[:2])

    assert recovered == master_key


def test_reconstruct_with_all_shares(shamir, master_key):
    shares = shamir.split_secret(
        master_key,
        threshold=2,
        total_shares=3
    )

    recovered = shamir.reconstruct_secret(shares)

    assert recovered == master_key


def test_insufficient_shares_rejected(shamir, master_key):
    shares = shamir.split_secret(
        master_key,
        threshold=2,
        total_shares=3
    )

    with pytest.raises(ValueError):
        shamir.reconstruct_secret(shares[:1])


def test_empty_shares_rejected(shamir):
    with pytest.raises(ValueError):
        shamir.reconstruct_secret([])


def test_invalid_threshold_rejected(shamir, master_key):
    with pytest.raises(ValueError):
        shamir.split_secret(
            master_key,
            threshold=4,
            total_shares=3
        )


def test_share_token_serialization(shamir, master_key):
    shares = shamir.split_secret(
        master_key,
        threshold=2,
        total_shares=3,
        incident_id="INC-200"
    )

    token = shares[0].serialize_token()
    restored = KeyShare.from_token(token)

    assert restored.share_index == shares[0].share_index
    assert restored.share_value == shares[0].share_value
    assert restored.incident_id == "INC-200"


def test_invalid_share_token():
    with pytest.raises(ValueError):
        KeyShare.from_token("INVALID-TOKEN")


# ==========================================
# 3. MERKLE LEDGER TESTS
# ==========================================

@pytest.fixture
def ledger():
    return MerkleLedger()


def test_genesis_block(ledger):
    assert len(ledger.chain) == 1
    assert ledger.chain[0].event_type == "GENESIS"
    assert ledger.chain[0].index == 0


def test_record_event(ledger):
    block = ledger.record_event(
        event_type="INCIDENT_SEALED",
        incident_id="INC-300",
        payload_data=b"evidence data"
    )

    assert block.index == 1
    assert block.event_type == "INCIDENT_SEALED"
    assert block.incident_id == "INC-300"


def test_block_hash_linking(ledger):
    first = ledger.record_event(
        "INCIDENT_SEALED",
        "INC-301",
        b"evidence one"
    )

    second = ledger.record_event(
        "EVIDENCE_UNLOCKED",
        "INC-301",
        b"evidence two"
    )

    assert second.prev_hash == first.block_hash
    assert second.index == first.index + 1


def test_integrity_verification(ledger):
    ledger.record_event(
        "INCIDENT_SEALED",
        "INC-302",
        b"evidence"
    )

    valid, message = ledger.verify_integrity()

    assert valid is True
    assert "Integrity verified" in message


def test_tampering_detection(ledger):
    block = ledger.record_event(
        "INCIDENT_SEALED",
        "INC-303",
        b"original evidence"
    )

    block.metadata["tampered"] = True

    valid, message = ledger.verify_integrity()

    assert valid is False
    assert "TAMPER DETECTED" in message


def test_merkle_root(ledger):
    ledger.record_event(
        "INCIDENT_SEALED",
        "INC-304",
        b"evidence one"
    )

    ledger.record_event(
        "EVIDENCE_UNLOCKED",
        "INC-304",
        b"evidence two"
    )

    root = ledger.compute_merkle_root()

    assert isinstance(root, str)
    assert len(root) == 64


def test_empty_merkle_root(ledger):
    assert ledger.compute_merkle_root([]) == "0" * 64


# ==========================================
# 4. BYSTANDER PRIVACY FILTER TESTS
# ==========================================

@pytest.fixture
def privacy_filter():
    return BystanderPrivacyFilter()


def test_redact_frame(privacy_filter):
    frame = bytes(range(256)) * 4

    boxes = [
        BoundingBox(10, 10, 5, 5, "bystander"),
        BoundingBox(30, 30, 5, 5, "victim")
    ]

    blurred, proof = privacy_filter.redact_frame(
        frame,
        boxes,
        "INC-400",
        1700000000.0
    )

    assert isinstance(blurred, bytes)
    assert len(blurred) == len(frame)
    assert proof.incident_id == "INC-400"


def test_bystander_mask_recorded(privacy_filter):
    frame = b"A" * 1024

    boxes = [
        BoundingBox(5, 5, 10, 10, "bystander")
    ]

    blurred, proof = privacy_filter.redact_frame(
        frame,
        boxes,
        "INC-401",
        1700000000.0
    )

    assert len(proof.bystander_mask_polygons) == 1
    assert proof.bystander_mask_polygons[0]["w"] == 10


def test_redaction_changes_frame(privacy_filter):
    frame = b"A" * 1024

    boxes = [
        BoundingBox(2, 2, 10, 10, "bystander")
    ]

    blurred, proof = privacy_filter.redact_frame(
        frame,
        boxes,
        "INC-402",
        1700000000.0
    )

    assert blurred != frame


def test_proof_verification(privacy_filter):
    frame = b"B" * 1024

    boxes = [
        BoundingBox(2, 2, 10, 10, "bystander")
    ]

    blurred, proof = privacy_filter.redact_frame(
        frame,
        boxes,
        "INC-403",
        1700000000.0
    )

    valid, message = privacy_filter.verify_proof(
        proof,
        blurred
    )

    assert valid is True
    assert "PROOF VERIFIED" in message


def test_modified_redacted_frame_rejected(privacy_filter):
    frame = b"C" * 1024

    boxes = [
        BoundingBox(2, 2, 10, 10, "bystander")
    ]

    blurred, proof = privacy_filter.redact_frame(
        frame,
        boxes,
        "INC-404",
        1700000000.0
    )

    modified = b"X" + blurred[1:]

    valid, message = privacy_filter.verify_proof(
        proof,
        modified
    )

    assert valid is False
    assert "VERIFICATION FAILED" in message
