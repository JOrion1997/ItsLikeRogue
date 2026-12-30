import copy
import json
import random
from pathlib import Path
from .PRty import Creature

LISTS_DIR = Path(__file__).parent.parent / "Lists"

with open(LISTS_DIR / "Level_0C.json", "r", encoding="utf-8") as f:
    CHAR_TEMPLATE = json.load(f)["level_0"]

with open(LISTS_DIR / "OneOneRH.json", "r", encoding="utf-8") as f:
    RACES = json.load(f)

with open(LISTS_DIR / "fightHow.json", "r", encoding="utf-8") as f:
    CLASSES = json.load(f)
    
def _load_names(filename: str) -> list[str]:
    """Reads a .txt file and returns a clean list of non-empty names."""
    path = LISTS_DIR / filename
    with open(path, "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]


# Load once when the module is imported so you aren't re-reading the files every time
MALE_NAMES = _load_names("M_First_Names.txt")
FEMALE_NAMES = _load_names("F_First_Names.txt")
LAST_NAMES = _load_names("Last_Names.txt")


def generate_name(gender: str = "any") -> str:
    """
    Generates a full name.
    gender: "male", "female", or "any"
    """
    g = gender.lower()
    if g in ("male", "m"):
        first = random.choice(MALE_NAMES)
    elif g in ("female", "f"):
        first = random.choice(FEMALE_NAMES)
    else:
        first = random.choice(MALE_NAMES + FEMALE_NAMES)

    last = random.choice(LAST_NAMES)
    return f"{first} {last}"


def apply_race_bonuses(
    scores: dict[str, int],
    race_id: str,
    subrace_id: str | None = None,
) -> tuple[dict[str, int], dict]:
    """
    Applies base race (and optional subrace) ability score increases
    and returns (buffed_scores, combined_race_info).
    """
    race = RACES[race_id]
    buffed = scores.copy()

    # Apply base race ASIs
    for stat, bonus in race.get("ability_score_increases", {}).items():
        buffed[stat] += bonus

    speed = race.get("speed", {}).get("walk", 30)
    skills = set(race.get("skill_proficiencies", []))
    weapons = set(race.get("weapon_proficiencies", []))
    languages = list(race.get("languages", []))
    traits = list(race.get("traits", []))

    # Apply subrace ASIs & traits if provided
    if subrace_id and subrace_id in race.get("subraces", {}):
        sub = race["subraces"][subrace_id]
        for stat, bonus in sub.get("ability_score_increases", {}).items():
            buffed[stat] += bonus
        skills.update(sub.get("skill_proficiencies", []))
        weapons.update(sub.get("weapon_proficiencies", []))
        traits.extend(sub.get("traits", []))
        display_name = sub["name"]
    else:
        display_name = race["name"]

    info = {
        "race": display_name,
        "size": race.get("size", "medium"),
        "speed": speed,
        "skills": sorted(skills),
        "weapons": sorted(weapons),
        "languages": languages,
        "traits": traits,
    }
    return buffed, info


def apply_class(scores: dict[str, int], class_id: str) -> dict:
    """Computes Level 1 HP, AC, attack bonus, and starter weapon action from fightHow.json."""
    cls = CLASSES[class_id]
    prof = cls.get("proficiency_bonus", 2)
    con_mod = (scores["con"] - 10) // 2
    dex_mod = (scores["dex"] - 10) // 2
    str_mod = (scores["str"] - 10) // 2

    # Level 1 HP: max hit die + CON mod (minimum 1)
    hp = max(1, cls["hit_die"] + con_mod)

    # AC from armor + optional DEX cap + shield
    ac_cfg = cls["armor_ac"]
    ac = ac_cfg["base"]
    if ac_cfg["add_dex"]:
        cap = ac_cfg["max_dex"]
        ac += min(dex_mod, cap) if cap is not None else dex_mod
    ac += cls.get("shield_bonus", 0)

    # Weapon action (uses best of STR/DEX if finesse)
    w = cls["weapon"]
    is_finesse = "finesse" in w.get("properties", [])
    atk_mod = max(str_mod, dex_mod) if is_finesse else (scores[w["stat"]] - 10) // 2
    dmg_mod = atk_mod

    # Apply Dueling (+2 damage) if present
    style = cls.get("fighting_style")
    if style and style.get("damage_bonus"):
        dmg_mod += style["damage_bonus"]

    weapon_action = {
        "name": w["name"],
        "type": w["type"],
        "attack_bonus": atk_mod + prof,
        "targets": 1,
        "damage": {
            "dice": w["damage"]["dice"],
            "amount": w["damage"]["amount"],
            "modifier": dmg_mod,
            "type": w["damage"]["type"],
        },
    }
    if "reach_ft" in w:
        weapon_action["reach_ft"] = w["reach_ft"]
    if "range_ft" in w:
        weapon_action["range_ft"] = w["range_ft"]

    return {
        "class_name": cls["name"],
        "hp": hp,
        "ac": ac,
        "atk": atk_mod + prof,
        "proficiency_bonus": prof,
        "action": weapon_action,
        "features": list(cls.get("features", [])),
        "hit_die": cls["hit_die"],
    }


def CharGen(
    onamae: str,
    Save: bool = False,
    race_id: str | None = None,
    subrace_id: str | None = None,
    class_id: str | None = None,
):
    chResult = []
    stResult = []

    for _ in range(6):
        ST = [random.randint(1, 6) for _ in range(4)]
        chResult.append(ST)
        stResult.append(sum(ST) - min(ST))

    if not Save:
        print("You rolled:", chResult)
        print("That becomes stats:", stResult)
        return

    # 1. Start from the blank Level_0C template
    sheet = copy.deepcopy(CHAR_TEMPLATE)
    sheet["name"] = onamae

    stre, dext, cons, intl, wisd, chas = stResult
    scores = {
        "str": stre,
        "dex": dext,
        "con": cons,
        "int": intl,
        "wis": wisd,
        "cha": chas,
    }

    # 2. Layer on race / subrace bonuses from OneOneRH.json (random if not specified)
    if race_id is None and RACES:
        race_id = random.choice(list(RACES.keys()))
        subraces = RACES[race_id].get("subraces", {})
        if subrace_id is None and subraces:
            subrace_id = random.choice(list(subraces.keys()))

    speed = sheet["speed"]["walk"]
    if race_id:
        scores, race_info = apply_race_bonuses(scores, race_id, subrace_id)
        speed = race_info["speed"]
        sheet["race"] = race_info["race"]
        sheet["speed"]["walk"] = speed

    # 3. Layer on class bonuses from fightHow.json (random if not specified)
    if class_id is None and CLASSES:
        class_id = random.choice(list(CLASSES.keys()))

    dex_mod = (scores["dex"] - 10) // 2
    str_mod = (scores["str"] - 10) // 2

    if class_id:
        cls_info = apply_class(scores, class_id)
        hp = cls_info["hp"]
        ac = cls_info["ac"]
        atk = cls_info["atk"]
    else:
        hp = 10 + scores["con"]
        ac = 10 + dex_mod
        atk = max(str_mod, dex_mod) + 2

    alignment = AlignMint()

    actions = [cls_info["action"]] if class_id else []
    
    feature_names = (
        {f["name"] if isinstance(f, dict) else f for f in cls_info.get("features", [])}
        if class_id
        else set()
    )
    features = {name: 1 for name in feature_names}
    
    return Creature(
        name=onamae,
        hp=hp,
        strength=scores["str"],
        dexterity=scores["dex"],
        constitution=scores["con"],
        intelligence=scores["int"],
        wisdom=scores["wis"],
        charisma=scores["cha"],
        DEFE=ac,
        ATK=atk,
        SPD=speed,
        alignment=alignment,
        actions=actions,
        features=features,
        hit_die = cls_info["hit_die"] if class_id else 8
    )
    
def AlignMint():
    order = ["Lawful", "Chaotic", "Neutral"]
    morality = ["Good", "Evil", "Neutral"]
    
    pick_order = random.choice(order)
    pick_morality = random.choice(morality)
    
    if pick_order == "Neutral" and pick_morality == "Neutral":
        return "True Neutral"
    
    return f"{pick_order} {pick_morality}"