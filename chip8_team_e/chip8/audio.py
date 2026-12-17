"""Pygame audio synthesizer for the CHIP-8 sound timer beep.

Lead: Alisher Dzhusuev (Input/Output)
"""

from __future__ import annotations

import array
import math


class Chip8Audio:
    """Generates a 440 Hz square-wave beep when the CHIP-8 sound timer > 0."""

    def __init__(self, freq: int = 440, volume: float = 0.2) -> None:
        self.enabled = False
        self.playing = False
        self.sound = None
        try:
            import pygame

            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=44100, size=-16, channels=1, buffer=512)
            sample_rate = 44100
            period = max(1, sample_rate // freq)
            amp = int(32767 * volume)
            samples = array.array(
                "h",
                (amp if (i % period) < (period // 2) else -amp for i in range(sample_rate // 10)),
            )
            self.sound = pygame.mixer.Sound(buffer=samples)
            self.enabled = True
        except Exception:
            self.enabled = False

    def update(self, sound_timer: int) -> None:
        """Start or stop the beep depending on whether sound_timer > 0."""
        if not self.enabled or self.sound is None:
            return
        if sound_timer > 0 and not self.playing:
            self.sound.play(loops=-1)
            self.playing = True
        elif sound_timer == 0 and self.playing:
            self.sound.stop()
            self.playing = False

    def stop(self) -> None:
        if self.enabled and self.sound is not None and self.playing:
            self.sound.stop()
            self.playing = False
