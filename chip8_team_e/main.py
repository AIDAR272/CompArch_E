"""Main entry point for Team E's CHIP-8 Retro Game Console.

Team E (COMP 3021 Computer Architecture, Fall 2026):
  - Aidar Nasirov (CPU)
  - Alisher Dzhusuev (Input/Output)
  - Aizhigit Zhigitekov (Performance)

Controls:
  Keypad: 1 2 3 4 / Q W E R / A S D F / Z X C V -> CHIP-8 keys 0..F
  P: Pause / Resume
  N: Step one instruction (while paused)
  R: Reset ROM
  Esc: Quit
"""

from __future__ import annotations

import argparse
from typing import Dict

from chip8.cpu import Chip8CPU


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Team E CHIP-8 Emulator (COMP 3021)")
    parser.add_argument("rom", help="Path to the .ch8 ROM file")
    parser.add_argument("--trace", action="store_true", help="Print PC, opcode, and registers per step")
    parser.add_argument("--headless", action="store_true", help="Run without opening a pygame window")
    parser.add_argument("--frames", type=int, default=600, help="Frames to run in headless mode (60 FPS)")
    parser.add_argument("--ipf", type=int, default=12, help="Instructions per frame (default: 12)")
    parser.add_argument("--scale", type=int, default=10, help="Pixel scale factor (default: 10)")
    return parser.parse_args()


def run_headless(rom_path: str, frames: int, ipf: int, trace: bool) -> None:
    cpu = Chip8CPU(trace=trace, profile=True)
    cpu.load_rom(rom_path)
    for _ in range(frames):
        for _ in range(ipf):
            cpu.step()
        cpu.tick_timers()
    print(cpu.render_ascii())
    print(
        f"\n[Headless Summary] Instructions={cpu.stats.total_instructions} "
        f"Cycles={cpu.stats.total_cycles} "
        f"CPI={cpu.stats.total_cycles / max(1, cpu.stats.total_instructions):.3f}"
    )


def run_gui(rom_path: str, ipf: int, scale: int, trace: bool) -> None:
    import pygame
    from chip8.audio import Chip8Audio
    from chip8.display import Chip8Display

    key_map: Dict[int, int] = {
        pygame.K_1: 0x1, pygame.K_2: 0x2, pygame.K_3: 0x3, pygame.K_4: 0xC,
        pygame.K_q: 0x4, pygame.K_w: 0x5, pygame.K_e: 0x6, pygame.K_r: 0xD,
        pygame.K_a: 0x7, pygame.K_s: 0x8, pygame.K_d: 0x9, pygame.K_f: 0xE,
        pygame.K_z: 0xA, pygame.K_x: 0x0, pygame.K_c: 0xB, pygame.K_v: 0xF,
    }

    pygame.init()
    display = Chip8Display(scale=scale, title=f"Team E CHIP-8 - {rom_path}")
    audio = Chip8Audio()
    cpu = Chip8CPU(trace=trace)
    cpu.load_rom(rom_path)

    clock = pygame.time.Clock()
    paused = False
    running = True

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_p:
                    paused = not paused
                    if paused:
                        audio.stop()
                elif event.key == pygame.K_n and paused:
                    cpu.step()
                elif event.key == pygame.K_t:
                    cpu.trace = not cpu.trace
                elif event.key == pygame.K_BACKSPACE:
                    cpu.reset()
                elif event.key in key_map:
                    cpu.set_key(key_map[event.key], True)
            elif event.type == pygame.KEYUP:
                if event.key in key_map:
                    cpu.set_key(key_map[event.key], False)

        # Note: R is mapped to keypad 0xD; use F5 or Backspace or Shift+R for reset
        keys_pressed = pygame.key.get_pressed()
        if (keys_pressed[pygame.K_LSHIFT] or keys_pressed[pygame.K_RSHIFT]) and keys_pressed[pygame.K_r]:
            cpu.reset()

        if not paused:
            for _ in range(ipf):
                cpu.step()
            cpu.tick_timers()
            audio.update(cpu.sound_timer)

        display.draw(cpu.display, paused=paused)
        clock.tick(60)

    audio.stop()
    pygame.quit()


def main() -> None:
    args = parse_args()
    if args.headless:
        run_headless(args.rom, args.frames, args.ipf, args.trace)
    else:
        run_gui(args.rom, args.ipf, args.scale, args.trace)


if __name__ == "__main__":
    main()
