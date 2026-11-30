import pygame
import math
import os
import sys

pygame.init()
info = pygame.display.Info()
SCREEN_W, SCREEN_H = min(1920, info.current_w), min(1080, info.current_h)
screen = pygame.display.set_mode((SCREEN_W, SCREEN_H), pygame.RESIZABLE)
pygame.display.set_caption("2D Бильярдный стол")
clock = pygame.time.Clock()

TABLE_W = int(SCREEN_W * 0.88)
TABLE_H = TABLE_W // 2
if TABLE_H > int(SCREEN_H * 0.88):
    TABLE_H = int(SCREEN_H * 0.88)
    TABLE_W = TABLE_H * 2

OFFSET_X, OFFSET_Y, SCALE = (SCREEN_W - TABLE_W) // 2, (SCREEN_H - TABLE_H) // 2, TABLE_W / 800
FPS, FRICTION = 60, 0.99
WHITE, GREEN, BLACK = (255, 255, 255), (30, 100, 30), (0, 0, 0)
RED, YELLOW, BLUE = (200, 40, 40), (230, 200, 30), (40, 80, 200)
BG_COLOR, AIM_COLOR = (20, 25, 30), (255, 255, 200)
BALL_RADIUS, BORDER = max(8, int(12 * SCALE)), int(52 * SCALE)
CORNER_POCKET_R = max(18, int(26 * SCALE))
SIDE_POCKET_R = max(14, int(20 * SCALE))

pockets = [
    (OFFSET_X + BORDER, OFFSET_Y + BORDER, CORNER_POCKET_R),
    (OFFSET_X + TABLE_W - BORDER, OFFSET_Y + BORDER, CORNER_POCKET_R),
    (OFFSET_X + TABLE_W // 2, OFFSET_Y + BORDER - int(5 * SCALE), SIDE_POCKET_R),
    (OFFSET_X + BORDER, OFFSET_Y + TABLE_H - BORDER, CORNER_POCKET_R),
    (OFFSET_X + TABLE_W - BORDER, OFFSET_Y + TABLE_H - BORDER, CORNER_POCKET_R),
    (OFFSET_X + TABLE_W // 2, OFFSET_Y + TABLE_H - BORDER + int(5 * SCALE), SIDE_POCKET_R)
]

font_title = pygame.font.SysFont("Arial", max(36, int(34 * SCALE)), bold=True)
font_desc = pygame.font.SysFont("Arial", max(20, int(17 * SCALE)))
font_btn = pygame.font.SysFont("Arial", max(18, int(15 * SCALE)), bold=True)

def load_asset(filename, size, use_alpha=True):
    for folder in [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.expanduser("~"), "Downloads")]:
        path = os.path.join(folder, filename)
        if os.path.exists(path):
            img = pygame.image.load(path)
            return pygame.transform.smoothscale(img.convert_alpha() if use_alpha else img.convert(), size)
    return None

table_img = load_asset("table.png", (TABLE_W, TABLE_H), False)
ball_cue_img = load_asset("ball_cue.png", (BALL_RADIUS * 2, BALL_RADIUS * 2), True)
ball_8_img = load_asset("ball_8.png", (BALL_RADIUS * 2, BALL_RADIUS * 2), True)
cue_img = load_asset("cue.png", (int(240 * SCALE), int(10 * SCALE)), True)

class Ball:
    def __init__(self, x, y, color, image=None):
        self.pos, self.vel = pygame.math.Vector2(x, y), pygame.math.Vector2(0, 0)
        self.color, self.image, self.in_pocket = color, image, False

    def update(self):
        if self.in_pocket: return
        self.pos += self.vel
        self.vel *= FRICTION
        if self.vel.length() < 0.1 * SCALE: self.vel = pygame.math.Vector2(0, 0)

        near_pocket = any(self.pos.distance_to(pygame.math.Vector2(px, py)) < pr * 1.45 for px, py, pr in pockets)
        if not near_pocket:
            l_b, r_b = OFFSET_X + BORDER, OFFSET_X + TABLE_W - BORDER
            t_b, b_b = OFFSET_Y + BORDER, OFFSET_Y + TABLE_H - BORDER
            if self.pos.x - BALL_RADIUS < l_b:
                self.pos.x, self.vel.x = l_b + BALL_RADIUS, -self.vel.x
            elif self.pos.x + BALL_RADIUS > r_b:
                self.pos.x, self.vel.x = r_b - BALL_RADIUS, -self.vel.x
            if self.pos.y - BALL_RADIUS < t_b:
                self.pos.y, self.vel.y = t_b + BALL_RADIUS, -self.vel.y
            elif self.pos.y + BALL_RADIUS > b_b:
                self.pos.y, self.vel.y = b_b - BALL_RADIUS, -self.vel.y

    def draw(self, surface):
        if not self.in_pocket:
            if self.image: surface.blit(self.image, (int(self.pos.x - BALL_RADIUS), int(self.pos.y - BALL_RADIUS)))
            else: pygame.draw.circle(surface, self.color, (int(self.pos.x), int(self.pos.y)), BALL_RADIUS)

def resolve_collisions(balls):
    for i in range(len(balls)):
        for j in range(i + 1, len(balls)):
            b1, b2 = balls[i], balls[j]
            if b1.in_pocket or b2.in_pocket: continue
            diff = b1.pos - b2.pos
            dist = diff.length()
            if 0 < dist < BALL_RADIUS * 2:
                overlap, normal = (BALL_RADIUS * 2 - dist) / 2, diff.normalize()
                b1.pos += normal * overlap
                b2.pos -= normal * overlap
                vel_along = (b1.vel - b2.vel).dot(normal)
                if vel_along < 0:
                    b1.vel -= vel_along * normal
                    b2.vel += vel_along * normal

def draw_trajectory(surface, cue_ball, direction, balls):
    l_b, r_b = OFFSET_X + BORDER + BALL_RADIUS, OFFSET_X + TABLE_W - BORDER - BALL_RADIUS
    t_b, b_b = OFFSET_Y + BORDER + BALL_RADIUS, OFFSET_Y + TABLE_H - BORDER - BALL_RADIUS
    curr_pos, hit_ball, hit_wall = pygame.math.Vector2(cue_ball.pos), None, None
    for _ in range(int(TABLE_W / 4.0)):
        curr_pos += direction * 4.0
        for b in balls:
            if b is not cue_ball and not b.in_pocket and curr_pos.distance_to(b.pos) <= BALL_RADIUS * 2:
                hit_ball = b; break
        if hit_ball: break
        if curr_pos.x <= l_b or curr_pos.x >= r_b: hit_wall = "x"; break
        if curr_pos.y <= t_b or curr_pos.y >= b_b: hit_wall = "y"; break
    w = max(2, int(1.5 * SCALE))
    pygame.draw.line(surface, AIM_COLOR, cue_ball.pos, curr_pos, w)
    pygame.draw.circle(surface, AIM_COLOR, (int(curr_pos.x), int(curr_pos.y)), BALL_RADIUS, 2)
    if hit_ball:
        t_dir = (hit_ball.pos - curr_pos).normalize()
        pygame.draw.line(surface, (255, 100, 100), hit_ball.pos, hit_ball.pos + t_dir * (90 * SCALE), w)
    elif hit_wall:
        b_dir = pygame.math.Vector2(direction)
        if hit_wall == "x": b_dir.x *= -1
        else: b_dir.y *= -1
        pygame.draw.line(surface, (150, 220, 255), curr_pos, curr_pos + b_dir * (90 * SCALE), w)

def setup_game():
    c_ball = Ball(OFFSET_X + TABLE_W // 4, OFFSET_Y + TABLE_H // 2, WHITE, ball_cue_img)
    all_balls = [c_ball]
    sx, sy = int(OFFSET_X + TABLE_W * 0.7), OFFSET_Y + TABLE_H // 2
    colors = [YELLOW, BLUE, RED, YELLOW, BLACK, BLUE, RED, YELLOW, BLUE, RED, YELLOW, BLUE, RED, YELLOW, BLUE]
    idx = 0
    for row in range(5):
        for col in range(row + 1):
            x, y = sx + row * (BALL_RADIUS * 1.8), sy - (row * BALL_RADIUS) + (col * BALL_RADIUS * 2)
            all_balls.append(Ball(x, y, colors[idx], ball_8_img if colors[idx] == BLACK else None))
            idx += 1
    return c_ball, all_balls

def get_ui_rects():
    pw, ph = int(450 * SCALE), int(210 * SCALE)
    p_rect = pygame.Rect((SCREEN_W - pw) // 2, (SCREEN_H - ph) // 2, pw, ph)
    bw, bh, gap = int(170 * SCALE), int(38 * SCALE), int(15 * SCALE)
    return p_rect, pygame.Rect(SCREEN_W // 2 - bw - gap, p_rect.bottom - int(65 * SCALE), bw, bh), pygame.Rect(SCREEN_W // 2 + gap, p_rect.bottom - int(65 * SCALE), bw, bh)

def draw_end_ui(surface, mouse_pos, is_win):
    overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 185))
    surface.blit(overlay, (0, 0))
    p_rect, r_rect, e_rect = get_ui_rects()
    pygame.draw.rect(surface, (35, 42, 50), p_rect, border_radius=20)
    pygame.draw.rect(surface, (90, 105, 120), p_rect, 3, border_radius=20)
    t_txt, t_col = ("Вы победили!", (90, 255, 130)) if is_win else ("Вы проиграли", (255, 90, 90))
    d_txt = "Все шары и восьмерка забиты!" if is_win else "Белый шар забит или черный забит не последним"
    surface.blit(font_title.render(t_txt, True, t_col), font_title.render(t_txt, True, t_col).get_rect(center=(SCREEN_W // 2, p_rect.top + int(48 * SCALE))))
    surface.blit(font_desc.render(d_txt, True, (230, 235, 240)), font_desc.render(d_txt, True, (230, 235, 240)).get_rect(center=(SCREEN_W // 2, p_rect.top + int(95 * SCALE))))
    pygame.draw.rect(surface, (50, 175, 95) if r_rect.collidepoint(mouse_pos) else (38, 145, 78), r_rect, border_radius=12)
    surface.blit(font_btn.render("Попробовать снова", True, WHITE), font_btn.render("Попробовать снова", True, WHITE).get_rect(center=r_rect.center))
    pygame.draw.rect(surface, (210, 65, 65) if e_rect.collidepoint(mouse_pos) else (175, 50, 50), e_rect, border_radius=12)
    surface.blit(font_btn.render("Выйти из игры", True, WHITE), font_btn.render("Выйти из игры", True, WHITE).get_rect(center=e_rect.center))

cue_ball, balls = setup_game()
running, is_aiming, game_over, game_win = True, False, False, False

while running:
    mouse_pos = pygame.math.Vector2(pygame.mouse.get_pos())
    all_stopped = all(b.vel.length() == 0 for b in balls if not b.in_pocket)
    _, retry_rect, exit_rect = get_ui_rects()

    for event in pygame.event.get():
        if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
            running = False
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if game_over or game_win:
                if retry_rect.collidepoint(event.pos):
                    cue_ball, balls = setup_game()
                    game_over, game_win, is_aiming = False, False, False
                elif exit_rect.collidepoint(event.pos):
                    running = False
            elif all_stopped and not cue_ball.in_pocket:
                is_aiming = True
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and is_aiming and not (game_over or game_win):
            is_aiming = False
            s_vec = cue_ball.pos - mouse_pos
            if s_vec.length() > 0:
                cue_ball.vel = s_vec.normalize() * min(s_vec.length() * 0.15, 18 * SCALE)

    if not (game_over or game_win):
        for b in balls: b.update()
        resolve_collisions(balls)
        for b in balls:
            if not b.in_pocket:
                for px, py, pr in pockets:
                    if b.pos.distance_to(pygame.math.Vector2(px, py)) < pr:
                        b.in_pocket, b.vel = True, pygame.math.Vector2(0, 0)
                        if b is cue_ball:
                            game_over, game_win, is_aiming = True, False, False
                        elif b.color == BLACK:
                            colors_left = any(not x.in_pocket for x in balls if x is not cue_ball and x.color != BLACK)
                            if colors_left or cue_ball.in_pocket:
                                game_over, is_aiming = True, False
                            else:
                                game_win, is_aiming = True, False
    screen.fill(BG_COLOR)
    if table_img: screen.blit(table_img, (OFFSET_X, OFFSET_Y))
    else:
        pygame.draw.rect(screen, GREEN, (OFFSET_X + BORDER, OFFSET_Y + BORDER, TABLE_W - BORDER * 2, TABLE_H - BORDER * 2))
        for px, py, pr in pockets: pygame.draw.circle(screen, BLACK, (px, py), pr)
    if is_aiming and not (game_over or game_win):
        s_dir = cue_ball.pos - mouse_pos
        if s_dir.length() > 0: draw_trajectory(screen, cue_ball, s_dir.normalize(), balls)
    for b in balls: b.draw(screen)
    if is_aiming and not (game_over or game_win):
        diff = mouse_pos - cue_ball.pos
        if diff.length() > 0:
            if cue_img:
                rot_cue = pygame.transform.rotate(cue_img, -math.degrees(math.atan2(diff.y, diff.x)) + 180)
                offset = diff.normalize() * (BALL_RADIUS + int(120 * SCALE) + min(diff.length(), 100 * SCALE) * 0.4)
                screen.blit(rot_cue, rot_cue.get_rect(center=cue_ball.pos + offset))
            else: pygame.draw.line(screen, (210, 180, 120), cue_ball.pos, mouse_pos, 4)
    if game_over or game_win: draw_end_ui(screen, mouse_pos, game_win)
    pygame.display.flip()
    clock.tick(FPS)
pygame.quit()   
sys.exit()