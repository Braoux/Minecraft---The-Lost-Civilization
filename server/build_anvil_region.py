"""Pure additive candidate builder for Anvil region bytes. Never reads or writes a world."""
from dataclasses import dataclass

SECTOR = 4096
HEADER = 2 * SECTOR
MAX_BYTES = 64 * 1024 * 1024
MAX_SLOTS = 128
SELECTED_CODECS = {1, 2, 3}


@dataclass(frozen=True)
class Record:
    start: int
    count: int
    size: int
    codec: int
    timestamp: int


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def parse_region(value):
    require(type(value) is bytes and HEADER <= len(value) <= MAX_BYTES and len(value) % SECTOR == 0,
            "region-size")
    records, ranges = {}, []
    for slot in range(1024):
        offset = 4 * slot
        location = int.from_bytes(value[offset:offset + 4], "big")
        timestamp = int.from_bytes(value[SECTOR + offset:SECTOR + offset + 4], "big")
        require(bool(location) == bool(timestamp), "orphan-header")
        if not location:
            continue
        start, count = location >> 8, location & 255
        require(start >= 2 and count and start + count <= len(value) // SECTOR, "invalid-location")
        ranges.append((start, start + count))
        head = start * SECTOR
        length = int.from_bytes(value[head:head + 4], "big")
        require(1 <= length <= count * SECTOR - 4, "record-framing")
        codec = value[head + 4]
        require(not codec & 128 or length == 1, "external-record-framing")
        records[slot] = Record(start, count, 4 + length, codec, timestamp)
    ranges.sort()
    require(not any(a[1] > b[0] for a, b in zip(ranges, ranges[1:])), "overlapping-sectors")
    return records


def build_region(base, donor, slots, *, validator):
    """validator(slot, codec, payload, timestamp) must explicitly return True.

    It is the caller's independent responsibility to verify decompressed NBT,
    scope and provenance. This function attests only byte layout and preservation.
    """
    require(callable(validator), "external-validator-required")
    require(type(slots) in (tuple, list) and 1 <= len(slots) <= MAX_SLOTS
            and all(type(slot) is int and 0 <= slot < 1024 for slot in slots)
            and len(set(slots)) == len(slots), "slot-selection")
    base = bytes(HEADER) if base is None else base
    old, source = parse_region(base), parse_region(donor)
    selected = sorted(slots)
    require(not set(selected) & old.keys(), "base-slot-occupied")
    require(set(selected) <= source.keys(), "donor-slot-missing")
    require(all(source[slot].codec in SELECTED_CODECS for slot in selected), "selected-codec-unsupported")
    require(all(source[slot].size > 5 for slot in selected), "selected-payload-empty")
    size = len(base) + sum(((source[s].size + SECTOR - 1) // SECTOR) * SECTOR for s in selected)
    require(size <= MAX_BYTES, "output-size")

    records = []
    for slot in selected:
        record = source[slot]
        start = record.start * SECTOR
        raw = donor[start:start + record.size]
        require(validator(slot, record.codec, raw[5:], record.timestamp) is True, "external-validation-refused")
        records.append((slot, raw, record.timestamp))

    candidate = bytearray(base)
    writes = set()
    for slot, raw, timestamp in records:
        start = len(candidate) // SECTOR
        count = (len(raw) + SECTOR - 1) // SECTOR
        offset = 4 * slot
        candidate[offset:offset + 4] = ((start << 8) | count).to_bytes(4, "big")
        candidate[SECTOR + offset:SECTOR + offset + 4] = timestamp.to_bytes(4, "big")
        writes.update((offset, SECTOR + offset))
        candidate.extend(raw)
        candidate.extend(bytes(count * SECTOR - len(raw)))

    output = bytes(candidate)
    final = parse_region(output)
    require(final.keys() == old.keys() | set(selected) and all(final[s] == r for s, r in old.items()),
            "candidate-record-preservation")
    # Prove byte-for-byte preservation including base padding and unallocated data.
    previous = 0
    for offset in sorted(writes):
        require(output[previous:offset] == base[previous:offset], "candidate-base-preservation")
        previous = offset + 4
    require(output[previous:len(base)] == base[previous:], "candidate-base-preservation")
    for slot, raw, timestamp in records:
        record = final[slot]
        start = record.start * SECTOR
        require(record.timestamp == timestamp and output[start:start + record.size] == raw
                and not any(output[start + record.size:start + record.count * SECTOR]), "candidate-copy")
    return output
