import random
from typing import Any
from ring_ring import roll_dice
from .DeeTeeAyy import Unit


def log(msg: str, verbose: bool) -> None:
    if verbose:
        print(msg)


def apply_resistances_and_immunities(
    target: Unit,
    dmg: int,
    dmg_type: str,
    is_magical: bool = False,
) -> tuple[int, str]:
    dtype = dmg_type.lower()
    # Check full immunities first
    if dtype in target.damage_immunities:
        return 0, " (IMMUNE!)"
    if not is_magical and f"{dtype} from nonmagical attacks" in target.damage_immunities:
        return 0, " (IMMUNE!)"

    # Check resistances (halved, rounded down in 5e)
    if dtype in target.damage_resistances:
        return dmg // 2, " (RESISTED!)"
    if not is_magical and f"{dtype} from nonmagical attacks" in target.damage_resistances:
        return dmg // 2, " (RESISTED!)"

    return dmg, ""


def trigger_on_death(
    dying_unit: Unit,
    all_units: list[Unit],
    verbose: bool = True,
) -> None:
    for trait in dying_unit.traits:
        if trait.get("trigger") != "on_death":
            continue

        log(f"  [Trait] {dying_unit.name}'s {trait['name']} triggers!", verbose)
        save_cfg = trait.get("save")
        dmg_cfg = trait.get("damage")
        if not dmg_cfg:
            continue

        # In 1v1, everyone else is within 10 ft
        targets = [u for u in all_units if u is not dying_unit and u.is_alive]
        for target in targets:
            if save_cfg:
                d20 = random.randint(1, 20)
                save_total = d20 + target.dex_mod
                dc = save_cfg["dc"]
                if save_total >= dc:
                    log(
                        f"  -> {target.name} dodges the pop! "
                        f"(DEX save {save_total} vs DC {dc})",
                        verbose,
                    )
                    continue
                log(
                    f"  -> {target.name} fails DEX save! ({save_total} vs DC {dc})",
                    verbose,
                )

            raw_dmg = roll_dice(dmg_cfg["dice"], dmg_cfg["amount"], dmg_cfg["modifier"])
            dmg, mod_tag = apply_resistances_and_immunities(
                target,
                raw_dmg,
                dmg_cfg["type"],
                is_magical=trait.get("magical", False),
            )
            target.hp = max(0, target.hp - dmg)
            log(
                f"  -> {target.name} takes {dmg} {dmg_cfg['type']} damage{mod_tag}! "
                f"({target.hp}/{target.max_hp} HP)",
                verbose,
            )
            if target.hp <= 0:
                log(f"  -> {target.name} is defeated!", verbose)


def resolve_action(
    attacker: Unit,
    action: dict[str, Any],
    foes: list[Unit],
    verbose: bool = True,
    all_units: list[Unit] | None = None,
    chosen_effect: dict[str, Any] | None = None,
    distance_ft: int | None = None,
) -> None:
    living_foes = [f for f in foes if f.is_alive]
    if not living_foes:
        return

    # --- Multiattack handling ---
    if action.get("type") == "multiattack":
        count = action.get("count", 2)
        req_type = action.get("attack_type", "")  # e.g., "ranged", "melee", or ""
        log(f"{attacker.name} uses {action['name']} ({count} attacks)!", verbose)

        # Find valid weapon attacks matching the multiattack's requirement
        valid_attacks = [
            a for a in attacker.actions
            if a.get("type") not in ("multiattack", "utility", "heal")
            and "attack_bonus" in a
            and (not req_type or req_type in a.get("type", ""))
        ]
        if not valid_attacks:
            return

        for i in range(count):
            if not any(f.is_alive for f in foes):
                break
            sub_action = random.choice(valid_attacks)
            resolve_action(
                attacker,
                sub_action,
                foes,
                verbose=verbose,
                all_units=all_units,
                distance_ft=distance_ft,
            )
        return
    if "attack_bonus" not in action:
        log(f"{attacker.name} uses {action['name']}!", verbose)
        return

    log(f"{attacker.name} uses {action['name']}!", verbose)

    targets_cfg = action.get("targets", 1)
    if isinstance(targets_cfg, dict) and targets_cfg.get("shape") == "radius":
        targets = living_foes
    else:
        targets = [random.choice(living_foes)]

    if "effects" in action:
        effect = chosen_effect if chosen_effect is not None else random.choice(action["effects"])
        log(f"  -> Bottle type: {effect['name']}!", verbose)
    else:
        effect = action

    is_magical = action.get("magical", False) or effect.get("magical", False)

    for target in targets:
        is_ranged = "ranged" in action.get("type", "")
        in_melee = distance_ft is not None and distance_ft <= 5
        has_disadvantage = is_ranged and in_melee

        if has_disadvantage:
            roll_1 = random.randint(1, 20)
            roll_2 = random.randint(1, 20)
            d20 = min(roll_1, roll_2)
            dis_tag = f" [disadvantage: {roll_1}, {roll_2} -> {d20}]"
        else:
            d20 = random.randint(1, 20)
            dis_tag = ""

        to_hit = d20 + action["attack_bonus"]

        if d20 == 1 or (d20 != 20 and to_hit < target.ac):
            log(f"  -> Missed {target.name} (rolled {to_hit} vs AC {target.ac}){dis_tag}", verbose)
            continue

        is_crit = d20 == 20
        crit_tag = " (CRIT!)" if is_crit else ""

        dmg_cfg = effect.get("damage")
        if dmg_cfg:
            amount = dmg_cfg["amount"] * (2 if is_crit else 1)
            raw_dmg = roll_dice(dmg_cfg["dice"], amount, dmg_cfg["modifier"])
            dmg, mod_tag = apply_resistances_and_immunities(
                target, raw_dmg, dmg_cfg["type"], is_magical=is_magical
            )
            target.hp = max(0, target.hp - dmg)
            log(
                f"  -> Hit {target.name} for {dmg} {dmg_cfg['type']} damage{crit_tag}{mod_tag}! "
                f"({target.hp}/{target.max_hp} HP)",
                verbose,
            )

        for extra_cfg in effect.get("extra_damage", []):
            if target.hp <= 0:
                break
            amount = extra_cfg["amount"] * (2 if is_crit else 1)
            raw_extra = roll_dice(extra_cfg["dice"], amount, extra_cfg["modifier"])
            extra_dmg, mod_tag = apply_resistances_and_immunities(
                target, raw_extra, extra_cfg["type"], is_magical=is_magical
            )
            target.hp = max(0, target.hp - extra_dmg)
            log(
                f"  -> Plus {extra_dmg} {extra_cfg['type']} damage{crit_tag}{mod_tag}! "
                f"({target.hp}/{target.max_hp} HP)",
                verbose,
            )

        status_cfg = effect.get("status_effect")
        if status_cfg and target.is_alive:
            cond = status_cfg["condition"]
            if cond.lower() in target.condition_immunities:
                log(f"  -> {target.name} is immune to {cond}!", verbose)
            else:
                target.statuses[cond] = status_cfg
                log(f"  -> {target.name} is now {cond}!", verbose)

        if target.hp <= 0:
            log(f"  -> {target.name} is defeated!", verbose)
            if all_units is not None:
                trigger_on_death(target, all_units, verbose=verbose)


def tick_end_of_turn_statuses(
    unit: Unit,
    verbose: bool = True,
    all_units: list[Unit] | None = None,
) -> None:
    if "burning" in unit.statuses and unit.is_alive:
        dmg_cfg = unit.statuses["burning"]["damage"]
        raw_dmg = roll_dice(dmg_cfg["dice"], dmg_cfg["amount"], dmg_cfg["modifier"])
        dmg, mod_tag = apply_resistances_and_immunities(
            unit, raw_dmg, dmg_cfg["type"], is_magical=False
        )
        unit.hp = max(0, unit.hp - dmg)
        log(
            f"  [Burn] {unit.name} takes {dmg} {dmg_cfg['type']} damage{mod_tag}! "
            f"({unit.hp}/{unit.max_hp} HP)",
            verbose,
        )
        if unit.hp <= 0:
            log(f"  -> {unit.name} burned to death!", verbose)
            if all_units is not None:
                trigger_on_death(unit, all_units, verbose=verbose)