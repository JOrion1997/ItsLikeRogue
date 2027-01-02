import random
from DunGo.CHch import CharGen, AlignMint, generate_name
from DunGo.RMrm import generate_valid_dungeon
from DunGo.PRpr import print_tree, draw_dungeon_graph
from DunGo.EXex import ExploreIt
from Battles.Loopy import load_monsters, run_match_teams, MONSTERS_PATH
from Battles.MONS import run_elo_tournament
from ring_ring import DSaveSim



def main():
    repeat = True

    while repeat:
        App = input("What would you like to do? ").upper()

        if App == "TOTAL":
            NAM = input("Who is adventuring? (leave blank for random): ").strip()
            if not NAM:
                NAM = generate_name()
                print(f"Your adventurer is: {NAM}")
            STATS = CharGen(NAM, True)
            print(STATS.alignment)
            Dungeon = generate_valid_dungeon(max_deep=10, min_rooms=10)
            ExploreIt(Dungeon, STATS)
        elif App == "DMCHT":
            NAM = input("Who is adventuring? (leave blank for random): ").strip()
            if not NAM:
                NAM = generate_name()
                print(f"Your adventurer is: {NAM}")
            STATS = CharGen(NAM, True)
            print(STATS)
            Dungeon = generate_valid_dungeon(max_deep=10, min_rooms=10)
            draw_dungeon_graph(Dungeon)
            ExploreIt(Dungeon, STATS)
        elif App == "DEATH":
            DSaveSim()  # I should move this to ring_ring
        elif App == "CHAR":
            STATS = CharGen("Player", True)
            print(str(AlignMint()) + str(STATS))
        elif App == "DUNGO":
            Dungeon = generate_valid_dungeon(max_deep=5, min_rooms=6)
            print_tree(Dungeon)
            draw_dungeon_graph(Dungeon)
        elif App == "ARENA":
            data = load_monsters(MONSTERS_PATH)

            
            print("Available monsters:", ", ".join(data.keys()))
            raw_a = input("Team A IDs (comma-separated, blank for random 1-3): ").strip()
            raw_b = input("Team B IDs (comma-separated, blank for random 1-3): ").strip()

            team_a = [m.strip() for m in raw_a.split(",") if m.strip() in data]
            team_b = [m.strip() for m in raw_b.split(",") if m.strip() in data]
            if not team_a:
                team_a = random.choices(list(data.keys()), k=random.randint(1, 3))
            if not team_b:
                team_b = random.choices(list(data.keys()), k=random.randint(1, 3))

            run_match_teams(data, team_a, team_b, roll_hp=True, verbose=True)
        elif App == "TOURN":
            data = load_monsters(MONSTERS_PATH)
            matches_per_monster = 250
            total_matches = (len(data) * matches_per_monster) // 2
            run_elo_tournament(data, total_matches=total_matches, k_factor=24.0)
        else:
            print("Invalid option. Try Total or CHAR.")

        if input("Press Y to continue: ").upper() != "Y":
            repeat = False


if __name__ == "__main__":
    main()