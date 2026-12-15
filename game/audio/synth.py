"""100% code-generated retro horror arcade sound effects using Pygame mixer buffers."""

from array import array
import math
from typing import Dict, List, Optional, Tuple

import pygame


class SoundEngine:
    """Synthesizes square, sine, saw, and noise waveforms into playable SFX."""

    SAMPLE_RATE: int = 22050

    def __init__(self, enabled: bool = True, volume: float = 0.7) -> None:
        self.enabled: bool = enabled
        self.volume: float = max(0.0, min(1.0, volume))
        self.mixer_ready: bool = False
        self._sounds: Dict[str, pygame.mixer.Sound] = {}
        self._init_mixer()

    def _init_mixer(self) -> None:
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=self.SAMPLE_RATE, size=-16, channels=1, buffer=512)
            self.mixer_ready = True
            self._build_all_sounds()
        except pygame.error:
            # Headless / dummy audio devices fail gracefully without crashing gameplay
            self.mixer_ready = False

    def _synth_tones(
        self,
        segments: List[Tuple[float, float, float, str]],
        peak_amp: float = 0.35,
    ) -> Optional[pygame.mixer.Sound]:
        """Generate a 16-bit signed mono PCM Sound from (freq_start, freq_end, dur, wave) tuples."""
        if not self.mixer_ready:
            return None

        buf = array("h")
        sr = self.SAMPLE_RATE
        phase = 0.0

        for f0, f1, dur, wave in segments:
            n_samples = max(1, int(sr * dur))
            for i in range(n_samples):
                t = i / n_samples
                freq = f0 + (f1 - f0) * t
                # Smooth attack & exponential release envelope
                attack = min(1.0, i / max(1.0, sr * 0.008))
                release = (1.0 - t) ** 1.3
                env = attack * release

                phase += (2.0 * math.pi * freq) / sr
                if wave == "square":
                    val = 1.0 if math.sin(phase) >= 0.0 else -1.0
                elif wave == "saw":
                    cyc = (phase / (2.0 * math.pi)) % 1.0
                    val = 2.0 * cyc - 1.0
                elif wave == "noise":
                    # Deterministic pseudo-noise from sin hash
                    val = math.sin(i * 12.9898 + phase) * 43758.5453
                    val = 2.0 * (val - math.floor(val)) - 1.0
                else:
                    val = math.sin(phase)

                sample = int(max(-32767, min(32767, val * env * peak_amp * 32767)))
                buf.append(sample)

        try:
            return pygame.mixer.Sound(buffer=buf.tobytes())
        except pygame.error:
            return None

    def _build_all_sounds(self) -> None:
        specs: Dict[str, Tuple[List[Tuple[float, float, float, str]], float]] = {
            "ui_hover": ([(520, 620, 0.035, "sine")], 0.16),
            "ui_click": ([(660, 880, 0.055, "square")], 0.22),
            "crystal": (
                [(587.3, 620.0, 0.055, "sine"), (880.0, 1174.7, 0.09, "sine")],
                0.30,
            ),
            "unlock": (
                [
                    (330.0, 330.0, 0.07, "square"),
                    (440.0, 440.0, 0.07, "square"),
                    (659.3, 880.0, 0.18, "sine"),
                ],
                0.32,
            ),
            "hit": (
                [(190.0, 75.0, 0.18, "saw"), (110.0, 55.0, 0.14, "noise")],
                0.42,
            ),
            "victory": (
                [
                    (523.3, 523.3, 0.09, "square"),
                    (659.3, 659.3, 0.09, "square"),
                    (784.0, 784.0, 0.09, "square"),
                    (1046.5, 1046.5, 0.24, "sine"),
                ],
                0.30,
            ),
            "game_over": (
                [
                    (220.0, 196.0, 0.16, "saw"),
                    (185.0, 146.8, 0.18, "saw"),
                    (130.8, 73.4, 0.34, "saw"),
                ],
                0.34,
            ),
            "step": ([(420.0, 460.0, 0.025, "sine")], 0.14),
            "menu_move": ([(210.0, 145.0, 0.032, "sine")], 0.14),
            "flashlight_click": (
                [(920.0, 420.0, 0.018, "noise"), (240.0, 120.0, 0.030, "square")],
                0.24,
            ),
            "heartbeat": (
                [
                    (66.0, 38.0, 0.085, "sine"),
                    (18.0, 18.0, 0.065, "sine"),
                    (58.0, 34.0, 0.105, "sine"),
                ],
                0.40,
            ),
        }

        for name, (segments, amp) in specs.items():
            snd = self._synth_tones(segments, peak_amp=amp)
            if snd is not None:
                self._sounds[name] = snd

    def set_enabled(self, enabled: bool) -> None:
        self.enabled = enabled

    def set_volume(self, volume: float) -> None:
        self.volume = max(0.0, min(1.0, volume))

    def play(self, name: str, volume_scale: float = 1.0) -> None:
        """Play a named synthesized sound effect if audio is enabled."""
        if not self.enabled or not self.mixer_ready:
            return
        snd = self._sounds.get(name)
        if snd is not None:
            snd.set_volume(max(0.0, min(1.0, self.volume * volume_scale)))
            snd.play()
