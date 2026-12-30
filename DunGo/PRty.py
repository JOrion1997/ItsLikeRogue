from dataclasses import dataclass

@dataclass
class Creature:
    name: str
    hp: int
    strength: int
    dexterity: int
    constitution: int
    intelligence: int
    wisdom: int
    charisma: int
    DEFE: int
    ATK: int
    SPD: int
    alignment: str = "True Neutral"

    @property
    def is_alive(self) -> bool:
        return self.hp > 0

    def take_damage(self, amount: int):
        self.hp = max(0, self.hp - amount)