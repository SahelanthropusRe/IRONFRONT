import pygame
from dataclasses import dataclass
@dataclass
class MachineModel:
    name: str
    max_hp: int
    attack: int
    attack_range: int
    move_points: int
    points: int  # NEW: team cost

# BALANCED STATS + POINT COSTS
MACHINE_MODELS = {
    "VANGUARD":      MachineModel("VANGUARD", 10, 3, 1, 3, points=2),
    "SKIRMISHER":     MachineModel("SKIRMISHER", 8, 4, 2, 2, points=3),
    "HEAVY INFANTRY":  MachineModel("HEAVY INFANTRY", 14, 5, 1, 2, points=4),
    "SIEGE WALKER":   MachineModel("SIEGE WALKER", 14, 6, 2, 1, points=6),
}

MACHINE_VISUALS = {
    "VANGUARD":     {"shape": "triangle", "label": "V"},
    "SKIRMISHER":    {"shape": "square",   "label": "S"},
    "HEAVY INFANTRY": {"shape": "hex",      "label": "HI"},
    "SIEGE WALKER":  {"shape": "circle",   "label": "SW"},
}

MACHINE_KEYS = {
    pygame.K_1: "VANGUARD",
    pygame.K_2: "SKIRMISHER",
    pygame.K_3: "HEAVY INFANTRY",
    pygame.K_4: "SIEGE WALKER",
}

@dataclass
class Piece:
    model: MachineModel
    owner: int
    hp: int
    x: int
    y: int

    def alive(self):
        return self.hp > 0
