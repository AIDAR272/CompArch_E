"""Pygame display renderer for Team E CHIP-8 Console.

Lead: Alisher Dzhusuev (Input/Output)
Variant Sheet Team E:
  - Screen colours: white on dark blue
  - Pixel size: 10x10 square (640x320 window)
"""

from __future__ import annotations

from typing import List


DARK_BLUE = (10, 25, 47)   # #0A192F
WHITE = (255, 255, 255)    # #FFFFFF


class Chip8Display:
    """Renders the 64x32 CHIP-8 framebuffer in a 640x320 pygame window."""

    def __init__(self, scale: int = 10, title: str = "Team E CHIP-8 Console") -> None:
        import pygame

        self.pygame = pygame
        self.scale = scale
        self.width = 64 * scale
        self.height = 32 * scale
        self.screen = pygame.display.set_mode((self.width, self.height))
        pygame.display.set_caption(title)
        self.font = pygame.font.SysFont("monospace", 14, bold=True)

    def draw(self, framebuffer: List[List[int]], paused: bool = False) -> None:
        """Draw the 64x32 framebuffer using white pixels on a dark blue background."""
        self.screen.fill(DARK_BLUE)
        s = self.scale
        for y, row in enumerate(framebuffer):
            py = y * s
            for x, pixel in enumerate(row):
                if pixel:
                    self.pygame.draw.rect(self.screen, WHITE, (x * s, py, s, s))

        if paused:
            badge = self.font.render("PAUSED [P:Resume | N:Step | R:Reset]", True, DARK_BLUE, WHITE)
            self.screen.blit(badge, (8, 8))

        self.pygame.display.flip()
