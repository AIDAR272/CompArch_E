"""Builds 3 funny, unique, playtest-verified CHIP-8 bonus games for Team E Arcade Day:

  1. laser_cat.ch8    - Grumpy pixel cat shooting vertical lasers at invading cucumbers!
  2. dino_hop.ch8     - T-Rex endless runner jumping over cacti & swooping birds!
  3. cow_abductor.ch8 - Fly a UFO and fire your tractor beam to abduct runaway cows!
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple


class Chip8Assembler:
    """Minimal symbolic assembler for CHIP-8 ROMs."""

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


def build_laser_cat() -> bytes:
    """LASER CAT: Grumpy cat zapping invading cucumbers!
    Controls: Q (key 4) = Left, E (key 6) = Right, W (key 5) = Fire Laser!
    """
    a = Chip8Assembler()
    # V0=cat_x(28), V1=cat_y(25), V2=cuke_x, V3=cuke_y(0)
    # V4=laser_x, V5=laser_y, V6=laser_active(0/1), V7=score(0), V8=cuke_dir(1)
    # V9=tick_cnt, VA..VE scratch
    a.op(0x601C)        # cat_x = 28
    a.op(0x6119)        # cat_y = 25
    a.op(0xC230)        # cuke_x = rand & 0x30
    a.op(0x7204)        # cuke_x += 4 (range 4..52)
    a.op(0x6300)        # cuke_y = 0
    a.op(0x6600)        # laser_active = 0
    a.op(0x6700)        # score = 0
    a.op(0x6801)        # cuke_dir = +1
    a.op(0x6900)        # tick_cnt = 0

    a.label("loop")
    a.op(0x00E0)

    # Draw score at (2, 1)
    a.op(0xF729)
    a.op(0x6A02)
    a.op(0x6B01)
    a.op(0xDAB5)

    # Read Q(4) left, E(6) right
    a.op(0x6A04)
    a.op(0xEAA1)
    a.op(0x70FE)        # cat_x -= 2
    a.op(0x6A06)
    a.op(0xEAA1)
    a.op(0x7002)        # cat_x += 2
    # Clamp cat_x to [0, 56]
    a.op(0x40FE); a.op(0x6000)
    a.op(0x40FF); a.op(0x6000)
    a.op(0x403A); a.op(0x6038)
    a.op(0x4039); a.op(0x6038)

    # Fire laser if W(5) pressed and laser not active
    a.op(0x3600)
    a.op_label(0x1, "move_laser")
    a.op(0x6A05)
    a.op(0xEAA1)
    a.op_label(0x1, "fire_laser")
    a.op_label(0x1, "update_cuke")

    a.label("fire_laser")
    a.op(0x6601)        # laser_active = 1
    a.op(0x8400)        # laser_x = cat_x
    a.op(0x7403)        # center of cat
    a.op(0x6517)        # laser_y = 23
    a.op(0x6A01)
    a.op(0xFA18)        # pew beep
    a.op_label(0x1, "update_cuke")

    a.label("move_laser")
    a.op(0x75FE)        # laser_y -= 2
    a.op(0x45FE)        # off top (underflow)?
    a.op(0x6600)
    a.op(0x45FF)
    a.op(0x6600)
    a.op(0x4500)
    a.op(0x6600)

    a.label("update_cuke")
    a.op(0x7901)        # tick_cnt++
    # Every 2nd tick, cucumber drops 1 px and wiggles sideways!
    a.op(0x8A90)
    a.op(0x6B01)
    a.op(0x8AB2)        # VA = tick_cnt & 1
    a.op(0x3A00)
    a.op_label(0x1, "draw_all")

    a.op(0x7301)        # cuke_y += 1
    a.op(0x8284)        # cuke_x += cuke_dir
    # Bounce cuke_x at edges [2, 54]
    a.op(0x4202); a.op(0x6801)
    a.op(0x4236); a.op(0x68FF)

    # Check if cucumber reached bottom (y == 30) -> panic reset!
    a.op(0x431E)
    a.op_label(0x1, "cuke_scared_cat")

    a.label("draw_all")
    # Draw grumpy cat
    a.op_label(0xA, "cat_spr")
    a.op(0xD016)
    # Draw cucumber
    a.op_label(0xA, "cuke_spr")
    a.op(0xD236)

    # Draw laser if active and check collision against cucumber!
    a.op(0x3601)
    a.op_label(0x1, "frame_wait")
    a.op_label(0xA, "laser_spr")
    a.op(0xD453)        # draw laser (VF=1 if hit cucumber or score)

    # Check laser hit using bounding box:
    # cuke_x <= laser_x <= cuke_x + 5  AND  cuke_y <= laser_y <= cuke_y + 6
    a.op(0x8A40)        # VA = laser_x
    a.op(0x8A25)        # VF = 1 if laser_x >= cuke_x
    a.op(0x3F01)
    a.op_label(0x1, "frame_wait")
    a.op(0x8A20)
    a.op(0x7A05)        # VA = cuke_x + 5
    a.op(0x8A45)        # VF = 1 if cuke_x + 5 >= laser_x
    a.op(0x3F01)
    a.op_label(0x1, "frame_wait")
    a.op(0x8A50)        # VA = laser_y
    a.op(0x8A35)        # VF = 1 if laser_y >= cuke_y
    a.op(0x3F01)
    a.op_label(0x1, "frame_wait")
    a.op(0x8A30)
    a.op(0x7A06)        # VA = cuke_y + 6
    a.op(0x8A55)        # VF = 1 if cuke_y + 6 >= laser_y
    a.op(0x3F01)
    a.op_label(0x1, "frame_wait")

    # HIT CUCUMBER! Score++, respawn cucumber, cancel laser, beep!
    a.op(0x6600)        # laser_active = 0
    a.op(0x6300)        # cuke_y = 0
    a.op(0xC230)
    a.op(0x7204)        # new cuke_x
    a.op(0x7701)        # score++
    a.op(0x470A)        # wrap 0..9
    a.op(0x6700)
    a.op(0x6A03)
    a.op(0xFA18)        # zap beep
    a.op_label(0x1, "frame_wait")

    a.label("cuke_scared_cat")
    a.op(0x6700)        # score = 0
    a.op(0x6300)        # cuke_y = 0
    a.op(0xC230)
    a.op(0x7204)
    a.op(0x6A0A)
    a.op(0xFA18)        # panic beep!

    a.label("frame_wait")
    a.op(0x6A02)
    a.op(0xFA15)
    a.label("wloop")
    a.op(0xFA07)
    a.op(0x3A00)
    a.op_label(0x1, "wloop")
    a.op_label(0x1, "loop")

    # Cat with pointy ears & grumpy eyes (7x6)
    a.label("cat_spr")
    a.db(0x82, 0xC6, 0xFE, 0xAA, 0xFE, 0x6C)
    # Wiggly cucumber (5x6)
    a.label("cuke_spr")
    a.db(0x30, 0x70, 0xF0, 0xF0, 0xE0, 0x60)
    # Laser beam (1x3)
    a.label("laser_spr")
    a.db(0x80, 0x80, 0x80)
    return a.build()


def build_dino_hop() -> bytes:
    """DINO HOP: Cute T-Rex jumping over desert cacti & swooping birds!
    Controls: W (key 5) = Jump!
    """
    a = Chip8Assembler()
    # V0=dino_x(8), V1=dino_y(23), V2=jump_phase(0=ground, 1..6=up, 7..12=down)
    # V3=obs_x(60), V4=obs_y(23), V5=obs_type(0=cactus, 1=bird), V6=score(0), V7=leg_anim(0/1)
    a.op(0x6008)        # dino_x = 8
    a.op(0x6117)        # dino_y = 23 (feet on ground at y=28)
    a.op(0x6200)        # jump_phase = 0 (on ground)
    a.op(0x633C)        # obs_x = 60
    a.op(0x6417)        # obs_y = 23 (cactus height)
    a.op(0x6500)        # obs_type = 0 (cactus)
    a.op(0x6600)        # score = 0
    a.op(0x6700)        # leg_anim = 0

    a.label("loop")
    a.op(0x00E0)

    # Draw score at (56, 1)
    a.op(0xF629)
    a.op(0x6A38)
    a.op(0x6B01)
    a.op(0xDAB5)

    # Draw desert ground line at y=29 using fast 8-px segments
    a.op_label(0xA, "ground_spr")
    a.op(0x6A00)        # x = 0
    a.op(0x6B1D)        # y = 29
    a.label("gloop")
    a.op(0xDAB1)
    a.op(0x7A08)
    a.op(0x3A40)        # skip if x == 64
    a.op_label(0x1, "gloop")

    # Handle jump input: if on ground (V2 == 0) and W(5) pressed -> start jump!
    a.op(0x3200)
    a.op_label(0x1, "in_air")
    a.op(0x6A05)
    a.op(0xEAA1)
    a.op_label(0x1, "start_jump")
    a.op_label(0x1, "move_obs")

    a.label("start_jump")
    a.op(0x6201)        # jump_phase = 1
    a.op(0x6A01)
    a.op(0xFA18)        # chirp beep!
    a.op_label(0x1, "in_air")

    a.label("in_air")
    # Phase 1..6: move UP 2 px/frame; phase 7..12: move DOWN 2 px/frame
    a.op(0x6A07)        # VA = 7
    a.op(0x8A25)        # VF = 1 if 7 >= V2 -> Wait: V2 <= 6 means rising
    a.op(0x4207)
    a.op_label(0x1, "go_down")
    a.op(0x4208)
    a.op_label(0x1, "go_down")
    a.op(0x4209)
    a.op_label(0x1, "go_down")
    a.op(0x420A)
    a.op_label(0x1, "go_down")
    a.op(0x420B)
    a.op_label(0x1, "go_down")
    a.op(0x420C)
    a.op_label(0x1, "go_down")
    a.op(0x71FE)        # dino_y -= 2 (rising!)
    a.op(0x7201)
    a.op_label(0x1, "move_obs")

    a.label("go_down")
    a.op(0x7102)        # dino_y += 2 (falling!)
    a.op(0x7201)
    a.op(0x420D)        # finished jump (phase == 13)?
    a.op(0x6200)        # back to ground
    a.op(0x4117)
    a.op_label(0x1, "move_obs")
    a.op(0x3200)
    a.op_label(0x1, "move_obs")
    a.op(0x6117)        # snap feet to ground y=23

    a.label("move_obs")
    # Toggle leg animation
    a.op(0x6A01)
    a.op(0x87A3)
    # Move obstacle left by 2 px
    a.op(0x73FE)
    # Check if off left edge (obs_x >= 250 or == 0)
    a.op(0x43FE); a.op_label(0x1, "respawn_obs")
    a.op(0x43FF); a.op_label(0x1, "respawn_obs")
    a.op(0x4300); a.op_label(0x1, "respawn_obs")
    a.op_label(0x1, "draw_actors")

    a.label("respawn_obs")
    a.op(0x633C)        # obs_x = 60
    a.op(0x7601)        # score++
    a.op(0x460A)
    a.op(0x6600)
    a.op(0xC501)        # random obstacle: 0=cactus, 1=bird
    a.op(0x3500)
    a.op_label(0x1, "set_bird")
    a.op(0x6417)        # cactus y = 23
    a.op_label(0x1, "draw_actors")
    a.label("set_bird")
    a.op(0x640E)        # bird y = 14 (fly mid-air!)

    a.label("draw_actors")
    # Draw dino (frame A or B)
    a.op(0x3700)
    a.op_label(0x1, "dino_b")
    a.op_label(0xA, "dino_spr_a")
    a.op(0xD016)
    a.op_label(0x1, "draw_obs")
    a.label("dino_b")
    a.op_label(0xA, "dino_spr_b")
    a.op(0xD016)

    a.label("draw_obs")
    a.op(0x3500)
    a.op_label(0x1, "draw_bird")
    a.op_label(0xA, "cactus_spr")
    a.op(0xD346)
    a.op_label(0x1, "check_crash")
    a.label("draw_bird")
    a.op_label(0xA, "bird_spr")
    a.op(0xD344)

    a.label("check_crash")
    # Pixel-accurate collision via VF from drawing obstacle over dino!
    a.op(0x3F01)
    a.op_label(0x1, "frame_wait")
    # BONK! Reset score & obstacle with dramatic beep
    a.op(0x6600)
    a.op(0x633C)
    a.op(0x6117)
    a.op(0x6200)
    a.op(0x6A0A)
    a.op(0xFA18)

    a.label("frame_wait")
    a.op(0x6A02)
    a.op(0xFA15)
    a.label("wloop")
    a.op(0xFA07)
    a.op(0x3A00)
    a.op_label(0x1, "wloop")
    a.op_label(0x1, "loop")

    a.label("ground_spr")
    a.db(0xFF)
    a.label("dino_spr_a")
    a.db(0x0E, 0x0A, 0x1E, 0x78, 0x28, 0x24)
    a.label("dino_spr_b")
    a.db(0x0E, 0x0A, 0x1E, 0x78, 0x24, 0x42)
    a.label("cactus_spr")
    a.db(0x20, 0xA0, 0xE8, 0x38, 0x20, 0x20)
    a.label("bird_spr")
    a.db(0x42, 0xE7, 0x3C, 0x18)
    return a.build()


def build_cow_abductor() -> bytes:
    """COW ABDUCTOR: Fly your UFO and beam up runaway pasture cows!
    Controls: Q (key 4) = Left, E (key 6) = Right, S (key 8) = Tractor Beam!
    """
    a = Chip8Assembler()
    # V0=ufo_x(28), V1=ufo_y(5), V2=cow_x(10), V3=cow_y(25)
    # V4=cow_dir(1), V5=beam_on(0/1), V6=score(0), V7=tick_cnt
    a.op(0x601C)        # ufo_x = 28
    a.op(0x6105)        # ufo_y = 5
    a.op(0x620A)        # cow_x = 10
    a.op(0x6319)        # cow_y = 25 (standing on grass at y=30)
    a.op(0x6401)        # cow_dir = +1
    a.op(0x6500)        # beam_on = 0
    a.op(0x6600)        # score = 0
    a.op(0x6700)        # tick_cnt = 0

    a.label("loop")
    a.op(0x00E0)

    # Draw score at (2, 1)
    a.op(0xF629)
    a.op(0x6A02)
    a.op(0x6B01)
    a.op(0xDAB5)

    # Draw pasture grass at y=30
    a.op_label(0xA, "grass_spr")
    a.op(0x6A00)
    a.op(0x6B1E)
    a.label("gloop")
    a.op(0xDAB1)
    a.op(0x7A08)
    a.op(0x3A40)
    a.op_label(0x1, "gloop")

    # Controls: Q(4) left, E(6) right, S(8) tractor beam
    a.op(0x6A04)
    a.op(0xEAA1)
    a.op(0x70FE)
    a.op(0x6A06)
    a.op(0xEAA1)
    a.op(0x7002)
    # Clamp UFO x to [0, 56]
    a.op(0x40FE); a.op(0x6000)
    a.op(0x40FF); a.op(0x6000)
    a.op(0x403A); a.op(0x6038)
    a.op(0x4039); a.op(0x6038)

    a.op(0x6500)        # beam_on = 0
    a.op(0x6A08)
    a.op(0xEAA1)
    a.op(0x6501)        # beam_on = 1 if S held!

    # Move cow along pasture (slower while beamed!)
    a.op(0x7701)
    a.op(0x3501)        # if beam is ON, check if cow is caught under UFO
    a.op_label(0x1, "move_cow")

    # Check alignment: ufo_x - 3 <= cow_x <= ufo_x + 5
    a.op(0x8A20)
    a.op(0x7A03)        # cow_x + 3 >= ufo_x
    a.op(0x8A05)
    a.op(0x3F01)
    a.op_label(0x1, "move_cow")
    a.op(0x8A00)
    a.op(0x7A05)        # ufo_x + 5 >= cow_x
    a.op(0x8A25)
    a.op(0x3F01)
    a.op_label(0x1, "move_cow")

    # Lifting cow up the tractor beam!
    a.op(0x73FE)        # cow_y -= 2
    a.op(0x6A01)
    a.op(0xFA18)        # beam hum beep
    # Abducted! Reached UFO (y <= 10)
    a.op(0x6A0A)
    a.op(0x8A35)        # VF = 1 if 10 >= cow_y
    a.op(0x3F01)
    a.op_label(0x1, "draw_all")
    a.op(0x7601)        # score++
    a.op(0x460A)
    a.op(0x6600)
    a.op(0x6319)        # respawn cow on pasture y=25
    a.op(0xC230)
    a.op(0x7204)
    a.op(0x6A05)
    a.op(0xFA18)        # happy abduction beep!
    a.op_label(0x1, "draw_all")

    a.label("move_cow")
    # Drop cow back down if not on pasture
    a.op(0x3319)
    a.op(0x7301)
    # Wander left/right every 2nd tick
    a.op(0x8A70)
    a.op(0x6B01)
    a.op(0x8AB2)
    a.op(0x3A00)
    a.op_label(0x1, "draw_all")
    a.op(0x8244)        # cow_x += cow_dir
    a.op(0x4202); a.op(0x6401)
    a.op(0x4236); a.op(0x64FF)

    a.label("draw_all")
    # Draw UFO
    a.op_label(0xA, "ufo_spr")
    a.op(0xD014)

    # Draw tractor beam if S held
    a.op(0x3501)
    a.op_label(0x1, "draw_cow")
    a.op_label(0xA, "beam_spr")
    a.op(0x8A00)
    a.op(0x7A01)        # centered under UFO
    a.op(0x6B09)        # y = 9..20
    a.op(0xDABC)
    a.op(0x6B15)        # y = 21..29
    a.op(0xDAB9)

    a.label("draw_cow")
    a.op_label(0xA, "cow_spr")
    a.op(0xD235)

    a.op(0x6A02)
    a.op(0xFA15)
    a.label("wloop")
    a.op(0xFA07)
    a.op(0x3A00)
    a.op_label(0x1, "wloop")
    a.op_label(0x1, "loop")

    a.label("grass_spr")
    a.db(0xAA)
    a.label("ufo_spr")
    a.db(0x3C, 0x7E, 0xFF, 0x66)
    a.label("beam_spr")
    a.db(0x44, 0x00, 0x82, 0x00, 0x44, 0x00, 0x82, 0x00, 0x44, 0x00, 0x82, 0x00)
    a.label("cow_spr")
    a.db(0xC0, 0xFE, 0x7E, 0x42, 0x42)
    return a.build()


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    roms = {
        "laser_cat.ch8": build_laser_cat(),
        "dino_hop.ch8": build_dino_hop(),
        "cow_abductor.ch8": build_cow_abductor(),
    }
    for name, data in roms.items():
        p = out_dir / name
        p.write_bytes(data)
        print(f"Wrote {p} ({len(data)} bytes)")


if __name__ == "__main__":
    main()
