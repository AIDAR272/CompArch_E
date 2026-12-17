"""LRU Cache Simulator for Week 3 Performance Analysis (Team E).

Lead: Aizhigit Zhigitekov (Performance)
Variant Sheet Team E:
  - Hit time: 1 cycle
  - Miss penalty: 60 cycles
  - Cache sizes: 16, 32, 64, 128, 256, 512 bytes
  - Block sizes: 2, 4, 8, 16 bytes
  - Associativity: Direct-mapped (1-way), 2-way, 4-way with LRU replacement
"""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
from typing import Iterable, List, Optional


@dataclass
class CacheResult:
    cache_size: int
    block_size: int
    associativity: int
    num_sets: int
    accesses: int
    hits: int
    misses: int
    miss_rate: float
    amat: float


def simulate_cache(
    trace: Iterable[int],
    cache_size: int,
    block_size: int,
    associativity: int,
    hit_time: float = 1.0,
    miss_penalty: float = 60.0,
) -> Optional[CacheResult]:
    """Simulate an LRU cache on a sequence of byte memory addresses.

    Returns None if cache_size < block_size * associativity (fewer than 1 set).
    """
    if cache_size < block_size * associativity:
        return None

    num_sets = cache_size // (block_size * associativity)
    sets: List[OrderedDict[int, None]] = [OrderedDict() for _ in range(num_sets)]

    hits = 0
    misses = 0

    for addr in trace:
        block_addr = addr // block_size
        set_idx = block_addr % num_sets
        tag = block_addr // num_sets
        cache_set = sets[set_idx]

        if tag in cache_set:
            hits += 1
            cache_set.move_to_end(tag)
        else:
            misses += 1
            if len(cache_set) >= associativity:
                cache_set.popitem(last=False)
            cache_set[tag] = None

    total = hits + misses
    miss_rate = misses / total if total > 0 else 0.0
    amat = hit_time + miss_rate * miss_penalty
    return CacheResult(
        cache_size=cache_size,
        block_size=block_size,
        associativity=associativity,
        num_sets=num_sets,
        accesses=total,
        hits=hits,
        misses=misses,
        miss_rate=miss_rate,
        amat=amat,
    )
