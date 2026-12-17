"""Модульные тесты для реализации алгоритма Прима (Мимоход) и визуализации."""

import math
import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from src.core.problem import Edge, GraphData, PrimTask
from src.methods.mimohod.task2 import (
    Task2Panel,
    Task2Scene,
    build_adj_from_graph,
    build_adj_matrix_from_graph,
    build_manual_prim_task,
    generate_random_undirected_graph,
    get_sample_task,
    load_prim_task_from_csv,
    load_prim_task_from_json,
    preset_to_task,
    prim_heap,
    prim_matrix,
    run_benchmark,
    solve_prim,
)


class TestPrimAlgorithm(unittest.TestCase):
    """Проверяет корректность обеих реализаций алгоритма Прима, шагов и бенчмарка."""

    def test_sample_graph_mst(self) -> None:
        task = get_sample_task()
        res = solve_prim(task)
        self.assertEqual(res["status"], "ok")
        self.assertTrue(res["is_connected"])
        self.assertAlmostEqual(res["total_weight"] or 0.0, 20.0, places=9)
        self.assertIsNotNone(res["mst_edges"])
        assert res["mst_edges"] is not None
        self.assertEqual(len(res["mst_edges"]), 5)
        self.assertIsNotNone(res["heap_time_ms"])
        self.assertIsNotNone(res["matrix_time_ms"])
        self.assertGreaterEqual(len(res["steps"]), 6)

    def test_heap_and_matrix_agree_on_random_and_edge_cases(self) -> None:
        for v in (1, 2, 5, 12, 30):
            graph = generate_random_undirected_graph(v, v * 3, seed=500 + v, connected=True)
            adj = build_adj_from_graph(graph)
            mat = build_adj_matrix_from_graph(graph)
            c_h, w_h, e_h = prim_heap(v, adj, start=0)
            c_m, w_m, e_m = prim_matrix(v, mat, start=0)
            self.assertTrue(c_h)
            self.assertTrue(c_m)
            self.assertEqual(len(e_h), v - 1)
            self.assertEqual(len(e_m), v - 1)
            self.assertTrue(math.isclose(w_h, w_m, rel_tol=1e-9, abs_tol=1e-9))

        # Параллельные рёбра, петля и отрицательный вес
        special = GraphData(
            num_vertices=4,
            edges=[
                Edge(u=0, v=1, weight=10.0),
                Edge(u=0, v=1, weight=2.0),  # более лёгкое параллельное ребро
                Edge(u=1, v=1, weight=-100.0),  # петля должна игнорироваться
                Edge(u=1, v=2, weight=-3.0),
                Edge(u=2, v=3, weight=5.0),
                Edge(u=0, v=3, weight=6.0),
            ],
            directed=False,
            weighted=True,
            vertex_labels=["A", "B", "C", "D"],
        )
        res = solve_prim(PrimTask(graph=special, start_vertex=0, implementation="both"))
        self.assertEqual(res["status"], "ok")
        # MST: A-B(2) + B-C(-3) + C-D(5) = 4
        self.assertAlmostEqual(res["total_weight"] or 0.0, 4.0, places=9)

    def test_disconnected_graph_returns_no_solution(self) -> None:
        task = preset_to_task("disconnected_6v")
        res = solve_prim(task)
        self.assertEqual(res["status"], "no_solution")
        self.assertFalse(res["is_connected"])
        self.assertIsNone(res["total_weight"])
        self.assertIsNone(res["mst_edges"])
        self.assertTrue(len(res["steps"]) >= 2)

    def test_validation_errors(self) -> None:
        bad_graph = GraphData(
            num_vertices=3,
            edges=[Edge(u=0, v=1, weight=2.0)],
            directed=True,
            weighted=True,
            vertex_labels=None,
        )
        res = solve_prim(PrimTask(graph=bad_graph, start_vertex=10, implementation="both"))
        self.assertEqual(res["status"], "error")
        self.assertFalse(res["is_connected"])

    def test_manual_json_and_csv_prim_loaders(self) -> None:
        manual_task = build_manual_prim_task(
            "A -- B : 4\nA -- C : 2\nB -- C : 5\nB -- D : 1",
            start_vertex="A",
        )
        res_m = solve_prim(manual_task)
        self.assertEqual(res_m["status"], "ok")
        # A-C(2) + A-B(4) + B-D(1) = 7
        self.assertAlmostEqual(res_m["total_weight"] or 0.0, 7.0, places=9)

        json_text = '{"vertices": ["X", "Y", "Z"], "edges": [["X", "Y", 3], ["Y", "Z", 4], ["X", "Z", 10]], "start_vertex": "Y"}'
        json_task = load_prim_task_from_json(json_text, from_file=False)
        res_j = solve_prim(json_task)
        self.assertEqual(res_j["status"], "ok")
        self.assertAlmostEqual(res_j["total_weight"] or 0.0, 7.0, places=9)

        csv_text = "u;v;weight\nX;Y;3\nY;Z;4\nX;Z;10\n"
        csv_task = load_prim_task_from_csv(csv_text, from_file=False)
        res_c = solve_prim(csv_task)
        self.assertEqual(res_c["status"], "ok")
        self.assertAlmostEqual(res_c["total_weight"] or 0.0, 7.0, places=9)

    def test_benchmark_real_execution(self) -> None:
        exp = run_benchmark(v_sizes=(20, 40), avg_degree_mult=3)
        self.assertEqual(exp["task_type"], "prim")
        self.assertEqual(len(exp["points"]), 4)
        algos = {pt["algorithm"] for pt in exp["points"]}
        self.assertEqual(algos, {"Prim (heap)", "Prim (matrix)"})

    def test_scene_and_panel_gui(self) -> None:
        _app = QApplication.instance() or QApplication([])
        scene = Task2Scene()
        panel = scene.create_control_panel()
        self.assertIsInstance(panel, Task2Panel)
        assert isinstance(panel, Task2Panel)

        self.assertNotIn("заглушк", scene.reset_visualization().lower())
        has_more = True
        steps = 0
        while has_more:
            has_more, _msg = scene.step_forward()
            steps += 1
            self.assertLess(steps, 30)
        self.assertGreaterEqual(steps, 5)

        scene.load_preset("telecom_8v")
        self.assertEqual(len(scene.nodes), 8)
        self.assertEqual(scene.last_result["status"], "ok")

        panel.deleteLater()
        scene.deleteLater()


if __name__ == "__main__":
    unittest.main()
