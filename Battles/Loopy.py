import json
import random
from pathlib import Path
from .DeeTeeAyy import Unit
from .Smrt import choose_action
from .Ruling import log, resolve_action, tick_end_of_turn_statuses

PROJECT_ROOT = Path(__file__).parent.parent
MONSTERS_PATH = PROJECT_ROOT / "Lists" / "monsters.json"


def load_monsters(monsters_path: str | Path = MONSTERS_PATH) -> dict:
    with open(monsters_path, "r", encoding="utf-8") as f:
        return json.load(f)


def _max_range(action: dict) -> int:
    if "range_ft" in action:
        return int(str(action["range_ft"]).split("/")[0])
    return int(action.get("reach_ft", 5))


def creature_to_unit(creature) -> Unit:
    """Translates a DunGo.PRty.Creature (player) into a Battles.Unit."""
    dex_mod = (creature.dexterity - 10) // 2
    str_mod = (creature.strength - 10) // 2

    actions = getattr(creature, "actions", None) or [
        {
            "name": "Weapon Attack",
            "type": "melee_weapon_attack",
            "attack_bonus": str_mod + 2,
            "reach_ft": 5,
            "targets": 1,
            "damage": {
                "average": 4 + str_mod,
                "dice": 6,
                "amount": 1,
                "modifier": str_mod,
                "type": "slashing",
            },
        }
    ]

    ability_mods = {
        "str": (creature.strength - 10) // 2,
        "dex": (creature.dexterity - 10) // 2,
        "con": (creature.constitution - 10) // 2,
        "int": (creature.intelligence - 10) // 2,
        "wis": (creature.wisdom - 10) // 2,
        "cha": (creature.charisma - 10) // 2,
    }

    return Unit(
        name=creature.name,
        ac=creature.DEFE,
        max_hp=creature.max_hp,
        hp=creature.hp,
        ability_mods=ability_mods,
        actions=actions,
        is_player=True,
        ality={"style": "naive", "tags": ["melee"]},
        speed=creature.SPD,
    )

def run_dungeon_encounter(
    player_creature,
    monster_id: str,
    data: dict,
    verbose: bool = True,
    max_rounds: int = 100,
) -> bool:
    """Runs a 1v1 dungeon fight. Updates player_creature.hp and returns True if alive."""
    fighter_a = creature_to_unit(player_creature)
    fighter_b = Unit.from_json(data[monster_id], is_player=False, roll_hp=True)

    turn_order = sorted(
        [fighter_a, fighter_b],
        key=lambda u: random.randint(1, 20) + u.dex_mod,
        reverse=True,
    )
    distance_ft = random.choice([20, 30, 40])

    log(f"\n=== {fighter_a.name} vs {fighter_b.name} (start: {distance_ft} ft) ===", verbose)

    round_num = 1
    while fighter_a.is_alive and fighter_b.is_alive and round_num <= max_rounds:
        log(f"\n--- Round {round_num} ---", verbose)
        for unit in turn_order:
            if not fighter_a.is_alive or not fighter_b.is_alive:
                break

            if "incapacitated" in unit.statuses:
                log(f"{unit.name} is incapacitated (sneezing!) and loses their turn!", verbose)
                del unit.statuses["incapacitated"]
                continue

            if "stunned" in unit.statuses:
                log(f"{unit.name} is stunned and loses their turn!", verbose)
                del unit.statuses["stunned"]
                continue

            if "pacified" in unit.statuses:
                log(f"{unit.name} is pacified and cannot attack!", verbose)
                tick_end_of_turn_statuses(unit, verbose=verbose, all_units=turn_order)
                continue

            if "burning" in unit.statuses:
                d20 = random.randint(1, 20)
                check_total = d20 + unit.dex_mod
                if check_total >= 10:
                    log(
                        f"{unit.name} spends their turn dousing the flames! "
                        f"(DEX {check_total} vs DC 10)",
                        verbose,
                    )
                    del unit.statuses["burning"]
                    continue
                else:
                    log(
                        f"{unit.name} tries to douse the flames and fails! "
                        f"(DEX {check_total} vs DC 10)",
                        verbose,
                    )
                    tick_end_of_turn_statuses(unit, verbose=verbose, all_units=turn_order)
                    continue

            opponent = fighter_b if unit is fighter_a else fighter_a
            action, chosen_effect = choose_action(unit, [opponent])

            req_range = _max_range(action)
            if distance_ft > req_range:
                distance_ft = max(req_range, distance_ft - unit.speed)
                log(f"  [Move] {unit.name} closes to {distance_ft} ft!", verbose)
                if distance_ft > req_range:
                    distance_ft = max(0, distance_ft - unit.speed)
                    log(f"  [Dash] {unit.name} dashes to {distance_ft} ft!", verbose)
                    tick_end_of_turn_statuses(unit, verbose=verbose, all_units=turn_order)
                    continue

            resolve_action(
                unit,
                action,
                [opponent],
                verbose=verbose,
                all_units=turn_order,
                chosen_effect=chosen_effect,
                distance_ft=distance_ft,
            )
            tick_end_of_turn_statuses(unit, verbose=verbose, all_units=turn_order)

            # Auto-trigger Second Wind when player drops to <= 50% HP
            if (
                fighter_a.is_alive
                and fighter_a.hp <= fighter_a.max_hp // 2
                and player_creature.features.get("Second Wind", 0) > 0
            ):
                heal_amt = random.randint(1, 10) + 1
                old_hp = fighter_a.hp
                fighter_a.hp = min(fighter_a.max_hp, fighter_a.hp + heal_amt)
                player_creature.features["Second Wind"] -= 1
                log(
                    f"  [Second Wind] {fighter_a.name} recovers {fighter_a.hp - old_hp} HP! "
                    f"({fighter_a.hp}/{fighter_a.max_hp} HP, "
                    f"{player_creature.features['Second Wind']} charge(s) left)",
                    verbose,
                )

        round_num += 1

    # Sync remaining HP back to the dungeon crawler's Creature
    player_creature.hp = fighter_a.hp

    if fighter_a.is_alive and fighter_b.is_alive:
        log(f"\n=== Draw! Time limit reached ({max_rounds} rounds)! ===", verbose)
        return True
    elif fighter_a.is_alive:
        log(f"\n=== {fighter_a.name} wins in {round_num - 1} rounds! ({fighter_a.hp}/{fighter_a.max_hp} HP left) ===", verbose)
        return True
    elif fighter_b.is_alive:
        log(f"\n=== {fighter_b.name} wins in {round_num - 1} rounds! ===", verbose)
        return False
    else:
        log(f"\n=== Draw! Both fighters fell in {round_num - 1} rounds! ===", verbose)
        return False

    
def run_match_1v1(
    data: dict,
    fighter_a_id: str = "Alchem_Dab",
    fighter_b_id: str = "goblin",
    roll_hp: bool = True,
    verbose: bool = True,
    max_rounds: int = 100,
) -> str:
    fighter_a = Unit.from_json(data[fighter_a_id], is_player=True, roll_hp=roll_hp)
    fighter_b = Unit.from_json(data[fighter_b_id], is_player=False, roll_hp=roll_hp)

    turn_order = sorted(
        [fighter_a, fighter_b],
        key=lambda u: random.randint(1, 20) + u.dex_mod,
        reverse=True,
    )
    distance_ft = random.choice([20, 30, 40])  # or fixed 30

    log(f"=== {fighter_a.name} vs {fighter_b.name} ===", verbose)

    round_num = 1
    while fighter_a.is_alive and fighter_b.is_alive and round_num <= max_rounds:
        log(f"\n--- Round {round_num} ---", verbose)
        for unit in turn_order:
            if not fighter_a.is_alive or not fighter_b.is_alive:
                break
            
            if "incapacitated" in unit.statuses:
                log(f"{unit.name} is incapacitated (sneezing!) and loses their turn!", verbose)
                del unit.statuses["incapacitated"]
                continue
            
            if "stunned" in unit.statuses:
                log(f"{unit.name} is stunned and loses their turn!", verbose)
                del unit.statuses["stunned"]
                continue

            if "pacified" in unit.statuses:
                log(f"{unit.name} is pacified and cannot attack!", verbose)
                tick_end_of_turn_statuses(unit, verbose=verbose, all_units=turn_order)
                continue

            if "burning" in unit.statuses:
                d20 = random.randint(1, 20)
                check_total = d20 + unit.dex_mod
                if check_total >= 10:
                    log(
                        f"{unit.name} spends their turn dousing the flames! "
                        f"(DEX {check_total} vs DC 10)",
                        verbose,
                    )
                    del unit.statuses["burning"]
                    continue
                else:
                    log(
                        f"{unit.name} tries to douse the flames and fails! "
                        f"(DEX {check_total} vs DC 10)",
                        verbose,
                    )
                    tick_end_of_turn_statuses(unit, verbose=verbose, all_units=turn_order)
                    continue

            opponent = fighter_b if unit is fighter_a else fighter_a
            action, chosen_effect = choose_action(unit, [opponent])

            req_range = _max_range(action)
            if distance_ft > req_range:
                distance_ft = max(req_range, distance_ft - unit.speed)
                log(f"  [Move] {unit.name} closes to {distance_ft} ft!", verbose)
                if distance_ft > req_range:
                    distance_ft = max(0, distance_ft - unit.speed)
                    log(f"  [Dash] {unit.name} dashes to {distance_ft} ft!", verbose)
                    tick_end_of_turn_statuses(unit, verbose=verbose, all_units=turn_order)
                    continue

            resolve_action(
                unit,
                action,
                [opponent],
                verbose=verbose,
                all_units=turn_order,
                chosen_effect=chosen_effect,
                distance_ft=distance_ft,
            )
            tick_end_of_turn_statuses(unit, verbose=verbose, all_units=turn_order)

        round_num += 1

    if fighter_a.is_alive and fighter_b.is_alive:
        winner = "Draw"
        log(
            f"\n=== Draw! Time limit reached ({max_rounds} rounds)! ===",
            verbose,
        )
    elif fighter_a.is_alive:
        winner = fighter_a.name
        log(f"\n=== {winner} wins in {round_num - 1} rounds! ===", verbose)
    elif fighter_b.is_alive:
        winner = fighter_b.name
        log(f"\n=== {winner} wins in {round_num - 1} rounds! ===", verbose)
    else:
        winner = "Draw"
        log(f"\n=== Draw! Both fighters fell in {round_num - 1} rounds! ===", verbose)
    return winner

def run_match_teams(
    data: dict,
    team_a_ids: list[str],
    team_b_ids: list[str],
    roll_hp: bool = True,
    verbose: bool = True,
    max_rounds: int = 100,
) -> tuple[str, list[Unit], list[Unit]]:
    # Spawn each team and give duplicate monsters unique labels (e.g., Goblin A, Goblin B)
    def spawn_team(ids: list[str], is_player: bool) -> list[Unit]:
        team = []
        counts: dict[str, int] = {}
        for mid in ids:
            unit = Unit.from_json(data[mid], is_player=is_player, roll_hp=roll_hp)
            counts[unit.name] = counts.get(unit.name, 0) + 1
            if ids.count(mid) > 1:
                unit.name = f"{unit.name} {chr(64 + counts[unit.name])}"
            team.append(unit)
        return team

    side_a = spawn_team(team_a_ids, is_player=True)
    side_b = spawn_team(team_b_ids, is_player=False)

    all_units = side_a + side_b
    turn_order = sorted(
        all_units,
        key=lambda u: random.randint(1, 20) + u.dex_mod,
        reverse=True,
    )

    log(f"=== Team A ({', '.join(u.name for u in side_a)}) vs Team B ({', '.join(u.name for u in side_b)}) ===", verbose)

    round_num = 1
    while any(u.is_alive for u in side_a) and any(u.is_alive for u in side_b) and round_num <= max_rounds:
        log(f"\n--- Round {round_num} ---", verbose)
        for unit in turn_order:
            if not unit.is_alive:
                continue
            if not any(u.is_alive for u in side_a) or not any(u.is_alive for u in side_b):
                break
            
            if "incapacitated" in unit.statuses:
                log(f"{unit.name} is incapacitated (sneezing!) and loses their turn!", verbose)
                del unit.statuses["incapacitated"]
                continue

            if "stunned" in unit.statuses:
                log(f"{unit.name} is stunned and loses their turn!", verbose)
                del unit.statuses["stunned"]
                continue

            if "pacified" in unit.statuses:
                log(f"{unit.name} is pacified and cannot attack!", verbose)
                tick_end_of_turn_statuses(unit, verbose=verbose, all_units=turn_order)
                continue

            if "burning" in unit.statuses:
                d20 = random.randint(1, 20)
                check_total = d20 + unit.dex_mod
                if check_total >= 10:
                    log(
                        f"{unit.name} spends their turn dousing the flames! (DEX {check_total} vs DC 10)",
                        verbose,
                    )
                    del unit.statuses["burning"]
                    continue
                else:
                    log(
                        f"{unit.name} tries to douse the flames and fails! (DEX {check_total} vs DC 10)",
                        verbose,
                    )
                    tick_end_of_turn_statuses(unit, verbose=verbose, all_units=turn_order)
                    continue

            foes = side_b if unit.is_player else side_a
            action, chosen_effect = choose_action(unit, foes)
            resolve_action(
                unit,
                action,
                foes,
                verbose=verbose,
                all_units=turn_order,
                chosen_effect=chosen_effect,
            )
            tick_end_of_turn_statuses(unit, verbose=verbose, all_units=turn_order)

        round_num += 1

    a_alive = any(u.is_alive for u in side_a)
    b_alive = any(u.is_alive for u in side_b)

    if a_alive and b_alive:
        winner = "Draw"
        log(f"\n=== Draw! Time limit reached ({max_rounds} rounds)! ===", verbose)
    elif a_alive:
        winner = "Team A"
        log(f"\n=== {winner} wins in {round_num - 1} rounds! ===", verbose)
    elif b_alive:
        winner = "Team B"
        log(f"\n=== {winner} wins in {round_num - 1} rounds! ===", verbose)
    else:
        winner = "Draw"
        log(f"\n=== Draw! Both teams fell in {round_num - 1} rounds! ===", verbose)
    return winner, side_a, side_b