from assistant import get_player_advice
from typing import List
import pygame
from config import *
from game import Game
from draw import calc_team_points, draw_game, draw_team_select_screen, random_team
from machines import MACHINE_KEYS
from input_utils import mouse_to_grid

def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("IRONFRONT(Team Select)")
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
                    print("KEY PRESSED:", pygame.key.name(event.key))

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
                    if event.key == pygame.K_h:
                        print("CALLING ASSISTANT")
                        game.message = get_player_advice(game)
                        print("ASSISTANT RETURNED:", game.message)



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
