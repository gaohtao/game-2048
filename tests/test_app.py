import pygame

from game2048.app import MENU, OVER, PAUSED, PLAYING, WON, GameApp
from game2048.session import GameSession


def first_cell(cells):
    return cells[0]


def always_two():
    return 0.0


def make_app(score_path, board=None):
    session = GameSession(score_path=score_path, choice=first_cell, random_fn=always_two)
    app = GameApp(score_path=score_path, session=session, headless=True)
    if board is not None:
        session.board = board
        session.score = 0
        session.history = []
        app.state = PLAYING
    return app


def teardown_app(app):
    app.quit()
    pygame.quit()


def test_menu_start_and_quit(score_path):
    app = make_app(score_path)
    try:
        assert app.state == MENU
        app.handle_command("start")
        assert app.state == PLAYING
        nonempty = sum(1 for row in app.session.board for value in row if value)
        assert nonempty == 2
        app.handle_command("quit")
        assert app.running is False
    finally:
        teardown_app(app)


def test_pause_blocks_move_and_resume(score_path):
    board = [
        [2, 0, 0, 2],
        [0, 0, 0, 0],
        [0, 0, 0, 0],
        [0, 0, 0, 0],
    ]
    app = make_app(score_path, board)
    try:
        app.handle_command("pause")
        assert app.state == PAUSED
        app.draw()
        assert "悔棋" in [button.label for button in app.buttons]
        app.handle_move("left")
        assert app.session.board[0][0] == 2
        app.handle_command("resume")
        assert app.state == PLAYING
        app.handle_move("left")
        assert app.session.score == 4
    finally:
        teardown_app(app)


def test_arrow_keys_move_tiles(score_path):
    board = [
        [0, 0, 0, 0],
        [0, 0, 0, 0],
        [0, 0, 0, 0],
        [2, 0, 0, 2],
    ]
    app = make_app(score_path, board)
    try:
        event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LEFT)
        app.handle_event(event)
        assert app.session.score == 4
    finally:
        teardown_app(app)


def test_undo_and_restart(score_path):
    board = [
        [2, 0, 0, 2],
        [0, 0, 0, 0],
        [0, 0, 0, 0],
        [0, 0, 0, 0],
    ]
    app = make_app(score_path, board)
    try:
        app.handle_move("left")
        assert app.session.score == 4
        app.handle_command("undo")
        assert app.session.score == 0
        assert app.session.board[0] == [2, 0, 0, 2]
        app.session.best_score = 50
        app.handle_command("restart")
        assert app.state == PLAYING
        assert app.session.score == 0
        assert app.session.best_score == 50
    finally:
        teardown_app(app)


def test_win_prompt_and_continue(score_path):
    board = [
        [1024, 1024, 0, 0],
        [0, 0, 0, 0],
        [0, 0, 0, 0],
        [0, 0, 0, 0],
    ]
    app = make_app(score_path, board)
    try:
        app.handle_move("left")
        assert app.state == WON
        app.handle_move("right")
        assert app.state == WON
        app.handle_command("continue")
        assert app.state == PLAYING
        assert app.session.continued is True
    finally:
        teardown_app(app)


def test_manual_end_and_lose(score_path):
    app = make_app(
        score_path,
        [
            [2, 0, 0, 0],
            [0, 0, 0, 0],
            [0, 0, 0, 0],
            [0, 0, 0, 0],
        ],
    )
    try:
        app.handle_command("end")
        assert app.state == OVER
    finally:
        teardown_app(app)

    stuck = [
        [2, 4, 2, 4],
        [4, 2, 4, 2],
        [2, 4, 2, 8],
        [4, 2, 4, 2],
    ]
    app = make_app(score_path, stuck)
    try:
        # 先做一次有效移动：右下角无法，改用可合并的相邻？此盘无空且仅? 
        # 该盘右下是 2，与左侧 4、上方 4 都不同。构造一次必然失败的移动后检查。
        app.session.board = [
            [2, 4, 2, 4],
            [4, 2, 4, 2],
            [2, 4, 2, 4],
            [4, 2, 4, 2],
        ]
        app.handle_move("left")
        assert app.state == OVER
    finally:
        teardown_app(app)


def test_chinese_caption_and_draw(score_path):
    app = make_app(score_path)
    try:
        assert pygame.display.get_caption()[0] == "2048"
        app.draw()
        app.handle_command("start")
        app.draw()
        labels = [button.label for button in app.buttons]
        assert "暂停" in labels
        assert "悔棋" in labels
    finally:
        teardown_app(app)
