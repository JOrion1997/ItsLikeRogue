import random
from typing import Any, Callable
from .DeeTeeAyy import Unit

ActionPick = tuple[dict[str, Any], dict[str, Any] | None]
PersonalityFn = Callable[[Unit, list[Unit]], ActionPick]


def _avg_damage(cfg: dict[str, Any] | None) -> float:
    if not cfg:
        return 0.0
    return (cfg["amount"] * (cfg["dice"] + 1) / 2) + cfg["modifier"]


def _all_options(attacker: Unit) -> list[ActionPick]:
    tags = set(attacker.ality.get("tags", []))
    range_pref = attacker.ality.get("range_pref")

    # Only consider actual attacks, multiattacks, and castable spells
    attack_actions = []
    for a in attacker.actions:
        if a.get("type") == "spell":
            level = a.get("level", 0)
            if level > 0 and attacker.spell_slots.get(str(level), 0) <= 0:
                continue  # Out of slots for this spell
            attack_actions.append(a)
        elif a.get("type") == "multiattack" or "attack_bonus" in a:
            attack_actions.append(a)

    if range_pref == "ranged" or ("ranged" in tags and "melee" not in tags):
        allowed_actions = [
            a for a in attack_actions
            if "ranged" in a.get("type", "") or "ranged" in a.get("attack_type", "")
        ]
    elif range_pref == "melee" or ("melee" in tags and "ranged" not in tags):
        allowed_actions = [
            a for a in attack_actions
            if "melee" in a.get("type", "") or "melee" in a.get("attack_type", "")
        ]
    else:
        allowed_actions = attack_actions

    if not allowed_actions:
        allowed_actions = attack_actions or attacker.actions

    options: list[ActionPick] = []
    for action in allowed_actions:
        if "effects" in action:
            for effect in action["effects"]:
                options.append((action, effect))
        else:
            options.append((action, None))
    return options


def _expected_damage(
    attacker: Unit,
    action: dict[str, Any],
    effect: dict[str, Any] | None,
) -> tuple[float, int]:
    """Returns (expected_damage, attack_bonus)."""
    if action.get("type") == "multiattack":
        count = action.get("count", 2)
        req_type = action.get("attack_type", "")
        valid = [
            a for a in attacker.actions
            if a.get("type") not in ("multiattack", "utility", "heal")
            and "attack_bonus" in a
            and (not req_type or req_type in a.get("type", ""))
        ]
        if not valid:
            return 0.0, 0
        best_sub = max(valid, key=lambda a: _avg_damage(a.get("damage")))
        return _avg_damage(best_sub.get("damage")) * count, best_sub["attack_bonus"]

    src = effect if effect is not None else action
    dmg = _avg_damage(src.get("damage"))
    for extra in src.get("extra_damage", []):
        dmg += _avg_damage(extra)
    return dmg, action.get("attack_bonus", 0)

# --- Personalities ---

def ai_naive(attacker: Unit, foes: list[Unit]) -> ActionPick:
    """Naive / goblin-like: picks randomly between available ranged/melee attacks."""
    return random.choice(_all_options(attacker))


def ai_instinct(attacker: Unit, foes: list[Unit]) -> ActionPick:
    """Animal / mindless instinct: just swings with the hardest-hitting option."""
    options = _all_options(attacker)
    return max(options, key=lambda pair: _expected_damage(attacker, pair[0], pair[1])[0] + random.uniform(0, 0.1))


def ai_tactician(attacker: Unit, foes: list[Unit]) -> ActionPick:
    """
    Elemental / tactician:
    - Balances real damage (Acid / Sickle) with smart status use (Fire / Cold).
    - Won't infinitely spam 0-damage Cold stuns in a 1v1.
    """
    living = [f for f in foes if f.is_alive]
    options = _all_options(attacker)
    tags = set(attacker.ality.get("tags", []))

    def score(pair: ActionPick) -> float:
        action, effect = pair
        src = effect if effect is not None else action
        dmg, atk_bonus = _expected_damage(attacker, action, effect)

        avg_ac = sum(f.ac for f in living) / len(living) if living else 10
        if "attack_bonus" in action or action.get("type") == "multiattack":
            hit_chance = max(0.05, min(0.95, (21 - (avg_ac - atk_bonus)) / 20))
        else:
            hit_chance = 0.6  # baseline for save-based spells/actions
        s = dmg * hit_chance

        status_cfg = src.get("status_effect")
        if status_cfg:
            cond = status_cfg["condition"]
            unaffected = [f for f in living if cond not in f.statuses]
            if not unaffected:
                s -= 5.0
            elif cond == "burning":
                avg_hp = sum(f.hp for f in unaffected) / len(unaffected)
                # Elemental tacticians like applying burn while the target has HP left
                bonus = 5.0 if "elemental" in tags else 4.0
                s += bonus if avg_hp > 4 else 1.0
            elif cond == "stunned":
                # Stronger when outnumbered; modest in 1v1 so Acid/Fire still get used
                s += 2.5 * (len(unaffected) - 1) + 2.0
            elif cond == "pacified":
                s += 3.5
        

        # Finishing-blow bonus
        if any(f.hp <= dmg for f in living):
            s += 6.0

        return s + random.uniform(0, 0.25)

    return max(options, key=score)


# --- Registry ---

PERSONALITIES: dict[str, PersonalityFn] = {
    "naive": ai_naive,
    "instinct": ai_instinct,
    "animal": ai_instinct,
    "tactician": ai_tactician,
}


def choose_action(attacker: Unit, foes: list[Unit]) -> ActionPick:
    style = attacker.ality.get("style", "naive")
    brain = PERSONALITIES.get(style, ai_naive)
    return brain(attacker, foes)