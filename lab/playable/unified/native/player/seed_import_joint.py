"""Explicit source-lineage schema4 reader; not wired into any owner or launcher."""
import seed_import11 as historical
from joint_export_contract import SCHEMA
Refused=historical.Refused
def proof_receipt(proof,expected):
    return historical.proof_receipt(proof,expected,schema=SCHEMA)
def extract_seed(archive,proof,world,expected):
    return historical.extract_seed(archive,proof,world,expected,schema=SCHEMA)
