import os
import pygame
import random

pygame.init()

# Virtual game canvas (keeps all game math & layout consistent across every screen)
WIDTH, HEIGHT = 480, 320

# Detect the Raspberry Pi's active display resolution safely
info = pygame.display.Info()
REAL_W = info.current_w if info.current_w > 0 else 640
REAL_H = info.current_h if info.current_h > 0 else 480

# Open at 85% of the screen's supported resolution so title bar & taskbar always fit
win_w = max(min(REAL_W, 240), int(REAL_W * 0.85))
win_h = max(min(REAL_H, 160), int(REAL_H * 0.85))

real_screen = pygame.display.set_mode((win_w, win_h), pygame.RESIZABLE)
screen = pygame.Surface((WIDTH, HEIGHT))

pygame.display.set_caption("Pi Tetris")
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 24)
small_font = pygame.font.SysFont(None, 18)
btn_font = pygame.font.SysFont(None, 26)

# Center Playfield (10x20 blocks at 15px each = 150x300)
COLS, ROWS = 10, 20
BLOCK = 15
BOARD_X = 165
BOARD_Y = 10

SHAPES = [
    ([[1, 1, 1, 1]], (0, 240, 240)),          # I - Cyan
    ([[1, 1], [1, 1]], (240, 240, 0)),        # O - Yellow
    ([[0, 1, 0], [1, 1, 1]], (160, 0, 240)),  # T - Purple
    ([[1, 0, 0], [1, 1, 1]], (0, 0, 240)),    # J - Blue
    ([[0, 0, 1], [1, 1, 1]], (240, 160, 0)),  # L - Orange
    ([[0, 1, 1], [1, 1, 0]], (0, 240, 0)),    # S - Green
    ([[1, 1, 0], [0, 1, 1]], (240, 0, 0))     # Z - Red
]

# Left Thumb Controls (Movement)
btn_left  = pygame.Rect(12, 165, 68, 140)
btn_right = pygame.Rect(86, 165, 68, 140)

# Right Thumb Controls (Action)
btn_rotate = pygame.Rect(330, 165, 68, 140)
btn_drop   = pygame.Rect(404, 165, 64, 140)

def to_virtual(pos):
    """Maps current window tap/click coordinates onto the 480x320 game canvas."""
    cur_w, cur_h = real_screen.get_size()
    return int(pos[0] * WIDTH / max(1, cur_w)), int(pos[1] * HEIGHT / max(1, cur_h))

def ensure_icon():
    """Generates a custom T-block app icon in the script folder if missing."""
    try:
        icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.png")
        if not os.path.exists(icon_path):
            surf = pygame.Surface((64, 64))
            surf.fill((22, 26, 36))
            blocks = [(24, 14), (8, 30), (24, 30), (40, 30)]
            for bx, by in blocks:
                pygame.draw.rect(surf, (170, 30, 250), (bx, by, 15, 15))
                pygame.draw.rect(surf, (220, 140, 255), (bx, by, 15, 15), 1)
            pygame.image.save(surf, icon_path)
    except Exception:
        pass

ensure_icon()

def new_piece():
    shape, color = random.choice(SHAPES)
    return {
        "shape": [row[:] for row in shape],
        "color": color,
        "x": COLS // 2 - len(shape[0]) // 2,
        "y": 0
    }

def valid_move(grid, piece, dx=0, dy=0, rotated=None):
    shape = rotated if rotated else piece["shape"]
    for r, row in enumerate(shape):
        for c, cell in enumerate(row):
            if cell:
                nx, ny = piece["x"] + c + dx, piece["y"] + r + dy
                if nx < 0 or nx >= COLS or ny >= ROWS:
                    return False
                if ny >= 0 and grid[ny][nx]:
                    return False
    return True

def rotate(shape):
    return [list(row) for row in zip(*shape[::-1])]

def try_rotate(grid, piece):
    rot = rotate(piece["shape"])
    for kick in (0, -1, 1, -2, 2):
        if valid_move(grid, piece, dx=kick, rotated=rot):
            piece["x"] += kick
            piece["shape"] = rot
            return

def get_ghost_y(grid, piece):
    ghost_y = piece["y"]
    while valid_move(grid, piece, dy=(ghost_y - piece["y"] + 1)):
        ghost_y += 1
    return ghost_y

def reset_game():
    return [[None for _ in range(COLS)] for _ in range(ROWS)], new_piece(), new_piece(), 0, 0, 450, False

def draw_button(rect, label, bg_color, pressed=False, text_color=(255, 255, 255)):
    color = tuple(min(255, c + 30) for c in bg_color) if pressed else bg_color
    pygame.draw.rect(screen, color, rect)
    pygame.draw.rect(screen, (110, 125, 155), rect, 2)
    txt = btn_font.render(label, True, text_color)
    screen.blit(txt, txt.get_rect(center=rect.center))

grid, current, next_piece, score, lines_cleared, fall_speed, game_over = reset_game()
fall_time = 0
held_dir = 0
hold_timer = 0
touch_active = False

running = True
while running:
    dt = clock.tick(60)
    fall_time += dt

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        # --- WINDOW RESIZE / MAXIMIZE SUPPORT (Pygame 1.9.x & 2.x safe) ---
        elif event.type == pygame.VIDEORESIZE:
            new_w = max(160, event.w)
            new_h = max(120, event.h)
            if pygame.version.vernum[0] < 2:
                real_screen = pygame.display.set_mode((new_w, new_h), pygame.RESIZABLE)

        # --- TOUCH / MOUSE DOWN ---
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            touch_active = True
            pos = to_virtual(event.pos)
            if game_over:
                grid, current, next_piece, score, lines_cleared, fall_speed, game_over = reset_game()
            else:
                if btn_left.collidepoint(pos):
                    held_dir = -1
                    hold_timer = 0
                    if valid_move(grid, current, dx=-1):
                        current["x"] -= 1
                elif btn_right.collidepoint(pos):
                    held_dir = 1
                    hold_timer = 0
                    if valid_move(grid, current, dx=1):
                        current["x"] += 1
                elif btn_rotate.collidepoint(pos):
                    try_rotate(grid, current)
                elif btn_drop.collidepoint(pos):
                    current["y"] = get_ghost_y(grid, current)
                    fall_time = fall_speed

        # --- TOUCH / MOUSE RELEASE ---
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            touch_active = False
            held_dir = 0
            hold_timer = 0

        # --- TOUCH DRAG ON PLAYFIELD OR BUTTON SLIDE-OFF ---
        elif event.type == pygame.MOUSEMOTION and touch_active and not game_over:
            pos = to_virtual(event.pos)
            mx, my = pos
            # Cancel button hold if finger slides off the button
            if held_dir == -1 and not btn_left.collidepoint(pos):
                held_dir = 0
            elif held_dir == 1 and not btn_right.collidepoint(pos):
                held_dir = 0
            # Direct finger-drag steering on the board
            if BOARD_X <= mx < BOARD_X + (COLS * BLOCK) and BOARD_Y <= my < BOARD_Y + (ROWS * BLOCK):
                target_col = (mx - BOARD_X) // BLOCK - len(current["shape"][0]) // 2
                while current["x"] < target_col and valid_move(grid, current, dx=1):
                    current["x"] += 1
                while current["x"] > target_col and valid_move(grid, current, dx=-1):
                    current["x"] -= 1

        # --- KEYBOARD BACKUP ---
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False
            elif game_over and event.key == pygame.K_r:
                grid, current, next_piece, score, lines_cleared, fall_speed, game_over = reset_game()
            elif not game_over:
                if event.key == pygame.K_LEFT and valid_move(grid, current, dx=-1):
                    current["x"] -= 1
                elif event.key == pygame.K_RIGHT and valid_move(grid, current, dx=1):
                    current["x"] += 1
                elif event.key == pygame.K_DOWN and valid_move(grid, current, dy=1):
                    current["y"] += 1
                elif event.key == pygame.K_UP:
                    try_rotate(grid, current)
                elif event.key == pygame.K_SPACE:
                    current["y"] = get_ghost_y(grid, current)
                    fall_time = fall_speed

    # Hold-to-slide auto-repeat when holding < or > button
    if not game_over and held_dir != 0:
        hold_timer += dt
        if hold_timer > 180:
            if valid_move(grid, current, dx=held_dir):
                current["x"] += held_dir
            hold_timer = 115

    # Gravity & Piece Locking
    if not game_over and fall_time >= fall_speed:
        fall_time = 0
        if valid_move(grid, current, dy=1):
            current["y"] += 1
        else:
            for r, row in enumerate(current["shape"]):
                for c, cell in enumerate(row):
                    if cell and current["y"] + r >= 0:
                        grid[current["y"] + r][current["x"] + c] = current["color"]

            new_grid = [row for row in grid if any(cell is None for cell in row)]
            cleared = ROWS - len(new_grid)
            if cleared:
                lines_cleared += cleared
                score += (cleared ** 2) * 100
                fall_speed = max(100, 450 - (lines_cleared * 15))
                grid = [[None for _ in range(COLS)] for _ in range(cleared)] + new_grid

            current, next_piece = next_piece, new_piece()
            if not valid_move(grid, current):
                game_over = True

    # Render Background & Playfield onto 480x320 canvas
    screen.fill((16, 18, 26))
    pygame.draw.rect(screen, (28, 32, 44), (BOARD_X, BOARD_Y, COLS * BLOCK, ROWS * BLOCK))
    pygame.draw.rect(screen, (70, 80, 105), (BOARD_X - 1, BOARD_Y - 1, COLS * BLOCK + 2, ROWS * BLOCK + 2), 1)

    for r in range(ROWS):
        for c in range(COLS):
            if grid[r][c]:
                pygame.draw.rect(screen, grid[r][c], (BOARD_X + c * BLOCK + 1, BOARD_Y + r * BLOCK + 1, BLOCK - 2, BLOCK - 2))

    if not game_over:
        ghost_y = get_ghost_y(grid, current)
        for r, row in enumerate(current["shape"]):
            for c, cell in enumerate(row):
                if cell:
                    pygame.draw.rect(screen, (85, 95, 115), (BOARD_X + (current["x"] + c) * BLOCK + 1, BOARD_Y + (ghost_y + r) * BLOCK + 1, BLOCK - 2, BLOCK - 2), 1)
                    pygame.draw.rect(screen, current["color"], (BOARD_X + (current["x"] + c) * BLOCK + 1, BOARD_Y + (current["y"] + r) * BLOCK + 1, BLOCK - 2, BLOCK - 2))

    # Left Panel: Score & Lines
    screen.blit(small_font.render("SCORE", True, (150, 165, 190)), (16, 16))
    screen.blit(font.render(f"{score}", True, (255, 255, 255)), (16, 36))
    screen.blit(small_font.render("LINES", True, (150, 165, 190)), (16, 75))
    screen.blit(font.render(f"{lines_cleared}", True, (255, 255, 255)), (16, 95))

    # Right Panel: Next Piece
    screen.blit(small_font.render("NEXT", True, (150, 165, 190)), (332, 16))
    for r, row in enumerate(next_piece["shape"]):
        for c, cell in enumerate(row):
            if cell:
                pygame.draw.rect(screen, next_piece["color"], (332 + c * 16, 40 + r * 16, 14, 14))

    # Bottom-Left & Bottom-Right Thumb Buttons
    if game_over:
        draw_button(pygame.Rect(12, 165, 142, 140), "GAME OVER", (140, 45, 50))
        draw_button(pygame.Rect(330, 165, 138, 140), "RETRY", (40, 145, 85))
    else:
        draw_button(btn_left, "<", (45, 52, 70), pressed=(held_dir == -1))
        draw_button(btn_right, ">", (45, 52, 70), pressed=(held_dir == 1))
        draw_button(btn_rotate, "ROT", (55, 75, 120))
        draw_button(btn_drop, "DROP", (165, 55, 55))

    # Scale virtual canvas to match current window dimensions cleanly
    cur_w, cur_h = real_screen.get_size()
    if cur_w > 0 and cur_h > 0:
        scaled_surf = pygame.transform.scale(screen, (cur_w, cur_h))
        real_screen.blit(scaled_surf, (0, 0))
        pygame.display.flip()

pygame.quit()
