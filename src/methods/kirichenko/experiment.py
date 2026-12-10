"""Эксперимент: сравнение стратегий выбора увеличивающего пути в алгоритме Форда-Фалкерсона."""

from typing import Sequence

from src.core.problem import BenchmarkPoint, ExperimentResult, FlowStrategy
from src.methods.kirichenko.examples import build_bad_dfs_diamond
from src.methods.kirichenko.ford_fulkerson import solve_ford_fulkerson

DEFAULT_M_VALUES: tuple[int, ...] = (10, 50, 100, 500, 1000, 5000)
STRATEGIES: tuple[FlowStrategy, ...] = ("bfs", "dfs", "bad_dfs")


def run_path_strategy_experiment(
    m_values: Sequence[int] = DEFAULT_M_VALUES,
) -> ExperimentResult:
    """Сравнивает число итераций и время работы стратегий BFS, DFS и bad_dfs.

    На специально построенном «ромбовидном» графе с перемычкой пропускной способности 1
    максимальный поток равен 2*M. Стратегия bad_dfs вынуждена гонять по 1 единице потока
    туда-обратно по перемычке за 2*M итераций, тогда как BFS (Эдмондс-Карп) завершает
    работу за 2 итерации независимо от величины M.
    """
    points: list[BenchmarkPoint] = []

    for m in m_values:
        expected_flow = 2.0 * m
        for strategy in STRATEGIES:
            task = build_bad_dfs_diamond(m=m, strategy=strategy)
            # Для больших M не храним миллион словарей шагов, чтобы не искажать замер памяти/времени.
            result = solve_ford_fulkerson(task, record_steps=False)
            if result["status"] != "ok" or result["max_flow"] != expected_flow:
                raise RuntimeError(
                    f"Некорректный результат при M={m}, strategy={strategy}: {result['message']}"
                )

            points.append(
                BenchmarkPoint(
                    algorithm=f"Ford-Fulkerson ({strategy})",
                    num_vertices=task["graph"]["num_vertices"],
                    num_edges=len(task["graph"]["edges"]),
                    elapsed_ms=result["elapsed_ms"] or 0.0,
                    density_label=f"M={m}",
                    iterations=result["iterations"],
                )
            )

    summary = (
        "При росте пропускной способности M стратегия bad_dfs совершает ровно 2*M итераций "
        "(трудоёмкость зависит от величины потока: O(E * |f*|)), так как на каждом шаге "
        "проталкивает по 1 единице через перемычку и её обратную дугу. "
        "Стандартный DFS в данном графе обходит ветви за 4 итерации (независимо от M), а BFS (Эдмондс-Карп) "
        "всегда выбирает кратчайшие пути S->A->T и S->B->T за 2 итерации (сложность O(V * E^2), "
        "не зависит от величины пропускных способностей)."
    )

    return ExperimentResult(
        task_type="ford_fulkerson",
        points=points,
        summary=summary,
    )
