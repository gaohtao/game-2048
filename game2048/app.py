"""pygame-ce 界面：状态机、事件处理和中文菜单。"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pygame

from game2048.fonts import find_chinese_font
from game2048.session import GameSession

WINDOW_SIZE = (520, 680)
FPS = 60

MENU = "MENU"
PLAYING = "PLAYING"
PAUSED = "PAUSED"
WON = "WON"
OVER = "OVER"

BG = (250, 248, 239)
BOARD_BG = (187, 173, 160)
EMPTY = (205, 193, 180)
TEXT_DARK = (119, 110, 101)
TEXT_LIGHT = (249, 246, 242)
BUTTON = (143, 122, 102)
BUTTON_TEXT = (249, 246, 242)
PANEL = (238, 228, 218)
ACCENT = (237, 194, 46)

TILE_COLORS = {
    0: EMPTY,
    2: (238, 228, 218),
    4: (237, 224, 200),
    8: (242, 177, 121),
    16: (245, 149, 99),
    32: (246, 124, 95),
    64: (246, 94, 59),
    128: (237, 207, 114),
    256: (237, 204, 97),
    512: (237, 200, 80),
    1024: (237, 197, 63),
    2048: (237, 194, 46),
}


@dataclass
class Button:
    name: str
    label: str
    rect: pygame.Rect


class GameApp:
    def __init__(
        self,
        score_path: Path | None = None,
        session: GameSession | None = None,
        headless: bool = False,
    ) -> None:
        pygame.init()
        pygame.display.set_caption("2048")
        flags = 0
        self.screen = pygame.display.set_mode(WINDOW_SIZE, flags)
        self.clock = pygame.time.Clock()
        font_path = str(find_chinese_font())
        self.font_title = pygame.font.Font(font_path, 48)
        self.font_large = pygame.font.Font(font_path, 28)
        self.font_mid = pygame.font.Font(font_path, 22)
        self.font_small = pygame.font.Font(font_path, 16)
        self.font_tile = pygame.font.Font(font_path, 28)
        self.session = session or GameSession(score_path=score_path)
        self.state = MENU
        self.running = True
        self.headless = headless
        self.message = ""
        self.buttons: list[Button] = []

    def start_game(self) -> None:
        self.session.start()
        self.state = PLAYING
        self.message = ""

    def pause(self) -> None:
        if self.state == PLAYING:
            self.state = PAUSED

    def resume(self) -> None:
        if self.state == PAUSED:
            self.state = PLAYING

    def end_game(self, message: str = "本局结束") -> None:
        self.state = OVER
        self.message = message

    def quit(self) -> None:
        self.running = False

    def handle_command(self, command: str) -> None:
        if command == "start":
            self.start_game()
        elif command == "pause":
            self.pause()
        elif command == "resume":
            self.resume()
        elif command == "end":
            if self.state in (PLAYING, PAUSED, WON):
                self.end_game("本局已结束")
        elif command == "quit":
            self.quit()
        elif command == "restart":
            if self.state != MENU:
                self.start_game()
        elif command == "undo":
            if self.state in (PLAYING, PAUSED):
                self.session.undo()
        elif command == "continue":
            if self.state == WON:
                self.session.continue_after_win()
                self.state = PLAYING
                if not self.session.has_move():
                    self.end_game("无法继续移动")
        elif command == "menu":
            self.state = MENU
            self.message = ""

    def handle_move(self, direction: str) -> None:
        if self.state != PLAYING:
            return
        moved = self.session.move(direction)
        if not moved:
            if not self.session.has_move():
                self.end_game("无法继续移动")
            return
        if self.session.needs_win_prompt():
            self.state = WON
            self.message = "恭喜合成 2048！"
            return
        if not self.session.has_move():
            self.end_game("无法继续移动")

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.QUIT:
            self.quit()
            return
        if event.type == pygame.KEYDOWN:
            self._handle_key(event.key)
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._handle_click(event.pos)

    def _handle_key(self, key: int) -> None:
        mapping = {
            pygame.K_LEFT: "left",
            pygame.K_RIGHT: "right",
            pygame.K_UP: "up",
            pygame.K_DOWN: "down",
        }
        if key in mapping:
            self.handle_move(mapping[key])
            return
        if key == pygame.K_p:
            if self.state == PLAYING:
                self.pause()
            elif self.state == PAUSED:
                self.resume()
            return
        if key == pygame.K_u:
            self.handle_command("undo")
            return
        if key == pygame.K_r:
            self.handle_command("restart")
            return
        if key == pygame.K_ESCAPE:
            if self.state == PLAYING:
                self.pause()
            elif self.state == PAUSED:
                self.resume()
            elif self.state == MENU:
                self.quit()
            elif self.state in (WON, OVER):
                self.handle_command("menu")

    def _handle_click(self, pos: tuple[int, int]) -> None:
        for button in self.buttons:
            if button.rect.collidepoint(pos):
                self.handle_command(button.name)
                return

    def update(self) -> None:
        for event in pygame.event.get():
            self.handle_event(event)

    def draw(self) -> None:
        self.screen.fill(BG)
        self.buttons = []
        if self.state == MENU:
            self._draw_menu()
        else:
            self._draw_header()
            self._draw_board()
            if self.state == PLAYING:
                self._draw_footer()
            if self.state == PAUSED:
                self._draw_overlay(
                    "已暂停",
                    [("resume", "继续游戏"), ("undo", "悔棋"), ("restart", "重新开始"), ("end", "结束本局"), ("quit", "退出")],
                )
            elif self.state == WON:
                self._draw_overlay("恭喜合成 2048！", [("continue", "继续游戏"), ("restart", "重新开始"), ("menu", "返回菜单")])
            elif self.state == OVER:
                title = self.message or "本局结束"
                self._draw_overlay(title, [("restart", "重新开始"), ("menu", "返回菜单"), ("quit", "退出")], extra=f"本局得分 {self.session.score}    最高分 {self.session.best_score}")
        pygame.display.flip()

    def run(self) -> None:
        while self.running:
            self.update()
            self.draw()
            self.clock.tick(FPS)
        pygame.quit()

    def _draw_menu(self) -> None:
        self._blit_center("2048", self.font_title, TEXT_DARK, 140)
        self._blit_center("合并相同数字，合成 2048", self.font_mid, TEXT_DARK, 200)
        self._blit_center(f"最高分  {self.session.best_score}", self.font_mid, TEXT_DARK, 240)
        self._add_button("start", "开始游戏", pygame.Rect(160, 320, 200, 52))
        self._add_button("quit", "退出", pygame.Rect(160, 390, 200, 52))
        self._blit_center("方向键移动    关闭窗口退出", self.font_small, TEXT_DARK, 500)

    def _draw_header(self) -> None:
        title = self.font_title.render("2048", True, TEXT_DARK)
        self.screen.blit(title, (30, 24))
        self._draw_score_box("分数", self.session.score, 280, 28)
        self._draw_score_box("最高分", self.session.best_score, 390, 28)

    def _draw_score_box(self, label: str, value: int, x: int, y: int) -> None:
        rect = pygame.Rect(x, y, 100, 58)
        pygame.draw.rect(self.screen, BOARD_BG, rect, border_radius=6)
        lab = self.font_small.render(label, True, TEXT_LIGHT)
        val = self.font_mid.render(str(value), True, TEXT_LIGHT)
        self.screen.blit(lab, lab.get_rect(center=(rect.centerx, y + 16)))
        self.screen.blit(val, val.get_rect(center=(rect.centerx, y + 38)))

    def _draw_board(self) -> None:
        origin_x, origin_y = 30, 120
        board_size = 460
        gap = 12
        cell = (board_size - gap * 5) // 4
        pygame.draw.rect(self.screen, BOARD_BG, (origin_x, origin_y, board_size, board_size), border_radius=8)
        for row in range(4):
            for col in range(4):
                value = self.session.board[row][col]
                x = origin_x + gap + col * (cell + gap)
                y = origin_y + gap + row * (cell + gap)
                color = TILE_COLORS.get(value, (60, 58, 50))
                pygame.draw.rect(self.screen, color, (x, y, cell, cell), border_radius=6)
                if value:
                    text_color = TEXT_DARK if value <= 4 else TEXT_LIGHT
                    font = self.font_tile if value < 1024 else self.font_mid
                    text = font.render(str(value), True, text_color)
                    self.screen.blit(text, text.get_rect(center=(x + cell // 2, y + cell // 2)))

    def _draw_footer(self) -> None:
        y = 600
        labels = [
            ("pause", "暂停"),
            ("undo", "悔棋"),
            ("restart", "重开"),
            ("end", "结束"),
            ("quit", "退出"),
        ]
        if self.state == PAUSED:
            labels[0] = ("resume", "恢复")
        width = 84
        gap = 10
        total = len(labels) * width + (len(labels) - 1) * gap
        x = (WINDOW_SIZE[0] - total) // 2
        for name, label in labels:
            self._add_button(name, label, pygame.Rect(x, y, width, 40))
            x += width + gap
        hint = self.font_small.render("方向键移动   P暂停   U悔棋   R重开", True, TEXT_DARK)
        self.screen.blit(hint, hint.get_rect(center=(WINDOW_SIZE[0] // 2, 660)))

    def _draw_overlay(self, title: str, actions: list[tuple[str, str]], extra: str = "") -> None:
        veil = pygame.Surface(WINDOW_SIZE, pygame.SRCALPHA)
        veil.fill((238, 228, 218, 180))
        self.screen.blit(veil, (0, 0))
        panel_height = 120 + len(actions) * 50 + (30 if extra else 0)
        panel = pygame.Rect(70, 180, 380, panel_height)
        pygame.draw.rect(self.screen, PANEL, panel, border_radius=10)
        self._blit_center(title, self.font_large, TEXT_DARK, 220)
        if extra:
            self._blit_center(extra, self.font_small, TEXT_DARK, 258)
        top = 286 if extra else 268
        for index, (name, label) in enumerate(actions):
            self._add_button(name, label, pygame.Rect(160, top + index * 50, 200, 42))

    def _add_button(self, name: str, label: str, rect: pygame.Rect) -> None:
        pygame.draw.rect(self.screen, BUTTON, rect, border_radius=6)
        text = self.font_mid.render(label, True, BUTTON_TEXT)
        self.screen.blit(text, text.get_rect(center=rect.center))
        self.buttons.append(Button(name, label, rect))

    def _blit_center(self, text: str, font: pygame.font.Font, color: tuple[int, int, int], y: int) -> None:
        surface = font.render(text, True, color)
        self.screen.blit(surface, surface.get_rect(center=(WINDOW_SIZE[0] // 2, y)))
