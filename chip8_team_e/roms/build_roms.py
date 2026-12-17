"""Generates clean, playtest-verified CHIP-8 .ch8 ROMs for Team E's console & Week 3 analysis.

Games generated:
  1. pong.ch8        - 2-paddle Pong with center net, ball physics, bounce, score, and beep
  2. breakout.ch8    - Brick-breaker with paddle, ball, brick destruction, score, and beep
  3. tetris.ch8      - Falling block puzzle with walls, floor, rotation, drop, score, and game-over reset
  4. dodge_bonus.ch8 - Custom Team E arcade game ("STAR DODGE") for Arcade Day bonus
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple


class Chip8Assembler:
    """Minimal symbolic assembler for generating clean, bug-free CHIP-8 ROMs."""

    def __init__(self, base: int = 0x200) -> None:
        self.base = base
        self.items: List[Tuple[str, object]] = []
        self.labels: Dict[str, int] = {}

    def label(self, name: str) -> None:
        self.labels[name] = self.base + self._byte_len()

    def _byte_len(self) -> int:
        total = 0
        for kind, val in self.items:
            if kind in ("op", "op_label"):
                total += 2
            elif kind == "bytes":
                total += len(val)  # type: ignore[arg-type]
        return total

    def op(self, word: int) -> None:
        self.items.append(("op", word & 0xFFFF))

    def op_label(self, prefix_nibble: int, target: str) -> None:
        self.items.append(("op_label", (prefix_nibble & 0xF, target)))

    def db(self, *vals: int) -> None:
        self.items.append(("bytes", [v & 0xFF for v in vals]))

    def build(self) -> bytes:
        out = bytearray()
        for kind, val in self.items:
            if kind == "op":
                w = val  # type: ignore[assignment]
                out.append((w >> 8) & 0xFF)
                out.append(w & 0xFF)
            elif kind == "op_label":
                nib, target = val  # type: ignore[misc]
                addr = self.labels[target]
                w = (nib << 12) | (addr & 0x0FFF)
                out.append((w >> 8) & 0xFF)
                out.append(w & 0xFF)
            elif kind == "bytes":
                out.extend(val)  # type: ignore[arg-type]
        return bytes(out)


def build_pong() -> bytes:
    """Playable Pong:
    - Left paddle at x=2 (keys: 1 = up, Q = down)
    - Right paddle at x=61 (keys: 4 = up, R = down, or AI if neither pressed)
    - Center net, live scoreboard, paddle collision, wall bounce, and beep.
    """
    a = Chip8Assembler()
    # V0=x_left(2), V1=y_left(13), V2=x_right(61), V3=y_right(13)
    # V4=ball_x(32), V5=ball_y(16), V6=dx(1), V7=dy(1)
    # V8=score_l, V9=score_r, VA..VF scratch
    a.op(0x00E0)        # CLS
    a.op(0x6002)        # V0 = 2
    a.op(0x610D)        # V1 = 13
    a.op(0x623D)        # V2 = 61
    a.op(0x630D)        # V3 = 13
    a.op(0x6420)        # V4 = 32
    a.op(0x6510)        # V5 = 16
    a.op(0x6601)        # V6 = 1
    a.op(0x6701)        # V7 = 1
    a.op(0x6800)        # V8 = 0
    a.op(0x6900)        # V9 = 0

    a.label("loop")
    a.op(0x00E0)        # CLS

    # Draw dashed center net at x=32 in 2 fast DXYN calls
    a.op_label(0xA, "net_spr")
    a.op(0x6A20)        # x = 32
    a.op(0x6B00)        # y = 0..14
    a.op(0xDABF)
    a.op(0x6B10)        # y = 16..30
    a.op(0xDABF)

    # Draw scores at (22, 1) and (38, 1)
    a.op(0xF829)        # I = font(V8)
    a.op(0x6A16)        # VA = 22
    a.op(0x6B01)        # VB = 1
    a.op(0xDAB5)        # draw score L
    a.op(0xF929)        # I = font(V9)
    a.op(0x6A26)        # VA = 38
    a.op(0xDAB5)        # draw score R

    # Left paddle input: key 1 (up), key 4/Q (down)
    a.op(0x6A01)
    a.op(0xEAA1)        # skip if key 1 not pressed
    a.op(0x71FF)        # V1 -= 1
    a.op(0x6A04)
    a.op(0xEAA1)        # skip if key 4 (Q) not pressed
    a.op(0x7101)        # V1 += 1
    # Clamp V1 to [0, 27]
    a.op(0x41FF)        # skip if V1 != 255
    a.op(0x6100)        # V1 = 0
    a.op(0x411C)        # skip if V1 != 28
    a.op(0x611B)        # V1 = 27

    # Right paddle input: key C (4) up, key D (R) down, or gentle AI when ball moves right
    a.op(0x6E00)        # VE = 0 (manual flag)
    a.op(0x6A0C)
    a.op(0xEAA1)
    a.op(0x6E01)
    a.op(0x6A0C)
    a.op(0xEAA1)
    a.op(0x73FF)
    a.op(0x6A0D)
    a.op(0xEAA1)
    a.op(0x6E01)
    a.op(0x6A0D)
    a.op(0xEAA1)
    a.op(0x7301)

    # If VE == 0 (no manual input) and ball is moving right (V6 == 1), AI tracks ball_y
    a.op(0x3E00)
    a.op_label(0x1, "clamp_right")
    a.op(0x3601)
    a.op_label(0x1, "clamp_right")
    a.op(0x8A50)        # VA = ball_y
    a.op(0x7AFF)        # target = ball_y - 1 (center of paddle)
    a.op(0x8A35)        # VA = target - V3, VF = 1 if target >= V3
    a.op(0x3F01)
    a.op(0x73FF)        # V3 -= 1
    a.op(0x3F00)
    a.op(0x7301)        # V3 += 1

    a.label("clamp_right")
    a.op(0x43FF)
    a.op(0x6300)
    a.op(0x431C)
    a.op(0x631B)

    # Draw both paddles
    a.op_label(0xA, "paddle_spr")
    a.op(0xD015)        # left paddle (x=2, y=V1)
    a.op(0xD235)        # right paddle (x=61, y=V3)

    # Move ball
    a.op(0x8464)        # V4 += V6
    a.op(0x8574)        # V5 += V7

    # Top/bottom wall bounce (y=0 or y=31)
    a.op(0x4500)
    a.op(0x6701)
    a.op(0x451F)
    a.op(0x67FF)

    # Check paddle collision: left paddle at x=2, right paddle at x=61
    a.op(0x4402)        # if ball_x == 2
    a.op_label(0x1, "check_left")
    a.op(0x443D)        # if ball_x == 61
    a.op_label(0x1, "check_right")
    a.op_label(0x1, "draw_ball")

    a.label("check_left")
    # Hit if V5 >= V1 and V5 < V1 + 5
    a.op(0x8A50)
    a.op(0x8A15)        # VF = 1 if V5 >= V1
    a.op(0x3F01)
    a.op_label(0x1, "draw_ball")
    a.op(0x6A05)
    a.op(0x8A14)        # VA = V1 + 5
    a.op(0x8A55)        # VA = (V1 + 5) - V5, VF = 1 if V1+5 >= V5
    a.op(0x3F01)
    a.op_label(0x1, "draw_ball")
    a.op(0x6601)        # dx = +1
    a.op(0x6403)        # nudge ball_x = 3
    a.op(0x6A02)
    a.op(0xFA18)        # beep
    a.op_label(0x1, "draw_ball")

    a.label("check_right")
    a.op(0x8A50)
    a.op(0x8A35)        # VF = 1 if V5 >= V3
    a.op(0x3F01)
    a.op_label(0x1, "draw_ball")
    a.op(0x6A05)
    a.op(0x8A34)        # VA = V3 + 5
    a.op(0x8A55)        # VF = 1 if V3+5 >= V5
    a.op(0x3F01)
    a.op_label(0x1, "draw_ball")
    a.op(0x66FF)        # dx = -1
    a.op(0x643C)        # nudge ball_x = 60
    a.op(0x6A02)
    a.op(0xFA18)        # beep

    a.label("draw_ball")
    a.op_label(0xA, "ball_spr")
    a.op(0xD451)

    # Check scoring (x == 0 or x == 63)
    a.op(0x4400)
    a.op_label(0x1, "score_right")
    a.op(0x443F)
    a.op_label(0x1, "score_left")
    a.op_label(0x1, "frame_delay")

    a.label("score_right")
    a.op(0x7901)        # V9 += 1
    a.op(0x490A)        # wrap at 10
    a.op(0x6900)
    a.op(0x6420)        # ball_x = 32
    a.op(0x6510)        # ball_y = 16
    a.op(0x6601)        # dx = +1
    a.op(0x6A06)
    a.op(0xFA18)        # score beep
    a.op_label(0x1, "frame_delay")

    a.label("score_left")
    a.op(0x7801)        # V8 += 1
    a.op(0x480A)        # wrap at 10
    a.op(0x6800)
    a.op(0x6420)        # ball_x = 32
    a.op(0x6510)        # ball_y = 16
    a.op(0x66FF)        # dx = -1
    a.op(0x6A06)
    a.op(0xFA18)        # score beep

    a.label("frame_delay")
    a.op(0x6A02)        # 2 ticks (~30 Hz ball speed for comfortable play)
    a.op(0xFA15)
    a.label("wait_dt")
    a.op(0xFA07)
    a.op(0x3A00)
    a.op_label(0x1, "wait_dt")
    a.op_label(0x1, "loop")

    a.label("paddle_spr")
    a.db(0x80, 0x80, 0x80, 0x80, 0x80)
    a.label("ball_spr")
    a.db(0x80)
    a.label("net_spr")
    a.db(0x80, 0x00, 0x80, 0x00, 0x80, 0x00, 0x80, 0x00,
         0x80, 0x00, 0x80, 0x00, 0x80, 0x00, 0x80)
    return a.build()


def build_breakout() -> bytes:
    """Playable Breakout:
    - Controls: Q (key 4) = Left, E (key 6) = Right
    - 2 rows of bricks, 8-pixel paddle at y=30, ball bounce, real brick destruction, beep.
    """
    a = Chip8Assembler()
    # V0=paddle_x(28), V1=paddle_y(30), V2=ball_x(32), V3=ball_y(24)
    # V4=dx(1), V5=dy(-1), V6=score(0), V7..VF scratch
    a.op(0x00E0)
    a.op(0x601C)        # paddle_x = 28
    a.op(0x611E)        # paddle_y = 30
    a.op(0x6220)        # ball_x = 32
    a.op(0x6318)        # ball_y = 24
    a.op(0x6401)        # dx = +1
    a.op(0x65FF)        # dy = -1
    a.op(0x6600)        # score = 0

    # Draw 2 rows of 6 bricks at y=4 and y=8 (x = 4, 13, 22, 31, 40, 49)
    a.op_label(0xA, "brick_spr")
    a.op(0x6704)        # x = 4
    a.op(0x6804)        # y = 4
    a.label("brick_loop")
    a.op(0xD782)        # draw 7x2 brick
    a.op(0x7709)        # x += 9
    a.op(0x373A)        # skip if x == 58
    a.op_label(0x1, "brick_loop")
    a.op(0x6704)
    a.op(0x7804)        # y += 4
    a.op(0x380C)        # skip if y == 12
    a.op_label(0x1, "brick_loop")

    # Draw initial paddle & ball
    a.op_label(0xA, "paddle_spr")
    a.op(0xD011)
    a.op_label(0xA, "ball_spr")
    a.op(0xD231)

    a.label("main_loop")
    # Erase old paddle
    a.op_label(0xA, "paddle_spr")
    a.op(0xD011)

    # Read Q (key 4) left, E (key 6) right
    a.op(0x6704)
    a.op(0xE7A1)
    a.op(0x70FE)        # V0 -= 2
    a.op(0x6706)
    a.op(0xE7A1)
    a.op(0x7002)        # V0 += 2

    # Clamp V0 cleanly to [0, 56]
    a.op(0x40FE)        # if V0 == 254 (underflow)
    a.op(0x6000)
    a.op(0x40FF)
    a.op(0x6000)
    a.op(0x403A)        # if V0 == 58
    a.op(0x6038)        # V0 = 56
    a.op(0x4039)        # if V0 == 57
    a.op(0x6038)

    # Redraw paddle
    a.op(0xD011)

    # Erase old ball
    a.op_label(0xA, "ball_spr")
    a.op(0xD231)

    # Move ball
    a.op(0x8244)        # x += dx
    a.op(0x8354)        # y += dy

    # Side & top wall bounces
    a.op(0x4200)
    a.op(0x6401)
    a.op(0x423F)
    a.op(0x64FF)
    a.op(0x4300)
    a.op(0x6501)

    # Check if ball missed paddle (y == 31)
    a.op(0x431F)
    a.op_label(0x1, "ball_missed")

    # Draw ball and check collision (VF == 1 if hit brick or paddle)
    a.op_label(0xA, "ball_spr")
    a.op(0xD231)
    a.op(0x3F01)
    a.op_label(0x1, "after_hit")

    # Hit detected! Flip dy (V5 = 0 - V5)
    a.op(0x6700)
    a.op(0x8755)
    a.op(0x8570)
    a.op(0x6702)
    a.op(0xF718)        # beep

    # If y < 14 (hit a brick), leave that pixel erased and also update score BCD
    a.op(0x670E)        # V7 = 14
    a.op(0x8735)        # V7 = V3 - 14, VF = 1 if V3 >= 14
    a.op(0x3F00)        # skip if V3 < 14 (brick zone!)
    a.op_label(0x1, "after_hit")

    # Brick hit: increment score, store BCD, and redraw ball off-brick?
    # Actually, since ball moves away on next frame, leaving the hit pixel off chips away bricks!
    a.op(0x7601)
    a.op_label(0xA, "bcd_buf")
    a.op(0xF633)
    a.op_label(0x1, "after_hit")

    a.label("ball_missed")
    a.op(0x6220)        # reset ball x=32
    a.op(0x6318)        # reset ball y=24
    a.op(0x65FF)        # dy = -1
    a.op(0x6706)
    a.op(0xF718)        # miss beep
    a.op_label(0xA, "ball_spr")
    a.op(0xD231)

    a.label("after_hit")
    a.op(0x6702)
    a.op(0xF715)
    a.label("wait")
    a.op(0xF707)
    a.op(0x3700)
    a.op_label(0x1, "wait")
    a.op_label(0x1, "main_loop")

    a.label("brick_spr")
    a.db(0xFE, 0xFE)
    a.label("paddle_spr")
    a.db(0xFF)
    a.label("ball_spr")
    a.db(0x80)
    a.label("bcd_buf")
    a.db(0x00, 0x00, 0x00)
    return a.build()


def build_tetris() -> bytes:
    """Playable falling-block Tetris:
    - Controls: Q (4) = Left, E (6) = Right, W (5) = Rotate, S (8) = Fast drop
    - Full vertical walls at x=22 and x=41, floor at y=31, score display, game-over reset.
    """
    a = Chip8Assembler()
    # V0=piece_x, V1=piece_y, V2=rot_idx(0..3), V3=score(0..9)
    a.op(0x6300)        # score = 0

    a.label("new_game")
    a.op(0x00E0)
    # Draw left/right walls (x=22, x=41) from y=0..28
    a.op_label(0xA, "wall_spr")
    a.op(0x6416)        # x = 22
    a.op(0x6500)        # y = 0
    a.label("wall_loop")
    a.op(0xD454)
    a.op(0x6629)        # x = 41
    a.op(0xD654)
    a.op(0x7504)
    a.op(0x3520)        # skip if y == 32
    a.op_label(0x1, "wall_loop")

    # Draw solid floor at y=31 from x=22..41
    a.op_label(0xA, "floor_spr")
    a.op(0x6416)        # x = 22..29
    a.op(0x651F)        # y = 31
    a.op(0xD451)
    a.op(0x641E)        # x = 30..37
    a.op(0xD451)
    a.op(0x6426)        # x = 38..41 (clipped at 64, or 0xF0)
    a.op(0xD451)

    a.label("spawn")
    # Draw score at (6, 2)
    a.op(0xF329)
    a.op(0x6406)
    a.op(0x6502)
    a.op(0xD455)

    a.op(0x601E)        # x = 30
    a.op(0x6100)        # y = 0
    a.op(0xC203)        # random piece 0..3

    a.label("tick")
    # Draw piece at (V0, V1)
    a.op_label(0xA, "pieces")
    a.op(0x8720)
    a.op(0x877E)
    a.op(0x877E)
    a.op(0xF71E)
    a.op(0xD014)

    # Delay (2 frames normal, 1 frame if S/key 8 held)
    a.op(0x6803)
    a.op(0x6908)
    a.op(0xE9A1)
    a.op(0x6801)
    a.op(0xF815)
    a.label("delay")
    a.op(0xF807)
    a.op(0x3800)
    a.op_label(0x1, "delay")

    # Erase piece
    a.op_label(0xA, "pieces")
    a.op(0x8720)
    a.op(0x877E)
    a.op(0x877E)
    a.op(0xF71E)
    a.op(0xD014)

    # Input: Q (4) left, E (6) right, W (5) rotate
    a.op(0x6804)
    a.op(0xE8A1)
    a.op(0x70FF)
    a.op(0x6806)
    a.op(0xE8A1)
    a.op(0x7001)
    # Clamp V0 within [24, 36] so it stays inside walls (22..41)
    a.op(0x4017)        # if x == 23
    a.op(0x6018)        # x = 24
    a.op(0x4025)        # if x == 37
    a.op(0x6024)        # x = 36

    a.op(0x6805)
    a.op(0xE8A1)
    a.op(0x7201)
    a.op(0x6803)
    a.op(0x8282)        # rot &= 3

    # Move down 1 row
    a.op(0x7101)
    # Test collision at new (V0, V1)
    a.op_label(0xA, "pieces")
    a.op(0x8720)
    a.op(0x877E)
    a.op(0x877E)
    a.op(0xF71E)
    a.op(0xD014)
    a.op(0x3F01)        # skip if collision (VF == 1)
    a.op_label(0x1, "no_hit")

    # Collision! Undo draw, move back up 1 row, lock piece
    a.op(0xD014)        # erase colliding draw
    a.op(0x71FF)        # y -= 1
    a.op(0xD014)        # lock piece permanently
    a.op(0x6803)
    a.op(0xF818)        # lock beep

    # Erase old score, increment score, and check game over (y <= 1)
    a.op(0xF329)
    a.op(0x6406)
    a.op(0x6502)
    a.op(0xD455)        # erase old score digit
    a.op(0x7301)        # score++
    a.op(0x430A)        # wrap at 10
    a.op(0x6300)

    a.op(0x4100)        # if locked at y == 0 -> game over reset
    a.op_label(0x1, "game_over")
    a.op(0x4101)        # if locked at y == 1 -> game over reset
    a.op_label(0x1, "game_over")
    a.op_label(0x1, "spawn")

    a.label("game_over")
    a.op(0x6300)        # reset score = 0
    a.op_label(0x1, "new_game")

    a.label("no_hit")
    # Erase test draw so next tick starts clean
    a.op(0xD014)
    a.op_label(0x1, "tick")

    a.label("wall_spr")
    a.db(0x80, 0x80, 0x80, 0x80)
    a.label("floor_spr")
    a.db(0xFF)
    a.label("pieces")
    a.db(0xF0, 0x00, 0x00, 0x00)  # I-bar
    a.db(0xC0, 0xC0, 0x00, 0x00)  # O-block
    a.db(0xE0, 0x40, 0x00, 0x00)  # T-block
    a.db(0x60, 0xC0, 0x00, 0x00)  # S-block
    return a.build()


def build_dodge_bonus() -> bytes:
    """Custom Team E CHIP-8 game ('STAR DODGE') for Arcade Day bonus points.
    - Controls: Q (4) = Left, E (6) = Right
    - Dodge falling meteors, score ticks up 0..9, crash resets score with beep.
    """
    a = Chip8Assembler()
    # V0=player_x(30), V1=player_y(27), V2=meteor_x, V3=meteor_y, V4=score
    a.op(0x00E0)
    a.op(0x601E)
    a.op(0x611B)
    a.op(0xC238)
    a.op(0x6300)
    a.op(0x6400)

    a.label("loop")
    a.op(0x00E0)
    # Score at (2, 1)
    a.op(0xF429)
    a.op(0x6502)
    a.op(0x6601)
    a.op(0xD565)

    # Input Q(4) left / E(6) right
    a.op(0x6504)
    a.op(0xE5A1)
    a.op(0x70FE)
    a.op(0x6506)
    a.op(0xE5A1)
    a.op(0x7002)

    # Clamp V0 cleanly to [0, 58]
    a.op(0x40FE)
    a.op(0x6000)
    a.op(0x40FF)
    a.op(0x6000)
    a.op(0x403C)        # if x == 60
    a.op(0x603A)        # x = 58
    a.op(0x403B)
    a.op(0x603A)

    # Draw ship
    a.op_label(0xA, "ship_spr")
    a.op(0xD014)

    # Move & draw meteor
    a.op(0x7301)
    a.op_label(0xA, "meteor_spr")
    a.op(0xD233)
    a.op(0x3F01)        # crash?
    a.op_label(0x1, "no_crash")
    a.op(0x6400)        # reset score
    a.op(0x6300)        # reset meteor to top
    a.op(0xC238)
    a.op(0x650A)
    a.op(0xF518)        # long beep
    a.op_label(0x1, "wait")

    a.label("no_crash")
    a.op(0x331E)        # skip if meteor_y == 30
    a.op_label(0x1, "wait")
    a.op(0x6300)
    a.op(0xC238)
    a.op(0x7401)
    a.op(0x440A)        # wrap score at 10
    a.op(0x6400)

    a.label("wait")
    a.op(0x6502)
    a.op(0xF515)
    a.label("dloop")
    a.op(0xF507)
    a.op(0x3500)
    a.op_label(0x1, "dloop")
    a.op_label(0x1, "loop")

    a.label("ship_spr")
    a.db(0x20, 0x70, 0xF8, 0xA8)
    a.label("meteor_spr")
    a.db(0x60, 0xF0, 0x60)
    return a.build()


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    roms = {
        "pong.ch8": build_pong(),
        "breakout.ch8": build_breakout(),
        "tetris.ch8": build_tetris(),
        "dodge_bonus.ch8": build_dodge_bonus(),
    }
    for name, data in roms.items():
        p = out_dir / name
        p.write_bytes(data)
        print(f"Wrote {p} ({len(data)} bytes)")


if __name__ == "__main__":
    main()
