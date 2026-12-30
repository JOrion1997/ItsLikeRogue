import random
from .RMrm import count_rooms
from .PRpr import draw_dungeon_graph
from Battles.Loopy import load_monsters, run_dungeon_encounter, MONSTERS_PATH

MONSTER_DATA = load_monsters(MONSTERS_PATH)


def ExploreIt(Room, player=None):
    currentRoom = Room
    History = []
    Visited = set()
    Inside = True
    steps = 0
    total_rooms = count_rooms(Room)
# Define your possible room events above the while loop
    RoomEvents = ["Treasure", "Trap", "Combat"]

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
                if currentRoom["event"] == "Combat" and player is not None:
                    monster_id = random.choice(list(MONSTER_DATA.keys()))
                    survived = run_dungeon_encounter(player, monster_id, MONSTER_DATA, verbose=True)
                    if not survived:
                        print(f"\n{player.name} was defeated in the dungeon!")
                        Inside = False
                        continue
            elif is_first_visit is False:
                print(f"(Room previously had: {currentRoom['event']})")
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
   