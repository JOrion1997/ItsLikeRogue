import random

def roll_path(depth=0, max_deep=4):
    # Force a dead end if we hit the max depth so the tree stops growing
    if depth >= max_deep:
        return {"type": "Dead End", "children": []}

    Paths = [
        "Hall",
        "Corner",
        "T-bone",
        "Four-way",
        "Dead End",
        "Room (1 exit)",
        "Room (2 exits)",
        "Room (3 exits)",
        "Room (dead end)",
        "Stair Case",
    ]
    choice = random.choice(Paths)
    while depth == 0 and choice in ["Dead End", "Room (dead end)", "Stair Case"]:
        choice = random.choice(Paths) 
    
    # Determine how many branching paths this node gets
    if choice in ["Hall", "Corner", "Room (1 exit)"]:
        exits = 1
    elif choice in ["T-bone", "Room (2 exits)"]:
        exits = 2
    elif choice in ["Four-way", "Room (3 exits)"]:
        exits = 3
    else:
        exits = 0

    # Store the branches in a list (array)
    children = []
    for _ in range(exits):
        children.append(roll_path(depth + 1, max_deep))

    return {"type": choice, "children": children}




def count_rooms(node):
    total = 1
    for child in node["children"]:
        total += count_rooms(child)
    return total

def has_exit(node):
    if node["type"] == "Stair Case":
        return True
    return any(has_exit(child) for child in node["children"])

def generate_valid_dungeon(max_deep=10, min_rooms=10):
    while True:
        dungeon = roll_path(max_deep=max_deep)
        if count_rooms(dungeon) >= min_rooms and has_exit(dungeon):
            return dungeon
        