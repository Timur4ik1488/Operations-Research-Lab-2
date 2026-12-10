"""Задание 4 (Кириченко): Алгоритм Форда-Фалкерсона (max flow / min cut)."""

from src.methods.kirichenko.examples import (
    build_bad_dfs_diamond,
    build_demo_network_7v,
    build_extended_bad_network,
)
from src.methods.kirichenko.experiment import run_path_strategy_experiment
from src.methods.kirichenko.ford_fulkerson import solve_ford_fulkerson

__all__ = [
    "build_bad_dfs_diamond",
    "build_demo_network_7v",
    "build_extended_bad_network",
    "run_path_strategy_experiment",
    "solve_ford_fulkerson",
]
