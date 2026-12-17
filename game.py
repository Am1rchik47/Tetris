import os
import sys
import pygame

from board import Board
from pieces import ROTATIONS, PieceBag, spawn
from settings import (
    BASE_INTERVAL, BLACK, CELL_SIZE, FIELD_HEIGHT, FIELD_WIDTH, FPS, GRAY,
    HIGHSCORE_FILE, LEVEL_SPEEDUP, LINE_SCORES, LINES_PER_LEVEL,
    MIN_INTERVAL, PANEL_COLOR, PANEL_WIDTH, PIECE_COLORS, REPEAT_DELAY,
    REPEAT_INTERVAL, WHITE, WINDOW_HEIGHT, WINDOW_WIDTH,
)

HIGHSCORE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), HIGHSCORE_FILE)
MOVE_KEYS = {
    (-1, 0): (pygame.K_a, pygame.K_LEFT),
    (1, 0): (pygame.K_d, pygame.K_RIGHT),
    (0, 1): (pygame.K_s, pygame.K_DOWN),
}
ROTATE_KEYS = (pygame.K_w, pygame.K_UP)
DROP_KEY = pygame.K_SPACE


class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Tetris")
        self.window = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 32)
        self.small_font = pygame.font.Font(None, 22)
        self.big_font = pygame.font.Font(None, 58)
        self.title_font = pygame.font.Font(None, 76)
        self.highscore = self.load_highscore()
        self.saved_highscore = self.highscore
        self.screen = "menu"
        self.dark_theme = True
        self.reset()

    def reset(self):
        self.board = Board()
        self.bag = PieceBag()
        self.next_kind = self.bag.next_kind()
        self.piece = None
        self.score = 0
        self.lines = 0
        self.game_over = False
        self.paused = False
        self.held = {}
        self.spawn_piece()
        self.last_step = pygame.time.get_ticks()

    @property
    def level(self):
        return self.lines // LINES_PER_LEVEL

    @property
    def interval(self):
        return max(MIN_INTERVAL, BASE_INTERVAL - self.level * LEVEL_SPEEDUP)

    def spawn_piece(self):
        self.piece = spawn(self.next_kind)
        self.next_kind = self.bag.next_kind()
        if not self.board.fits(self.piece):
            self.game_over = True
            self.save_highscore()

    def move(self, dx, dy):
        candidate = self.piece.moved(dx, dy)
        if self.board.fits(candidate):
            self.piece = candidate
            return True
        return False

    def rotate(self):
        rotated = self.piece.rotated()
        for dx in (0, -1, 1, -2, 2):
            candidate = rotated.moved(dx, 0)
            if self.board.fits(candidate):
                self.piece = candidate
                return

    def hard_drop(self):
        while self.move(0, 1):
            pass
        self.lock_piece()

    def lock_piece(self):
        self.board.lock(self.piece)
        cleared = self.board.clear_lines()
        if cleared:
            self.score += LINE_SCORES[cleared] * (self.level + 1)
            self.lines += cleared
            self.highscore = max(self.highscore, self.score)
        self.spawn_piece()
        if self.game_over:
            self.save_highscore()

    def update(self, now):
        if now - self.last_step >= self.interval:
            if not self.move(0, 1):
                self.lock_piece()
            self.last_step = now

    @staticmethod
    def load_highscore():
        try:
            with open(HIGHSCORE_PATH, encoding="utf-8") as file:
                return int(file.read().strip())
        except (OSError, ValueError):
            return 0

    def save_highscore(self):
        if self.highscore <= self.saved_highscore:
            return
        try:
            with open(HIGHSCORE_PATH, "w", encoding="utf-8") as file:
                file.write(str(self.highscore))
            self.saved_highscore = self.highscore
        except OSError:
            pass

    def quit_game(self):
        self.save_highscore()
        pygame.quit()
        sys.exit()

    def button(self, text, y, action, width=250):
        rect = pygame.Rect((WINDOW_WIDTH - width) // 2, y, width, 48)
        mouse = pygame.mouse.get_pos()
        hovered = rect.collidepoint(mouse)
        fill = (65, 105, 165) if hovered else (42, 62, 92)
        pygame.draw.rect(self.window, fill, rect, border_radius=10)
        pygame.draw.rect(self.window, (105, 145, 200), rect, 2, border_radius=10)
        label = self.font.render(text, True, WHITE)
        self.window.blit(label, label.get_rect(center=rect.center))
        return rect, action

    def draw_background(self):
        self.window.fill((13, 18, 30) if self.dark_theme else (225, 232, 242))
        accent = (28, 40, 62) if self.dark_theme else (205, 216, 232)
        for x in range(0, WINDOW_WIDTH, 30):
            pygame.draw.line(self.window, accent, (x, 0), (x, WINDOW_HEIGHT), 1)
        for y in range(0, WINDOW_HEIGHT, 30):
            pygame.draw.line(self.window, accent, (0, y), (WINDOW_WIDTH, y), 1)

    def draw_center_text(self, text, font, color, y):
        surface = font.render(text, True, color)
        self.window.blit(surface, surface.get_rect(center=(WINDOW_WIDTH // 2, y)))

    def draw_menu(self):
        self.draw_background()
        self.draw_center_text("TETRIS", self.title_font, (100, 190, 255), 125)
        self.draw_center_text("Классическая игра на Python", self.small_font, GRAY, 170)
        buttons = []
        if self.screen == "menu":
            if self.piece is not None and not self.game_over:
                buttons.append(self.button("Продолжить", 225, "resume"))
            buttons.append(self.button("Новая игра", 285, "new"))
            buttons.append(self.button("Рекорды", 345, "records"))
            buttons.append(self.button("Настройки", 405, "settings"))
            buttons.append(self.button("Выход", 465, "quit"))
        elif self.screen == "settings":
            theme = "Тема: тёмная" if self.dark_theme else "Тема: светлая"
            buttons.append(self.button(theme, 280, "theme"))
            buttons.append(self.button("Назад", 345, "menu"))
            self.draw_center_text("НАСТРОЙКИ", self.font, WHITE, 220)
        elif self.screen == "records":
            self.draw_center_text("РЕКОРДЫ", self.font, WHITE, 220)
            self.draw_center_text(f"Лучший результат: {self.highscore}", self.font, (255, 215, 90), 280)
            buttons.append(self.button("Назад", 365, "menu"))
        return buttons

    def draw_cell(self, x, y, color):
        rect = (x * CELL_SIZE, y * CELL_SIZE, CELL_SIZE, CELL_SIZE)
        pygame.draw.rect(self.window, color, rect)
        pygame.draw.rect(self.window, (15, 20, 28), rect, 1)

    def draw_next_piece(self, left, top):
        cells = ROTATIONS[self.next_kind][0]
        color = PIECE_COLORS[self.next_kind]
        min_x, max_x = min(x for x, _ in cells), max(x for x, _ in cells)
        min_y, max_y = min(y for _, y in cells), max(y for _, y in cells)
        offset_x = left + (4 - (max_x - min_x + 1)) * CELL_SIZE // 2
        offset_y = top + (2 - (max_y - min_y + 1)) * CELL_SIZE // 2
        for x, y in cells:
            rect = (offset_x + (x-min_x)*CELL_SIZE, offset_y + (y-min_y)*CELL_SIZE,
                    CELL_SIZE, CELL_SIZE)
            pygame.draw.rect(self.window, color, rect)
            pygame.draw.rect(self.window, BLACK, rect, 1)

    def draw_game(self):
        self.window.fill(BLACK)
        for row_idx, row in enumerate(self.board.grid):
            for col_idx, color in enumerate(row):
                if color:
                    self.draw_cell(col_idx, row_idx, color)
        if not self.game_over and self.piece:
            for x, y in self.piece.cells():
                if y >= 0:
                    self.draw_cell(x, y, self.piece.color)
        for x in range(0, FIELD_WIDTH, CELL_SIZE):
            pygame.draw.line(self.window, (25, 25, 25), (x, 0), (x, FIELD_HEIGHT))
        for y in range(0, FIELD_HEIGHT, CELL_SIZE):
            pygame.draw.line(self.window, (25, 25, 25), (0, y), (FIELD_WIDTH, y))

        pygame.draw.rect(self.window, PANEL_COLOR, (FIELD_WIDTH, 0, PANEL_WIDTH, WINDOW_HEIGHT))
        pygame.draw.line(self.window, GRAY, (FIELD_WIDTH, 0), (FIELD_WIDTH, WINDOW_HEIGHT))
        left, top = FIELD_WIDTH + 18, 20
        for label, value in [("Счёт", self.score), ("Рекорд", self.highscore),
                             ("Линии", self.lines), ("Уровень", self.level + 1)]:
            self.draw_text(label, self.small_font, GRAY, left, top)
            self.draw_text(str(value), self.font, WHITE, left, top + 22)
            top += 65
        self.draw_text("Следующая", self.small_font, GRAY, left, top + 8)
        self.draw_next_piece(left, top + 38)
        hints = ["A/D - движение", "S - вниз", "W - поворот", "Пробел - сброс", "P - пауза", "Esc - меню"]
        hint_top = WINDOW_HEIGHT - 18 - len(hints) * 21
        for i, hint in enumerate(hints):
            self.draw_text(hint, self.small_font, GRAY, left, hint_top + i * 21)

        if self.paused or self.game_over:
            shade = pygame.Surface((FIELD_WIDTH, FIELD_HEIGHT), pygame.SRCALPHA)
            shade.fill((0, 0, 0, 175))
            self.window.blit(shade, (0, 0))
            title = "Игра окончена" if self.game_over else "Пауза"
            hint = "R — заново | Esc — меню" if self.game_over else "P — продолжить | Esc — меню"
            self.draw_center_text(title, self.font, WHITE, FIELD_HEIGHT // 2 - 15)
            self.draw_center_text(hint, self.small_font, WHITE, FIELD_HEIGHT // 2 + 22)

    def draw_text(self, text, font, color, x, y):
        self.window.blit(font.render(str(text), True, color), (x, y))

    def handle_game_key(self, key, now):
        for direction, keys in MOVE_KEYS.items():
            if key in keys:
                self.move(*direction)
                self.held[direction] = now + REPEAT_DELAY
        if key in ROTATE_KEYS:
            self.rotate()
        elif key == DROP_KEY:
            self.hard_drop()

    def handle_held_keys(self, now):
        pressed = pygame.key.get_pressed()
        for direction, keys in list(self.held.items()):
            if not any(pressed[key] for key in MOVE_KEYS[direction]):
                del self.held[direction]
            elif now >= self.held[direction]:
                self.move(*direction)
                self.held[direction] = now + REPEAT_INTERVAL

    def handle_events(self, now):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.quit_game()
            if self.screen != "playing":
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    for rect, action in self.draw_menu():
                        if rect.collidepoint(event.pos):
                            if action == "new":
                                self.reset()
                                self.screen = "playing"
                            elif action == "resume":
                                self.screen = "playing"
                                self.paused = False
                            elif action == "records":
                                self.screen = "records"
                            elif action == "settings":
                                self.screen = "settings"
                            elif action == "theme":
                                self.dark_theme = not self.dark_theme
                            elif action == "menu":
                                self.screen = "menu"
                            elif action == "quit":
                                self.quit_game()
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    self.screen = "menu"
                continue

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.screen = "menu"
                    self.paused = True
                    self.held.clear()
                elif event.key == pygame.K_p and not self.game_over:
                    self.paused = not self.paused
                    self.held.clear()
                    self.last_step = now
                elif event.key == pygame.K_r and self.game_over:
                    self.reset()
                elif not self.game_over and not self.paused:
                    self.handle_game_key(event.key, now)

    def run(self):
        while True:
            now = pygame.time.get_ticks()
            self.handle_events(now)
            if self.screen == "playing" and not self.game_over and not self.paused:
                self.handle_held_keys(now)
                self.update(now)
            if self.screen == "playing":
                self.draw_game()
            else:
                self.draw_menu()
            pygame.display.flip()
            self.clock.tick(FPS)


if __name__ == "__main__":
    Game().run()
