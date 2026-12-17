"""Задание 4 (Кириченко): Алгоритм Форда-Фалкерсона (max flow / min cut)."""

from src.methods.kirichenko.examples import (
    CustomFlowNetworkBuilder,
    build_bad_dfs_diamond,
    build_custom_network,
    build_custom_network_from_text,
    build_demo_network_7v,
    build_extended_bad_network,
    load_flow_task_from_csv,
    load_flow_task_from_json,
    parse_edge_list_text,
)
from src.methods.kirichenko.experiment import run_path_strategy_experiment
from src.methods.kirichenko.ford_fulkerson import solve_ford_fulkerson
from src.methods.kirichenko.task4 import (
    AUTHOR,
    TASK_TYPE,
    Task4Panel,
    Task4Scene,
    get_sample_task,
    run_benchmark,
    run_benchmark_stub,
    run_stub,
)

__all__ = [
    "AUTHOR",
    "CustomFlowNetworkBuilder",
    "TASK_TYPE",
    "Task4Panel",
    "Task4Scene",
    "build_bad_dfs_diamond",
    "build_custom_network",
    "build_custom_network_from_text",
    "build_demo_network_7v",
    "build_extended_bad_network",
    "get_sample_task",
    "load_flow_task_from_csv",
    "load_flow_task_from_json",
    "parse_edge_list_text",
    "run_benchmark",
    "run_benchmark_stub",
    "run_path_strategy_experiment",
    "run_stub",
    "solve_ford_fulkerson",
]
