import os
import runpy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
src = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(src))

import ai
import logic
import pygame


def click(x, y):
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(x, y))


class TestMain(unittest.TestCase):
    def setUp(self):
        logic.reset_board()
        self.addCleanup(logic.reset_board)
        self.addCleanup(pygame.quit)

    def play_one_frame(self, clicks):
        # 进入人机模式，选择简单难度，下一帧退出。
        events = [[click(240, 375), click(230, 210)] + clicks,
                  [pygame.event.Event(pygame.QUIT)]]
        with patch.object(pygame.event, "get", side_effect=events), \
             patch.object(pygame.time, "delay"), self.assertRaises(SystemExit):
            runpy.run_path(str(src / "main.py"))

    def test_double_click(self):
        # D3 后 C3 是白方合法着法。玩家的第二次点击必须被忽略。
        def computer(player):
            self.assertEqual(player, 2)
            self.assertEqual(len(logic.history_boards), 1)
            self.assertEqual(logic.board[2][2], 0)
            return (2, 2)

        with patch.object(ai, "get_best_move2", side_effect=computer) as bot:
            self.play_one_frame([click(280, 200), click(200, 200)])
            bot.assert_called_once_with(2)
        self.assertEqual(logic.board[2][2], 2)

    def test_last_black_move(self):
        # 黑棋落在 A1，翻转 B1 后棋盘已满，电脑不应再思考。
        logic.board[:] = [[1] * 8 for _ in range(8)]
        logic.board[0][:2] = [0, 2]
        with patch.object(ai, "get_best_move2", return_value=None) as bot:
            self.play_one_frame([click(40, 40)])
            bot.assert_not_called()
        self.assertTrue(logic.game_over())
        self.assertEqual(logic.board[0][:2], [1, 1])
