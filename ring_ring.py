import random


def roll_dice(dice: int, amount: int, modifier: int = 0) -> int:
    return sum(random.randint(1, dice) for _ in range(amount)) + modifier

def DSaveSim():
    dthResult = []

    value = 20  # int(input("value of dice to roll: "))
    # modif = int(input("insert your modifiers: "))
    twenty = 0
    success = 0
    fail = 0
    one = 0
    namspc = ""
    count = 0
    while fail < 3 and success < 3 and twenty == 0:
        count += 1
        num = random.randint(1, value)
        dthResult.append(num)
        if num == 1:
            one += 1
            fail += 2
        elif num <= 10:
            fail += 1
        elif 10 < num < 20:
            success += 1
        elif num == 20:
            twenty += 1
        namspc = namspc + " " + (str(num))

    print(f"Average roll: {sum(dthResult) / count:.2f}")
    print(
        f"Number of Ones: {one}\n"
        f"Number of Successes: {success}\n"
        f"Number of Failures: {fail}\n"
        f"Number of Twenties: {twenty}\n"
        "Sequence: "  + namspc
    )