import math
import random
from game import Game
import pygame
from typing import List
from config import GRID_SIZE, HEIGHT, PANEL_COLLAPSED_W, SIDE_PANEL_W, TEAM_POINT_LIMIT, TEAM_SIZE, TILE_SIZE, TOP_UI
from machines import MACHINE_MODELS, MACHINE_VISUALS

def wrap_text(text, font, max_width):
    words = text.split(" ")
    lines = []
    current = ""

    for word in words:
        test = current + word + " "
        if font.size(test)[0] <= max_width:
            current = test
        else:
            lines.append(current)
            current = word + " "
    if current:
        lines.append(current)
    return lines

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
    # --- ASSISTANT ADVICE ---
    if hasattr(game, "assistant_message") and game.assistant_message:
        y += 18
        draw_text(screen, "ASSISTANT", panel_x + 12, y, font)
        y += 26

        wrapped = wrap_text(
            game.assistant_message,
            small_font,
            panel_w - 24
            )

        for line in wrapped:
            draw_text(
                screen,
                line,
                panel_x + 12,
                y,
                small_font,
                (180, 220, 255)  # soft blue
            )
            y += 20


    for line in rules:
        draw_text(screen, line, panel_x + 12, y, small_font)
        y += 22
        
    if hasattr(game, "assistant_message") and game.assistant_message:
        y += 16
        draw_text(screen, "ASSISTANT", panel_x + 12, y, font)
        y += 26

        wrapped = wrap_text(
        game.assistant_message,
        small_font,
        panel_w - 24
        )

        for line in wrapped:
            draw_text(
                screen,
                line,
                panel_x + 12,
                y,
                small_font,
                (180, 220, 255)  # soft blue for AI text
            )
            y += 20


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