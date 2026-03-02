import random
from config import GRID_SIZE

TERRAIN_TYPES = ["PLAIN", "FOREST", "HILL", "WATER", "MOUNTAIN"]

TERRAIN_INFO = {
    "PLAIN":    {"move_cost": 1, "def_bonus": 0},
    "FOREST":   {"move_cost": 2, "def_bonus": 1},
    "HILL":     {"move_cost": 2, "def_bonus": 2},
    "WATER":    {"move_cost": 999, "def_bonus": 0},
    "MOUNTAIN": {"move_cost": 999, "def_bonus": 3},
}

def generate_random_board(size=GRID_SIZE):
    safe_tiles = [
        (0, size-1), (1, size-1), (0, size-2),
        (size-1, 0), (size-2, 0), (size-1, 1)
    ]

    while True:
        board = []
        for _ in range(size):
            row = []
            for _ in range(size):
                r = random.random()
                if r < 0.08:
                    row.append("WATER")
                elif r < 0.14:
                    row.append("MOUNTAIN")
                else:
                    row.append(random.choice(["PLAIN", "FOREST", "HILL"]))
            board.append(row)

        ok = True
        for (x, y) in safe_tiles:
            if board[y][x] in ["WATER", "MOUNTAIN"]:
                ok = False
                break
        if ok:
            return board
