
"""Section 2 - stage 5b - stable parcel sharding."""

from __future__ import annotations

import hashlib


def shard_key(parcel_id: str) -> str:
    # Use the complete parcel ID to distribute parcels more evenly.
    return parcel_id


def shard_of(key: str, n: int) -> int:
    # Use a deterministic hash shared by all worker processes.
    digest = hashlib.sha256(key.encode("utf-8")).digest()
    stable_hash = int.from_bytes(digest[:8], byteorder="big")
    return stable_hash % n
