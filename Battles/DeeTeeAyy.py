import random
from dataclasses import dataclass, field
from typing import Any
from .ring_ring import roll_dice


@dataclass
class Unit:
    name: str
    ac: int
    max_hp: int
    hp: int
    dex_mod: int
    actions: list[dict[str, Any]]
    is_player: bool = False
    speed: int = 30
    traits: list[dict[str, Any]] = field(default_factory=list)
    statuses: dict[str, dict[str, Any]] = field(default_factory=dict)
    ality: dict[str, Any] = field(default_factory=dict)
    damage_resistances: set[str] = field(default_factory=set)
    damage_immunities: set[str] = field(default_factory=set)
    condition_immunities: set[str] = field(default_factory=set)
    
    
    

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

        return cls(
            name=data["name"],
            ac=data["armor_class"]["value"],
            max_hp=max_hp,
            hp=max_hp,
            dex_mod=data["ability_scores"]["dex"]["modifier"],
            actions=data["actions"],
            is_player=is_player,
            traits=data.get("traits", []),
            ality=ality,
            damage_resistances={r.lower() for r in data.get("damage_resistances", [])},
            damage_immunities={i.lower() for i in data.get("damage_immunities", [])},
            condition_immunities={c.lower() for c in data.get("condition_immunities", [])},
            speed=speed,
        )