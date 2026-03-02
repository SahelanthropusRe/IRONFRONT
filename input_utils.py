
from config import GRID_SIZE, TILE_SIZE, TOP_UI


def mouse_to_grid(mx, my):
    if my < TOP_UI:
        return None
    gx = mx // TILE_SIZE
    gy = (my - TOP_UI) // TILE_SIZE
    if 0 <= gx < GRID_SIZE and 0 <= gy < GRID_SIZE:
        return (gx, gy)
    return None