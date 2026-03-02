# state_encoder.py

def encode_game_state(game) -> str:
    lines = []

    lines.append(f"Turn: Player {game.turn}")
    lines.append("")

    # --- Board ---
    lines.append("Board terrain:")
    for y in range(len(game.board)):
        row = []
        for x in range(len(game.board[y])):
            row.append(game.board[y][x][0])  # P/F/H/W/M
        lines.append(" ".join(row))

    lines.append("")
    lines.append("Units:")

    for p in game.pieces:
        if not p.alive():
            continue
        lines.append(
            f"- Player {p.owner} {p.model.name} "
            f"at ({p.x},{p.y}) HP:{p.hp} "
            f"ATK:{p.model.attack} RNG:{p.model.attack_range} MOV:{p.model.move_points}"
        )

    if game.selected:
        lines.append("")
        lines.append(
            f"Selected unit: Player {game.selected.owner} "
            f"{game.selected.model.name} at ({game.selected.x},{game.selected.y})"
        )

    return "\n".join(lines)
