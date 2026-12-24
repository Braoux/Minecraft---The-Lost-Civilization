"""Explicit schema5 64 RPM import, not selected by any active owner or launcher."""
import seed_import11 as historical
from ground64_export_contract import SCHEMA
Refused=historical.Refused
def proof_receipt(proof,expected):
    return historical.proof_receipt(proof,expected,schema=SCHEMA)
def extract_seed(archive,proof,world,expected):
    return historical.extract_seed(archive,proof,world,expected,schema=SCHEMA)
