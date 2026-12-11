"""Loads and validates P2 Revenue Innovation Packs from `migration-packs/`."""

import json
from pathlib import Path

from telco_rise.schemas.innovation import InnovationPack

DEFAULT_PACKS_DIR = Path("migration-packs")


def list_innovation_packs(packs_dir: Path = DEFAULT_PACKS_DIR) -> list[InnovationPack]:
    """Load and validate all InnovationPack definitions under `migration-packs/`."""
    if not packs_dir.is_dir():
        return []
    packs: list[InnovationPack] = []
    for pack_file in sorted(packs_dir.glob("*/pack.json")):
        payload = json.loads(pack_file.read_text(encoding="utf-8"))
        packs.append(InnovationPack.model_validate(payload))
    return packs


def get_innovation_pack(
    pack_id: str,
    packs_dir: Path = DEFAULT_PACKS_DIR,
) -> InnovationPack:
    """Retrieve a single InnovationPack by `pack_id`."""
    for pack in list_innovation_packs(packs_dir):
        if pack.pack_id == pack_id:
            return pack
    raise KeyError(f"Innovation pack not found: {pack_id}")
