"""Store Xray source fingerprints in bounded Jira Test Set properties."""

from base64 import b64decode, b64encode
from hashlib import sha256
import json


SNAPSHOT = "qe-xray-sources-v1"
PROPERTY_LIMIT = 32768
# Base64 uses 32,000 ASCII bytes for a full block, leaving room for JSON.
BLOCK_BYTES = 24000


def block_value(data):
    return {"data": b64encode(data).decode("ascii")}


def check_capacity():
    # Bound the largest possible request before any mutation, including when
    # the IDs of newly created Tests are not known yet.
    largest = block_value(bytes(BLOCK_BYTES))
    if BLOCK_BYTES <= 0 or len(json.dumps(largest).encode()) > PROPERTY_LIMIT:
        raise ValueError("Xray snapshot block exceeds Jira property capacity")


def property_path(set_id):
    return f"/rest/api/3/issue/{set_id}/properties/{SNAPSHOT}"


def load_snapshot(jira, test_set):
    root = ((test_set or {}).get("properties") or {}).get(SNAPSHOT, {"tests": {}})
    if not isinstance(root, dict):
        raise ValueError("Invalid Xray snapshot property")
    slot = None
    if "tests" in root:
        tests = root["tests"]
    else:
        slot, count = root.get("slot"), root.get("blocks")
        if (slot not in ("a", "b") or type(count) is not int or count < 1
                or not isinstance(root.get("sha256"), str)):
            raise ValueError("Invalid Xray snapshot index")
        path = property_path(test_set["id"])
        data = bytearray()
        for index in range(count):
            value = jira.call("GET", f"{path}-{slot}-{index}")["value"]
            data.extend(b64decode(value["data"], validate=True))
        if sha256(data).hexdigest() != root["sha256"]:
            raise ValueError("Xray snapshot checksum mismatch; refusing to synchronize")
        tests = json.loads(data)["tests"]
    if not isinstance(tests, dict) or not all(isinstance(v, str) for v in tests.values()):
        raise ValueError("Invalid Xray fingerprint map")
    return tests, slot


def save_snapshot(jira, set_id, previous, snapshot, previous_slot):
    if snapshot == previous:
        return
    path = property_path(set_id)
    root = {"tests": snapshot}
    data = json.dumps(root, sort_keys=True).encode("utf-8")
    if len(data) > PROPERTY_LIMIT:
        # Stage in the inactive slot. Only the last PUT publishes the new
        # snapshot, and subsequent runs can reuse the two sets of keys.
        slot = "b" if previous_slot == "a" else "a"
        offsets = range(0, len(data), BLOCK_BYTES)
        for index, start in enumerate(offsets):
            jira.call("PUT", f"{path}-{slot}-{index}", block_value(data[start:start + BLOCK_BYTES]))
        root = {"slot": slot, "blocks": len(offsets), "sha256": sha256(data).hexdigest()}
    jira.call("PUT", path, root)
