from dataclasses import dataclass
from machines import MachineModel
@dataclass
class Piece:
    model: MachineModel
    owner: int
    hp: int
    x: int
    y: int

    def alive(self):
        return self.hp > 0
