"""Модульные тесты для реализации алгоритма Форда-Фалкерсона."""

import unittest

from src.core.problem import Edge, FlowStrategy, FordFulkersonResult, FordFulkersonTask, GraphData
from src.methods.kirichenko.examples import (
    build_bad_dfs_diamond,
    build_demo_network_7v,
    build_extended_bad_network,
)
from src.methods.kirichenko.experiment import run_path_strategy_experiment
from src.methods.kirichenko.ford_fulkerson import solve_ford_fulkerson


class TestFordFulkerson(unittest.TestCase):
    """Проверяет корректность потока, минимального разреза, стратегий и граничных случаев."""

    def _assert_valid_flow_and_cut(
        self,
        task: FordFulkersonTask,
        result: FordFulkersonResult,
        expected_max_flow: float,
    ) -> None:
        self.assertEqual(result["status"], "ok")
        self.assertAlmostEqual(result["max_flow"] or 0.0, expected_max_flow, places=9)

        n = task["graph"]["num_vertices"]
        source = task["source"]
        sink = task["sink"]

        in_flow = [0.0] * n
        out_flow = [0.0] * n
        for fe in result["edge_flows"]:
            self.assertGreaterEqual(fe["flow"], -1e-9)
            self.assertLessEqual(fe["flow"], fe["capacity"] + 1e-9)
            out_flow[fe["u"]] += fe["flow"]
            in_flow[fe["v"]] += fe["flow"]

        for v in range(n):
            if v == source:
                self.assertAlmostEqual(out_flow[v] - in_flow[v], expected_max_flow, places=9)
            elif v == sink:
                self.assertAlmostEqual(in_flow[v] - out_flow[v], expected_max_flow, places=9)
            else:
                self.assertAlmostEqual(in_flow[v], out_flow[v], places=9)

        cut_s = set(result["min_cut_s"] or [])
        cut_t = set(result["min_cut_t"] or [])
        self.assertIn(source, cut_s)
        self.assertIn(sink, cut_t)
        self.assertEqual(cut_s | cut_t, set(range(n)))
        self.assertEqual(cut_s & cut_t, set())

        cut_cap = sum(e["weight"] for e in (result["min_cut_edges"] or []))
        self.assertAlmostEqual(cut_cap, expected_max_flow, places=9)

    def test_demo_network_7v_all_strategies(self) -> None:
        strategies: tuple[FlowStrategy, ...] = ("bfs", "dfs", "bad_dfs")
        for strategy in strategies:
            with self.subTest(strategy=strategy):
                task = build_demo_network_7v(strategy=strategy)
                result = solve_ford_fulkerson(task)
                self._assert_valid_flow_and_cut(task, result, expected_max_flow=26.0)
                self.assertEqual(result["min_cut_s"], [0, 1, 2])
                self.assertEqual(result["min_cut_t"], [3, 4, 5, 6])
                cut_pairs = {(e["u"], e["v"]) for e in (result["min_cut_edges"] or [])}
                self.assertEqual(cut_pairs, {(1, 3), (2, 4)})
                self.assertEqual(len(result["steps"]), result["iterations"])

    def test_bad_dfs_diamond_iterations(self) -> None:
        m = 100
        bfs_res = solve_ford_fulkerson(build_bad_dfs_diamond(m=m, strategy="bfs"))
        dfs_res = solve_ford_fulkerson(build_bad_dfs_diamond(m=m, strategy="dfs"))
        bad_res = solve_ford_fulkerson(build_bad_dfs_diamond(m=m, strategy="bad_dfs"))

        self.assertEqual(bfs_res["max_flow"], 200.0)
        self.assertEqual(dfs_res["max_flow"], 200.0)
        self.assertEqual(bad_res["max_flow"], 200.0)

        self.assertEqual(bfs_res["iterations"], 2)
        self.assertEqual(dfs_res["iterations"], 4)
        self.assertEqual(bad_res["iterations"], 2 * m)

    def test_extended_bad_network_6v(self) -> None:
        m = 50
        bfs_task = build_extended_bad_network(m=m, strategy="bfs")
        bad_task = build_extended_bad_network(m=m, strategy="bad_dfs")

        bfs_res = solve_ford_fulkerson(bfs_task)
        bad_res = solve_ford_fulkerson(bad_task)

        self._assert_valid_flow_and_cut(bfs_task, bfs_res, expected_max_flow=100.0)
        self._assert_valid_flow_and_cut(bad_task, bad_res, expected_max_flow=100.0)
        self.assertEqual(bfs_res["iterations"], 2)
        self.assertEqual(bad_res["iterations"], 2 * m)

    def test_parallel_edges_self_loop_and_zero_capacity(self) -> None:
        graph = GraphData(
            num_vertices=4,
            edges=[
                Edge(u=0, v=1, weight=5.0),
                Edge(u=0, v=1, weight=7.0),  # Параллельная дуга
                Edge(u=1, v=1, weight=9.0),  # Петля
                Edge(u=1, v=2, weight=0.0),  # Нулевая пропускная способность
                Edge(u=1, v=3, weight=10.0),
                Edge(u=2, v=3, weight=10.0),
            ],
            directed=True,
            weighted=True,
            vertex_labels=None,
        )
        task = FordFulkersonTask(graph=graph, source=0, sink=3, strategy="bfs")
        result = solve_ford_fulkerson(task)
        self._assert_valid_flow_and_cut(task, result, expected_max_flow=10.0)

    def test_disconnected_source_and_sink(self) -> None:
        graph = GraphData(
            num_vertices=4,
            edges=[
                Edge(u=0, v=1, weight=5.0),
                Edge(u=2, v=3, weight=5.0),
            ],
            directed=True,
            weighted=True,
            vertex_labels=None,
        )
        task = FordFulkersonTask(graph=graph, source=0, sink=3, strategy="bfs")
        result = solve_ford_fulkerson(task)
        self._assert_valid_flow_and_cut(task, result, expected_max_flow=0.0)
        self.assertEqual(result["iterations"], 0)

    def test_validation_and_iteration_limit_errors(self) -> None:
        bad_graph = GraphData(
            num_vertices=2,
            edges=[Edge(u=0, v=1, weight=-3.0)],
            directed=False,
            weighted=True,
            vertex_labels=None,
        )
        bad_task = FordFulkersonTask(graph=bad_graph, source=0, sink=0, strategy="bfs")
        res = solve_ford_fulkerson(bad_task)
        self.assertEqual(res["status"], "error")
        self.assertIsNone(res["max_flow"])

        limit_task = build_bad_dfs_diamond(m=100, strategy="bad_dfs")
        limit_res = solve_ford_fulkerson(limit_task, max_iterations=10)
        self.assertEqual(limit_res["status"], "error")

    def test_experiment_runner(self) -> None:
        exp = run_path_strategy_experiment(m_values=(10, 50))
        self.assertEqual(exp["task_type"], "ford_fulkerson")
        self.assertEqual(len(exp["points"]), 6)
        self.assertTrue(bool(exp["summary"]))


if __name__ == "__main__":
    unittest.main()
