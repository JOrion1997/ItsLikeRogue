import random
from .PRty import Creature

def CharGen(onamae, Save=False):
    chResult = []  # array of ST[]
    stResult = []  # array of values

    for p in range(6):
        ST = []
        for i in range(4):
            ST.append(random.randint(1, 6))

        chResult.append(ST)
        stResult.append((sum(ST)) - (min(ST)))

    if not Save:
        print("You rolled:", chResult)
        print("That becomes stats:", stResult)
    else:
        stre, dext, cons, intl, wisd, chas = stResult
        return Creature(
            name = onamae,
            hp=10 + cons,         # e.g. 10 base + Constitution
            strength=stre,
            dexterity=dext,
            constitution=cons,
            intelligence=intl,
            wisdom=wisd,
            charisma=chas,
            DEFE=10 + (dext - 10) // 2,
            ATK=(stre - 10) // 2,
            SPD=dext,
            alignment=AlignMint(),
        )
    
    
def AlignMint():
    order = ["Lawful", "Chaotic", "Neutral"]
    morality = ["Good", "Evil", "Neutral"]
    
    pick_order = random.choice(order)
    pick_morality = random.choice(morality)
    
    if pick_order == "Neutral" and pick_morality == "Neutral":
        return "True Neutral"
    
    return f"{pick_order} {pick_morality}"