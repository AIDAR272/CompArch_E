"""
main.py - the console: window, keyboard, 60 FPS loop, beep.

Run:  python main.py path/to/game.ch8 [--ipf 11] [--trace]
Keys: F1 pause/resume, F2 step one instruction (while paused),
      F3 reset, Esc quit.  Keypad: 1234 / QWER / ASDF / ZXCV.
"""
import argparse
import math
import struct
import sys

import pygame

from chip8 import Chip8, WIDTH, HEIGHT

# ---- TODO: put your team's colours from the variant sheet here ----
FG_COLOR = (0, 255, 70)      # pixel ON
BG_COLOR = (10, 10, 10)      # pixel OFF
# --------------------------------------------------------------------
STNDR=10
SCALE = STNDR
FPS = 6*STNDR

# physical key -> CHIP-8 key
#   1 2 3 4        1 2 3 C
#   Q W E R   -->  4 5 6 D
#   A S D F        7 8 9 E
#   Z X C V        A 0 B F
KEYMAP = {
    pygame.K_1: 0x1, pygame.K_2: 0x2, pygame.K_3: 0x3, pygame.K_4: 0xC,
    pygame.K_q: 0x4, pygame.K_w: 0x5, pygame.K_e: 0x6, pygame.K_r: 0xD,
    pygame.K_a: 0x7, pygame.K_s: 0x8, pygame.K_d: 0x9, pygame.K_f: 0xE,
    pygame.K_z: 0xA, pygame.K_x: 0x0, pygame.K_c: 0xB, pygame.K_v: 0xF,
}


def make_beep():
    """A 440 Hz square-ish tone, generated in code (no sound file needed)."""
    try:
        pygame.mixer.init(frequency=22050, size=-16, channels=1)
    except pygame.error:
        return None                         # no audio device: run silent
    rate = 22050
    samples = rate // 440 * 20              # whole number of periods
    data = b"".join(
        struct.pack("<h", 6000 if math.sin(2 * math.pi * 440 * i / rate) >= 0 else -6000)
        for i in range(samples)
    )
    return pygame.mixer.Sound(buffer=data)


def draw_screen(screen, cpu):
    screen.fill(BG_COLOR)
    d = cpu.display
    for y in range(HEIGHT):
        row = y * WIDTH
        for x in range(WIDTH):
            if d[row + x]:
                pygame.draw.rect(screen, FG_COLOR, (x * SCALE, y * SCALE, SCALE, SCALE))


def main():
    ap = argparse.ArgumentParser(description="CHIP-8 console")
    ap.add_argument("rom", help="path to a .ch8 game")
    ap.add_argument("--ipf", type=int, default=11,
                    help="instructions per frame (10-12 recommended)")
    ap.add_argument("--trace", action="store_true", help="print every instruction")
    args = ap.parse_args()

    cpu = Chip8(trace=args.trace)
    try:
        cpu.load_rom(args.rom)
    except OSError as e:
        sys.exit(f"Cannot open ROM: {e}")

    pygame.init()
    screen = pygame.display.set_mode((WIDTH * SCALE, HEIGHT * SCALE))
    pygame.display.set_caption("CHIP-8 Console")
    clock = pygame.time.Clock()
    beep = make_beep()
    beeping = False
    paused = False
    running = True

    while running:
        step_once = False
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False
            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    running = False
                elif e.key == pygame.K_F1:
                    paused = not paused
                elif e.key == pygame.K_F2 and paused:
                    step_once = True
                elif e.key == pygame.K_F3:
                    cpu.reset()
                elif e.key in KEYMAP:
                    cpu.keys[KEYMAP[e.key]] = True
            elif e.type == pygame.KEYUP:
                if e.key in KEYMAP:
                    cpu.keys[KEYMAP[e.key]] = False

        if step_once:
            cpu.step()
        elif not paused:
            for _ in range(args.ipf):
                cpu.step()
                # "display wait": only one sprite draw per frame, like the
                # original machine (needed by the quirks test).
                if cpu.drew:
                    break
            cpu.tick_timers()               # timers: once per FRAME

        # beep while sound timer > 0
        want = cpu.sound > 0 and not paused
        if beep and want != beeping:
            beep.play(loops=-1) if want else beep.stop()
            beeping = want

        draw_screen(screen, cpu)
        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()


if __name__ == "__main__":
    main()
