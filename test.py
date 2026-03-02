import pygame
import json
import os
import random
import math
from dataclasses import dataclass
from typing import List, Tuple, Optional

# -------------------------
# CONFIG
# -------------------------
GRID_SIZE = 8
TILE_SIZE = 70
TOP_UI = 90

SIDE_PANEL_W = 260
PANEL_COLLAPSED_W = 36

WIDTH = GRID_SIZE * TILE_SIZE + SIDE_PANEL_W
HEIGHT = GRID_SIZE * TILE_SIZE + TOP_UI
FPS = 60

# Team selection config
TEAM_SIZE = 4
TEAM_POINT_LIMIT = 10  # total allowed points for your team
# -------------------------
# AI LEARNING (ADD ONLY)
# -------------------------
AI_MEMORY_FILE = "ai_memory.json"

DEFAULT_AI_MEMORY = {
    "aggression": 1.0,
    "terrain_bias": 1.0,
    "range_bias": 1.0
}

def load_ai_memory():
    if os.path.exists(AI_MEMORY_FILE):
        with open(AI_MEMORY_FILE, "r") as f:
            return json.load(f)
    return DEFAULT_AI_MEMORY.copy()

def save_ai_memory(mem):
    with open(AI_MEMORY_FILE, "w") as f:
        json.dump(mem, f, indent=2)


# -------------------------
# TERRAIN
# -------------------------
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

# -------------------------
# MACHINES
# -------------------------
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
    "VANGUARD":     {"shape": "triangle", "label": "CH"},
    "SKIRMISHER":    {"shape": "square",   "label": "SC"},
    "HEAVY INFANTRY": {"shape": "hex",      "label": "BB"},
    "SIEGE WALKER":  {"shape": "circle",   "label": "TJ"},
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

# -------------------------
# GAME
# -------------------------
class Game:
    def __init__(self, p1_team: Optional[List[str]] = None):
        self.board = generate_random_board()
        self.pieces: List[Piece] = []
        self.turn = 1
        self.selected: Optional[Piece] = None
        self.valid_moves: List[Tuple[int, int]] = []
        self.message = "Player 1 turn: Click your piece"

        self.attack_fx_timer = 0
        self.attack_from = None
        self.attack_to = None
        self.hit_flash_timer = 0
        self.shake_timer = 0

        self.player_has_moved = False
        self.panel_open = True

        self.p1_team = p1_team if p1_team else ["VANGUARD", "VANGUARD", "SKIRMISHER", "HEAVY INFANTRY"]
        self.spawn_default()
        self.ai_memory = load_ai_memory()
        self.ai_last_action = None
        save_ai_memory(self.ai_memory)

        # -------------------------
    # AI LEARNING
    # -------------------------
    def ai_learn(self, success: bool):
        delta = 0.05

        if success:
            self.ai_memory["aggression"] += delta
            self.ai_memory["range_bias"] += delta
        else:
            self.ai_memory["aggression"] -= delta
            self.ai_memory["terrain_bias"] += delta

        for k in self.ai_memory:
            self.ai_memory[k] = max(0.3, min(3.0, self.ai_memory[k]))

       

    def in_bounds(self, x, y):
        return 0 <= x < GRID_SIZE and 0 <= y < GRID_SIZE

    def terrain_at(self, x, y):
        return self.board[y][x]

    def piece_at(self, x, y) -> Optional[Piece]:
        for p in self.pieces:
            if p.alive() and p.x == x and p.y == y:
                return p
        return None

    def spawn_piece(self, owner, model_name, x, y):
        if self.terrain_at(x, y) in ["WATER", "MOUNTAIN"]:
            return False
        if self.piece_at(x, y):
            return False
        model = MACHINE_MODELS[model_name]
        self.pieces.append(Piece(model, owner, model.max_hp, x, y))
        return True

    def spawn_default(self):
        # Player spawn positions (bottom-left area)
        spawn_p1 = [(0, GRID_SIZE-1), (1, GRID_SIZE-1), (0, GRID_SIZE-2), (1, GRID_SIZE-2)]
        # AI spawn positions (top-right area)
        spawn_p2 = [(GRID_SIZE-1, 0), (GRID_SIZE-2, 0), (GRID_SIZE-1, 1), (GRID_SIZE-2, 1)]

        # AI team (fixed, balanced)
        p2_team = ["VANGUARD", "SKIRMISHER", "SIEGE WALKER", "VANGUARD"]

        # Spawn Player 1
        for i, name in enumerate(self.p1_team):
            x, y = spawn_p1[i % len(spawn_p1)]
            for _ in range(50):
                if self.spawn_piece(1, name, x, y):
                    break
                x = min(GRID_SIZE-1, x + random.choice([0, 1]))
                y = max(0, y - random.choice([0, 1]))

        # Spawn Player 2
        for i, name in enumerate(p2_team):
            x, y = spawn_p2[i % len(spawn_p2)]
            for _ in range(50):
                if self.spawn_piece(2, name, x, y):
                    break
                x = max(0, x - random.choice([0, 1]))
                y = min(GRID_SIZE-1, y + random.choice([0, 1]))

    def winner(self):
        p1 = any(p.alive() and p.owner == 1 for p in self.pieces)
        p2 = any(p.alive() and p.owner == 2 for p in self.pieces)
        if p1 and not p2:
            return 1
        if p2 and not p1:
            return 2
        return None

    def distance(self, a: Piece, b: Piece):
        return abs(a.x - b.x) + abs(a.y - b.y)

    def calc_valid_moves(self, piece: Piece):
        start = (piece.x, piece.y)
        max_mp = piece.model.move_points

        visited = {start: 0}
        frontier = [start]

        while frontier:
            cx, cy = frontier.pop(0)
            spent = visited[(cx, cy)]

            for dx, dy in [(1,0), (-1,0), (0,1), (0,-1)]:
                nx, ny = cx + dx, cy + dy
                if not self.in_bounds(nx, ny):
                    continue

                terrain = self.terrain_at(nx, ny)
                cost = TERRAIN_INFO[terrain]["move_cost"]
                if cost >= 999:
                    continue

                if self.piece_at(nx, ny) is not None and (nx, ny) != start:
                    continue

                new_spent = spent + cost
                if new_spent <= max_mp:
                    if (nx, ny) not in visited or new_spent < visited[(nx, ny)]:
                        visited[(nx, ny)] = new_spent
                        frontier.append((nx, ny))

        self.valid_moves = [pos for pos in visited.keys() if pos != start]

    def valid_attacks(self, attacker: Piece) -> List[Piece]:
        targets = []
        for p in self.pieces:
            if p.alive() and p.owner != attacker.owner:
                if self.distance(attacker, p) <= attacker.model.attack_range:
                    targets.append(p)
        return targets

    def evaluate_position(self, piece: Piece, x: int, y: int) -> float:
        enemies = [p for p in self.pieces if p.alive() and p.owner == 1]
        if not enemies:
            return 0

        closest_enemy = min(enemies, key=lambda e: abs(x - e.x) + abs(y - e.y))
        dist = abs(x - closest_enemy.x) + abs(y - closest_enemy.y)

        defense_bonus = TERRAIN_INFO[self.terrain_at(x, y)]["def_bonus"]
        in_range_bonus = 6 if dist <= piece.model.attack_range else 0

        return (12 - dist) + (defense_bonus * 2.0) + in_range_bonus

    def start_attack_fx(self, attacker: Piece, target: Piece):
        self.attack_fx_timer = 18
        self.hit_flash_timer = 14
        self.shake_timer = 10
        self.attack_from = (attacker.x, attacker.y)
        self.attack_to = (target.x, target.y)

    def attack(self, attacker: Piece, target: Piece):
        self.start_attack_fx(attacker, target)

        defense = TERRAIN_INFO[self.terrain_at(target.x, target.y)]["def_bonus"]
        dmg = max(1, attacker.model.attack - defense)
        target.hp -= dmg
        self.message = f"{attacker.model.name} hits {target.model.name} for {dmg}!"
        if target.hp <= 0:
            self.message += f" {target.model.name} destroyed!"

    def end_turn(self):
        self.selected = None
        self.valid_moves = []
        self.player_has_moved = False

        self.turn = 2 if self.turn == 1 else 1
        if self.turn == 1:
            self.message = "Player 1 turn: Click your piece"
        else:
            self.message = "AI thinking..."

    def ai_turn(self):
        ai_pieces = [p for p in self.pieces if p.alive() and p.owner == 2]
        enemies = [p for p in self.pieces if p.alive() and p.owner == 1]
        if not ai_pieces or not enemies:
            return

        best_attack = None  # (attacker, target, dmg)
        for piece in ai_pieces:
            targets = self.valid_attacks(piece)
            for t in targets:
                defense = TERRAIN_INFO[self.terrain_at(t.x, t.y)]["def_bonus"]
                dmg = max(1, piece.model.attack - defense)
                if best_attack is None or dmg > best_attack[2]:
                    best_attack = (piece, t, dmg)

        if best_attack:
            attacker, target, _ = best_attack
            self.attack(attacker, target)
            self.ai_learn(success=True)
            save_ai_memory(self.ai_memory)
            return


        best_choice = None
        for piece in ai_pieces:
            self.calc_valid_moves(piece)
            for (mx, my) in self.valid_moves:
                score = self.evaluate_position(piece, mx, my)
                if best_choice is None or score > best_choice[0]:
                    best_choice = (score, piece, (mx, my))

        if not best_choice:
            self.message = "AI skips (no moves)"
            self.ai_learn(success=False)
            save_ai_memory(self.ai_memory)
            return


        _, chosen_piece, (nx, ny) = best_choice
        chosen_piece.x, chosen_piece.y = nx, ny
        self.message = f"AI moves {chosen_piece.model.name}"

        targets = self.valid_attacks(chosen_piece)
        if targets:
            target = random.choice(targets)
            self.attack(chosen_piece, target)

    def update_fx(self):
        if self.attack_fx_timer > 0:
            self.attack_fx_timer -= 1
        if self.hit_flash_timer > 0:
            self.hit_flash_timer -= 1
        if self.shake_timer > 0:
            self.shake_timer -= 1

# -------------------------
# DRAWING HELPERS
# -------------------------
def draw_text(screen, text, x, y, font, color=(230, 230, 230)):
    img = font.render(text, True, color)
    screen.blit(img, (x, y))

def terrain_color(t):
    if t == "PLAIN": return (70, 70, 70)
    if t == "FOREST": return (40, 90, 40)
    if t == "HILL": return (120, 100, 40)
    if t == "WATER": return (30, 60, 120)
    if t == "MOUNTAIN": return (90, 90, 90)
    return (60, 60, 60)

def owner_color(owner):
    return (220, 60, 60) if owner == 1 else (60, 120, 220)

def cell_center(x, y):
    cx = x * TILE_SIZE + TILE_SIZE // 2
    cy = TOP_UI + y * TILE_SIZE + TILE_SIZE // 2
    return cx, cy

def polygon_points(center, radius, sides, rotation_deg=0):
    cx, cy = center
    pts = []
    rot = math.radians(rotation_deg)
    for i in range(sides):
        ang = rot + (2 * math.pi * i / sides)
        px = cx + radius * math.cos(ang)
        py = cy + radius * math.sin(ang)
        pts.append((px, py))
    return pts

def draw_machine_shape(screen, piece, center, radius, color):
    name = piece.model.name
    shape = MACHINE_VISUALS.get(name, {"shape": "circle"})["shape"]

    if shape == "circle":
        pygame.draw.circle(screen, color, center, radius)
    elif shape == "square":
        rect = pygame.Rect(0, 0, radius * 2, radius * 2)
        rect.center = center
        pygame.draw.rect(screen, color, rect)
    elif shape == "triangle":
        cx, cy = center
        pts = [(cx, cy - radius), (cx - radius, cy + radius), (cx + radius, cy + radius)]
        pygame.draw.polygon(screen, color, pts)
    elif shape == "hex":
        pts = polygon_points(center, radius, 6, rotation_deg=30)
        pygame.draw.polygon(screen, color, pts)
    else:
        pygame.draw.circle(screen, color, center, radius)

def draw_attack_fx(screen, game: Game, offset_x=0, offset_y=0):
    if game.attack_fx_timer <= 0 or not game.attack_from or not game.attack_to:
        return

    ax, ay = game.attack_from
    tx, ty = game.attack_to

    a_pos = cell_center(ax, ay)
    t_pos = cell_center(tx, ty)

    a_pos = (a_pos[0] + offset_x, a_pos[1] + offset_y)
    t_pos = (t_pos[0] + offset_x, t_pos[1] + offset_y)

    pygame.draw.line(screen, (255, 230, 120), a_pos, t_pos, 6)
    pygame.draw.circle(screen, (255, 255, 255), t_pos, 10)

def draw_rulebook_panel(screen, game: Game, font, small_font):
    panel_w = SIDE_PANEL_W if game.panel_open else PANEL_COLLAPSED_W
    panel_x = GRID_SIZE * TILE_SIZE
    panel_rect = pygame.Rect(panel_x, 0, panel_w, HEIGHT)

    pygame.draw.rect(screen, (22, 22, 22), panel_rect)
    pygame.draw.rect(screen, (35, 35, 35), panel_rect, 2)

    btn_rect = pygame.Rect(panel_x + 6, 6, panel_w - 12, 32)
    pygame.draw.rect(screen, (35, 35, 35), btn_rect)
    pygame.draw.rect(screen, (55, 55, 55), btn_rect, 2)

    arrow = "<" if game.panel_open else ">"
    draw_text(screen, f"{arrow} Rules (TAB)", panel_x + 12, 12, small_font)

    if not game.panel_open:
        return

    y = 50
    draw_text(screen, "RULEBOOK", panel_x + 12, y, font)
    y += 32

    rules = [
        "1) Click your piece to select",
        "2) Highlighted tiles = valid moves",
        "3) Red outline = attackable enemy",
        "4) Terrain defense:",
        "   Forest +1, Hill +2",
        "5) Water/Mountain blocked",
        "6) SPACE ends your turn",
        "7) R restarts the match",
        "",
        "Pick team before match: 1-4 keys",
    ]

    for line in rules:
        draw_text(screen, line, panel_x + 12, y, small_font)
        y += 22

def draw_game(screen, game: Game, font, small_font):
    shake_x = random.randint(-4, 4) if game.shake_timer > 0 else 0
    shake_y = random.randint(-4, 4) if game.shake_timer > 0 else 0

    screen.fill((18, 18, 18))

    pygame.draw.rect(screen, (25, 25, 25), (0, 0, GRID_SIZE*TILE_SIZE, TOP_UI))
    draw_text(screen, game.message, 12, 12, font)

    if game.selected:
        p = game.selected
        draw_text(
            screen,
            f"Selected: P{p.owner} {p.model.name} HP:{p.hp} ATK:{p.model.attack} RNG:{p.model.attack_range} MOV:{p.model.move_points}",
            12, 48, small_font
        )
    else:
        draw_text(
            screen,
            "Controls: Click piece -> move then attack | SPACE end turn | TAB rules",
            12, 48, small_font
        )

    for y in range(GRID_SIZE):
        for x in range(GRID_SIZE):
            t = game.terrain_at(x, y)
            rect = pygame.Rect(x*TILE_SIZE + shake_x, TOP_UI + y*TILE_SIZE + shake_y, TILE_SIZE, TILE_SIZE)
            pygame.draw.rect(screen, terrain_color(t), rect)
            pygame.draw.rect(screen, (25, 25, 25), rect, 2)

            label = small_font.render(t[0], True, (200, 200, 200))
            screen.blit(label, (rect.x + 6, rect.y + 6))

    for (mx, my) in game.valid_moves:
        rect = pygame.Rect(mx*TILE_SIZE + shake_x, TOP_UI + my*TILE_SIZE + shake_y, TILE_SIZE, TILE_SIZE)
        pygame.draw.rect(screen, (200, 200, 200), rect, 3)

    attackable_positions = set()
    if game.selected:
        for t in game.valid_attacks(game.selected):
            attackable_positions.add((t.x, t.y))

    for p in game.pieces:
        if not p.alive():
            continue

        cx = p.x*TILE_SIZE + TILE_SIZE//2 + shake_x
        cy = TOP_UI + p.y*TILE_SIZE + TILE_SIZE//2 + shake_y
        center = (cx, cy)

        draw_machine_shape(screen, p, center, TILE_SIZE//3, owner_color(p.owner))

        label = MACHINE_VISUALS.get(p.model.name, {"label": p.model.name[:2].upper()})["label"]
        txt = small_font.render(label, True, (0, 0, 0))
        screen.blit(txt, (cx - txt.get_width()//2, cy - txt.get_height()//2))

        bar_w = TILE_SIZE - 14
        bar_h = 8
        bx = p.x*TILE_SIZE + 7 + shake_x
        by = TOP_UI + p.y*TILE_SIZE + TILE_SIZE - 14 + shake_y
        pygame.draw.rect(screen, (40, 40, 40), (bx, by, bar_w, bar_h))
        hp_ratio = max(0, p.hp) / p.model.max_hp
        pygame.draw.rect(screen, (200, 200, 200), (bx, by, int(bar_w * hp_ratio), bar_h))

        if game.selected == p:
            pygame.draw.circle(screen, (240, 240, 240), center, TILE_SIZE//3 + 6, 3)
            ring_radius = (p.model.attack_range * TILE_SIZE) + TILE_SIZE//3
            pygame.draw.circle(screen, (180, 180, 180), center, ring_radius, 2)

        if (p.x, p.y) in attackable_positions:
            pygame.draw.circle(screen, (255, 80, 80), center, TILE_SIZE//3 + 8, 3)

        if game.hit_flash_timer > 0 and game.attack_to == (p.x, p.y):
            pygame.draw.circle(screen, (255, 255, 255), center, TILE_SIZE//3 + 12, 4)

    draw_attack_fx(screen, game, offset_x=shake_x, offset_y=shake_y)
    draw_rulebook_panel(screen, game, font, small_font)

def draw_team_select_screen(screen, font, small_font, team, points_used):
    screen.fill((15, 15, 15))
    draw_text(screen, "TEAM SELECTION", 20, 20, font)
    draw_text(screen, f"Pick {TEAM_SIZE} machines (Points limit: {TEAM_POINT_LIMIT})", 20, 55, small_font)

    y = 100
    draw_text(screen, "Press:", 20, y, small_font)
    y += 28
    draw_text(screen, "1 = VANGUARD (2 pts)", 40, y, small_font); y += 24
    draw_text(screen, "2 = SKIRMISHER (3 pts)", 40, y, small_font); y += 24
    draw_text(screen, "3 = HEAVY INFANTRY (4 pts)", 40, y, small_font); y += 24
    draw_text(screen, "4 = SIEGE WALKER (6 pts)", 40, y, small_font); y += 24

    y += 20
    draw_text(screen, "BACKSPACE = remove last pick", 20, y, small_font); y += 24
    draw_text(screen, "R = random team", 20, y, small_font); y += 24
    draw_text(screen, "ENTER = start match", 20, y, small_font); y += 24

    y += 20
    draw_text(screen, f"Your Team: {team}", 20, y, small_font); y += 24
    draw_text(screen, f"Points Used: {points_used}/{TEAM_POINT_LIMIT}", 20, y, small_font)

def calc_team_points(team: List[str]) -> int:
    return sum(MACHINE_MODELS[name].points for name in team)

def random_team():
    choices = list(MACHINE_MODELS.keys())
    team = []
    while len(team) < TEAM_SIZE:
        pick = random.choice(choices)
        if calc_team_points(team + [pick]) <= TEAM_POINT_LIMIT:
            team.append(pick)
    return team

# -------------------------
# INPUT HELPERS
# -------------------------
def mouse_to_grid(mx, my):
    if my < TOP_UI:
        return None
    gx = mx // TILE_SIZE
    gy = (my - TOP_UI) // TILE_SIZE
    if 0 <= gx < GRID_SIZE and 0 <= gy < GRID_SIZE:
        return (gx, gy)
    return None

# -------------------------
# MAIN
# -------------------------
def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Machine Strike - Visual Clone (Team Select)")
    clock = pygame.time.Clock()

    font = pygame.font.SysFont(None, 34)
    small_font = pygame.font.SysFont(None, 22)

    # --- TEAM SELECTION STATE ---
    selecting_team = True
    chosen_team: List[str] = []
    points_used = 0

    game = None
    running = True
    ai_delay = 0

    while running:
        clock.tick(FPS)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            # --- TEAM SELECT INPUT ---
            if selecting_team and event.type == pygame.KEYDOWN:
                if event.key in MACHINE_KEYS:
                    pick = MACHINE_KEYS[event.key]
                    if len(chosen_team) < TEAM_SIZE:
                        new_points = calc_team_points(chosen_team + [pick])
                        if new_points <= TEAM_POINT_LIMIT:
                            chosen_team.append(pick)
                            points_used = new_points
                        else:
                            # simple feedback
                            pass

                if event.key == pygame.K_BACKSPACE and chosen_team:
                    chosen_team.pop()
                    points_used = calc_team_points(chosen_team)

                if event.key == pygame.K_r:
                    chosen_team = random_team()
                    points_used = calc_team_points(chosen_team)

                if event.key == pygame.K_RETURN:
                    if len(chosen_team)>=1:
                        selecting_team = False
                        game = Game(p1_team=chosen_team)

            # --- GAME INPUT ---
            if not selecting_team and game:
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_r:
                        # restart -> go back to team select
                        selecting_team = True
                        chosen_team = []
                        points_used = 0
                        game = None
                        ai_delay = 0

                    if event.key == pygame.K_TAB:
                        game.panel_open = not game.panel_open

                    if event.key == pygame.K_SPACE and game.turn == 1 and not game.winner():
                        game.end_turn()

                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if game.winner():
                        continue

                    panel_w = SIDE_PANEL_W if game.panel_open else PANEL_COLLAPSED_W
                    panel_x = GRID_SIZE * TILE_SIZE
                    btn_rect = pygame.Rect(panel_x + 6, 6, panel_w - 12, 32)
                    if btn_rect.collidepoint(event.pos):
                        game.panel_open = not game.panel_open
                        continue

                    if game.turn != 1:
                        continue

                    pos = mouse_to_grid(*event.pos)
                    if not pos:
                        continue
                    x, y = pos

                    clicked_piece = game.piece_at(x, y)

                    if clicked_piece and clicked_piece.owner == 1 and not game.player_has_moved:
                        game.selected = clicked_piece
                        game.calc_valid_moves(clicked_piece)
                        game.message = f"Selected {clicked_piece.model.name}. Move, then attack (optional)."
                        continue

                    if game.selected:
                        sel = game.selected

                        if clicked_piece and clicked_piece.owner == 2:
                            if game.distance(sel, clicked_piece) <= sel.model.attack_range:
                                game.attack(sel, clicked_piece)
                                game.end_turn()
                            else:
                                game.message = "Target out of range!"
                            continue

                        if (x, y) in game.valid_moves and not game.player_has_moved:
                            sel.x, sel.y = x, y
                            game.player_has_moved = True
                            game.valid_moves = []
                            game.message = f"Moved {sel.model.name}. Now attack or press SPACE to end."
                        else:
                            game.message = "Invalid action."

        # --- AI turn ---
        if not selecting_team and game:
            game.update_fx()

            w = game.winner()
            if w:
                game.message = f"🏆 Player {w} wins! Press R to restart (team select)."

            if game.turn == 2 and not w:
                ai_delay += 1
                if ai_delay > 60:
                    game.ai_turn()
                    game.end_turn()
                    ai_delay = 0

        # --- DRAW ---
        if selecting_team:
            draw_team_select_screen(screen, font, small_font, chosen_team, points_used)
        else:
            draw_game(screen, game, font, small_font)

        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()
