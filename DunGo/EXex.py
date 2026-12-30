import random
from .RMrm import count_rooms
from .PRpr import draw_dungeon_graph
from Battles.Loopy import load_monsters, run_dungeon_encounter, MONSTERS_PATH

MONSTER_DATA = load_monsters(MONSTERS_PATH)
LOW_CR = {"0", "1/8", "1/4", "1/2"}

def ExploreIt(Room, player=None):
    currentRoom = Room
    History = []
    Visited = set()
    Inside = True
    steps = 0
    total_rooms = count_rooms(Room)
# Define your possible room events above the while loop
    RoomEvents = ["Treasure", "Trap", "Combat", "Sleep"]

    while Inside:
        is_first_visit = id(currentRoom) not in Visited
        Visited.add(id(currentRoom))

        # 1. Tell the player where they are
        if not History:
            print("\nThe entrance leads you to a: " + currentRoom["type"])
        else:
            print("\nYou are now in a: " + currentRoom["type"])

        # 1b. If it's a Room (not a path), assign/announce Treasure, Trap, or Combat
        if currentRoom["type"].startswith("Room"):
            if "event" not in currentRoom:
                currentRoom["event"] = random.choice(RoomEvents)
                print(f"*** Encounter! This room contains: {currentRoom['event']}! ***")

                if currentRoom["event"] == "Combat":
                    pool = [
                        mid for mid, m in MONSTER_DATA.items()
                        if str(m.get("challenge_rating", "0")) in LOW_CR
                    ]
                    monster_id = random.choice(pool)
                    survived = run_dungeon_encounter(player, monster_id, MONSTER_DATA, verbose=True)
                    if not survived:
                        print(f"\n{player.name} was defeated in the dungeon!")
                        Inside = False
                        continue
                    
                elif currentRoom["event"] == "Sleep":
                    con_mod = (player.constitution - 10) // 2
                    heal_amt = max(1, random.randint(1, player.hit_die) + con_mod)
                    old_hp = player.hp
                    player.hp = min(player.max_hp, player.hp + heal_amt)
                    print(
                        f"You take a short rest and heal {player.hp - old_hp} HP! "
                        f"({player.hp}/{player.max_hp} HP)"
                    )

                    if "Second Wind" in player.features and player.features["Second Wind"] < 1:
                        player.features["Second Wind"] += 1
                        print(f"Second Wind recharged! (Charges: {player.features['Second Wind']})")

                elif currentRoom["event"] == "Treasure":
                    print("You found some treasure!")
        # 2. Show available exits
        exits = currentRoom["children"]
        if currentRoom["type"] == "Stair Case":
            print("This is an exit! Leave the dungeon or go back.")
        elif not exits:
            print("This is a dead end. No paths forward.")
        else:
            for i, child in enumerate(exits):
                # Fog-of-war: show room type only if already visited
                if id(child) in Visited:
                    print(f"[{i + 1}] {child['type']} (visited)")
                else:
                    print(f"[{i + 1}] Unknown path")

        # 3. Back / Leave / Quit options
        if History:
            print("[B] Go back")
        if currentRoom["type"] == "Stair Case":
            print("[L] Leave the dungeon")
        print("[Q] Quit exploring")

        # 4. Get player choice
        choice = input("Where do you go? ").upper()

        if choice == "L" and currentRoom["type"] == "Stair Case":
            unique_visited = len(Visited)
            pct = (unique_visited / total_rooms) * 100
            print("\n=== Dungeon Run Summary ===")
            print("You escaped via the Stair Case!")
            print(f"Unique rooms explored: {unique_visited} / {total_rooms} ({pct:.1f}%)")
            print(f"Total moves taken:     {steps}")
            print("===========================\n")
            Inside = False
        elif choice == "Q":
            unique_visited = len(Visited)
            pct = (unique_visited / total_rooms) * 100
            print("\nLeaving the dungeon...")
            print(f"Unique rooms explored: {unique_visited} / {total_rooms} ({pct:.1f}%)")
            print(f"Total moves taken:     {steps}\n")
            Inside = False
        elif choice == "B" and History:
            currentRoom = History.pop()
            steps += 1
        elif choice.isdigit() and 1 <= int(choice) <= len(exits):
            History.append(currentRoom)
            currentRoom = exits[int(choice) - 1]
            steps += 1
        else:
            print("Invalid choice, try again.")
            
            
    draw_dungeon_graph(Room, Visited)
   