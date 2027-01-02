import json
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from ring_ring import roll_dice

SPELLS_PATH = Path(__file__).parent.parent / "Lists" / "AlphaBetaGam.json"
with open(SPELLS_PATH, "r", encoding="utf-8") as f:
    SPELLS: dict[str, Any] = json.load(f)


@dataclass
class Unit:
    name: str
    ac: int
    max_hp: int
    hp: int
    actions: list[dict[str, Any]]
    is_player: bool = False
    traits: list[dict[str, Any]] = field(default_factory=list)
    statuses: dict[str, dict[str, Any]] = field(default_factory=dict)
    ality: dict[str, Any] = field(default_factory=dict)
    speed: int = 30
    damage_immunities: list[str] = field(default_factory=list)
    damage_resistances: list[str] = field(default_factory=list)
    condition_immunities: list[str] = field(default_factory=list)
    ability_mods: dict[str, int] = field(default_factory=dict)
    spell_slots: dict[str, int] = field(default_factory=dict)
    spell_save_dc: int = 10

    @property
    def dex_mod(self) -> int:
        return self.ability_mods.get("dex", 0)

    @property
    def is_alive(self) -> bool:
        return self.hp > 0

    @classmethod
    def from_json(
        cls,
        data: dict[str, Any],
        is_player: bool = False,
        roll_hp: bool = False,
    ) -> "Unit":
        hp_info = data["hit_points"]
        if roll_hp:
            max_hp = roll_dice(hp_info["dice"], hp_info["amount"], hp_info["modifier"])
        else:
            max_hp = hp_info["average"]

        # Copy ality so each spawned unit gets its own instance
        ality = dict(data.get("ality", {}))
        tags = set(ality.get("tags", []))

        # Lock mixed units (e.g., Goblin) to EITHER ranged OR melee for this match
        if ality.get("range_pref") == "any" or ("ranged" in tags and "melee" in tags):
            ality["range_pref"] = random.choice(["ranged", "melee"])

        speed_info = data.get("speed", {})
        speed = max(speed_info.values()) if isinstance(speed_info, dict) and speed_info else 30

        ability_mods = {
            stat: info["modifier"]
            for stat, info in data.get("ability_scores", {}).items()
        }

        spell_slots = dict(data.get("spell_slots", {}))
        spell_save_dc = data.get("spell_save_dc", 10)
        actions = [dict(a) for a in data.get("actions", [])]

        for spell_id in data.get("spells", []):
            spell = SPELLS.get(spell_id)
            if not spell:
                continue

            action_dict = dict(spell)
            action_dict["spell_id"] = spell_id

            # Stamp caster's DC onto save-based spells (e.g., Pacify Person)
            if action_dict.get("save") and "dc" not in action_dict["save"]:
                action_dict["save"] = {
                    **action_dict["save"],
                    "dc": spell_save_dc,
                }

            actions.append(action_dict)

        return cls(
            name=data["name"],
            ac=data["armor_class"]["value"],
            max_hp=max_hp,
            hp=max_hp,
            actions=actions,
            is_player=is_player,
            traits=data.get("traits", []),
            ality=ality,
            speed=speed,
            damage_immunities=data.get("damage_immunities", []),
            damage_resistances=data.get("damage_resistances", []),
            condition_immunities=data.get("condition_immunities", []),
            ability_mods=ability_mods,
            spell_slots=spell_slots,
            spell_save_dc=spell_save_dc,
        )