"""Joint habitable train/corrected ground archive lineage (distinct schema4)."""
SCHEMA=4
FIXTURE='joint_habitable_train_ground_v1'
CHUNKS=210
LANDINGS=27
SABLE_OVERLAP=3
FOREIGN_OVERLAP=3
# Actual post-stop capture 51600866714 job159489002613; both native proofs passed.
# All 24 historical hold pairs; no additional projected regions observed.
INVENTORY_RUN='51600866714'
INVENTORY_SOURCE='4f2904f898e99c04beef3eaab08dfc52def026fd'
SEED_MASKS={'hold':0xff3f3ff,'slot':0x010a000,'region_dir':0x010a000,'slot_dir':0}
COLD_MASKS=dict(SEED_MASKS)
SEED_FILES=161
COLD_FILES=182
SEED_DIRS=60
COLD_DIRS=60
COLD_MARKERS_SHA256='cc00966c22dff5d9cb33e6ccd97bddb79786e2ff25b9a83a6aebde21f67069ba'
