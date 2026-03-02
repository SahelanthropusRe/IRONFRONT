import random
from typing import List, Tuple, Optional
from config import GRID_SIZE
from terrain import TERRAIN_INFO, generate_random_board
from machines import MACHINE_MODELS
from piece import Piece
from ai import load_ai_memory, save_ai_memory, ai_learn


class Game:
    def __init__(self, p1_team: Optional[List[str]] = None):
        self.show_assistant = False
        self.assistant_message = ""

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
