"""Консольная демонстрация практики и эксперимента для задания 4 (Форд-Фалкерсон)."""

from typing import Optional

from src.methods.kirichenko.examples import build_demo_network_7v
from src.methods.kirichenko.experiment import run_path_strategy_experiment
from src.methods.kirichenko.ford_fulkerson import solve_ford_fulkerson


def _label(idx: int, labels: Optional[list[str]]) -> str:
    """Возвращает текстовую метку вершины или её индекс."""
    if labels and 0 <= idx < len(labels):
        return f"{labels[idx]}({idx})"
    return str(idx)


def print_demo() -> None:
    """Демонстрирует работу алгоритма на транспортной сети из 7 вершин."""
    task = build_demo_network_7v(strategy="bfs")
    labels = task["graph"].get("vertex_labels")
    result = solve_ford_fulkerson(task)

    print("=== Практика: демонстрация на сети из 7 вершин ===")
    print(f"Статус: {result['status']}")
    print(f"Максимальный поток: {result['max_flow']:g}")
    print(f"Число итераций (BFS / Эдмондс-Карп): {result['iterations']}")
    print(f"Время: {result['elapsed_ms']:.4f} мс")

    print("\nШаги (увеличивающие пути):")
    for step in result["steps"]:
        path_nodes = " -> ".join(_label(v, labels) for v in step["path"])  # type: ignore[arg-type]
        print(
            f"  Шаг {step['iteration']}: {path_nodes} | "
            f"протолкнуто = {step['bottleneck']:g} | "
            f"суммарный поток = {step['total_flow']:g}"
        )

    s_nodes = [_label(v, labels) for v in (result["min_cut_s"] or [])]
    t_nodes = [_label(v, labels) for v in (result["min_cut_t"] or [])]
    print("\nМинимальный разрез:")
    print(f"  S = {{{', '.join(s_nodes)}}}")
    print(f"  T = {{{', '.join(t_nodes)}}}")
    cut_capacity = 0.0
    for edge in result["min_cut_edges"] or []:
        cut_capacity += edge["weight"]
        print(
            f"  Дуга разреза: {_label(edge['u'], labels)} -> {_label(edge['v'], labels)}, "
            f"пропускная способность = {edge['weight']:g}"
        )
    print(f"  Суммарная пропускная способность разреза: {cut_capacity:g}")

    print("\nРаспределение потока по дугам:")
    for fe in result["edge_flows"]:
        print(
            f"  {_label(fe['u'], labels)} -> {_label(fe['v'], labels)}: "
            f"{fe['flow']:g} / {fe['capacity']:g}"
        )


def print_experiment() -> None:
    """Запускает эксперимент и печатает сравнительную таблицу по стратегиям."""
    experiment = run_path_strategy_experiment()
    print("\n=== Эксперимент: сравнение стратегий выбора пути ===")
    print(f"{'M':>8} | {'Стратегия':<28} | {'Итераций':>10} | {'Время (мс)':>12}")
    print("-" * 68)
    for point in experiment["points"]:
        print(
            f"{(point['density_label'] or ''):>8} | "
            f"{point['algorithm']:<28} | "
            f"{(point['iterations'] or 0):>10} | "
            f"{point['elapsed_ms']:>12.4f}"
        )
    print("\nВывод:")
    print(experiment["summary"])


if __name__ == "__main__":
    print_demo()
    print_experiment()
