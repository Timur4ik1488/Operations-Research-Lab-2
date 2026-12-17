"""Модульные тесты для реализации алгоритма Форда-Фалкерсона и ручного конструктора сетей."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from src.core.problem import Edge, FlowStrategy, FordFulkersonResult, FordFulkersonTask, GraphData
from src.methods.kirichenko.examples import (
    CustomFlowNetworkBuilder,
    build_bad_dfs_diamond,
    build_custom_network,
    build_custom_network_from_text,
    build_demo_network_7v,
    build_extended_bad_network,
    parse_edge_list_text,
)
from src.methods.kirichenko.experiment import run_path_strategy_experiment
from src.methods.kirichenko.ford_fulkerson import solve_ford_fulkerson
from src.methods.kirichenko.task4 import Task4Panel, Task4Scene, compute_layered_positions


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

    def test_custom_builder_operations_and_validation(self) -> None:
        builder = CustomFlowNetworkBuilder(vertices=["S", "A", "B", "T"], source="S", sink="T")
        idx0 = builder.add_edge("S", "A", 10.0)
        builder.add_edge("A", "B", 5.0)
        builder.add_edge("B", "T", 7.0)
        builder.add_edge("A", "T", 4.0)
        builder.update_edge_capacity(idx0, 12.0)

        task = builder.build(strategy="bfs")
        res = solve_ford_fulkerson(task)
        # S->A (12) -> min(12, A->T(4) + A->B->T(min(5,7)=5)) = 9
        self._assert_valid_flow_and_cut(task, res, expected_max_flow=9.0)

        # Проверка удаления вершины с переиндексацией и сохранением истока/стока
        builder.add_vertex("Unused")
        self.assertEqual(builder.num_vertices, 5)
        builder.remove_vertex("A")
        self.assertEqual(builder.vertex_labels, ["S", "B", "T", "Unused"])
        self.assertEqual(builder.source_index, 0)
        self.assertEqual(builder.sink_index, 2)
        res_after = solve_ford_fulkerson(builder.build())
        self._assert_valid_flow_and_cut(builder.build(), res_after, expected_max_flow=0.0)

        # Ошибки валидации
        with self.assertRaises(ValueError):
            builder.add_vertex("   ")
        with self.assertRaises(ValueError):
            builder.add_edge("S", "B", -1.0)
        with self.assertRaises(ValueError):
            builder.add_edge("S", "B", float("nan"))
        with self.assertRaises(ValueError):
            CustomFlowNetworkBuilder(["S", "T"], source="S", sink="S").build()

    def test_build_custom_network_and_text_parser(self) -> None:
        # 1. Инициализация числом вершин и индексами
        task_int = build_custom_network(
            4,
            [(0, 1, 8), (0, 2, 6), (1, 3, 5), (2, 3, 7), (1, 2, 2)],
            source=0,
            sink=3,
        )
        res_int = solve_ford_fulkerson(task_int)
        # Из S выходят 8+6=14; в T входят 5+7=12 (через 1->2 можно перебросить 2 от 1 к 2, но 2->T=7, 1->T=5 => 12)
        self._assert_valid_flow_and_cut(task_int, res_int, expected_max_flow=12.0)

        # 2. Текстовый парсер с разными форматами, комментариями и дефисами в именах
        text = """
        # Классическая сеть (Cormen et al.), теоретический max flow = 23
        S -> V-1 : 16
        S -> V-2 13
        V-1 V-2 10
        V-2, V-1, 4
        V-1; V-3; 12
        V-3 → V-2 : 9
        V-2 -> V-4 : 14
        V-4 -> V-3 : 7
        V-3 -> T : 20
        V-4 -> T : 4
        """
        parsed = parse_edge_list_text(text)
        self.assertEqual(len(parsed), 10)
        for strat in ("bfs", "dfs", "bad_dfs"):
            with self.subTest(strategy=strat):
                task_txt = build_custom_network_from_text(text, source="S", sink="T", strategy=strat)
                res_txt = solve_ford_fulkerson(task_txt)
                self._assert_valid_flow_and_cut(task_txt, res_txt, expected_max_flow=23.0)

        with self.assertRaises(ValueError):
            parse_edge_list_text("S -> A : -5")
        with self.assertRaises(ValueError):
            parse_edge_list_text("сломанная строка без цены")

    def test_custom_graphs_exact_accuracy_cases(self) -> None:
        """Сверка результатов Форда-Фалкерсона с точными аналитическими значениями на ручных графах."""
        # Кейс 1: сеть с обязательным использованием обратной остаточной дуги (max flow = 2)
        rev_task = build_custom_network(
            ["S", "A", "B", "T"],
            [("S", "A", 1.0), ("S", "B", 1.0), ("A", "B", 1.0), ("A", "T", 1.0), ("B", "T", 1.0)],
            source="S",
            sink="T",
        )
        for strat in ("bfs", "dfs", "bad_dfs"):
            rev_task["strategy"] = strat
            res = solve_ford_fulkerson(rev_task)
            self._assert_valid_flow_and_cut(rev_task, res, expected_max_flow=2.0)

        # Кейс 2: дробные пропускные способности (max flow = 4.25)
        frac_task = build_custom_network(
            ["S", "X", "Y", "T"],
            [
                ("S", "X", 2.5),
                ("S", "Y", 3.75),
                ("X", "Y", 1.25),
                ("X", "T", 1.75),
                ("Y", "T", 2.5),
            ],
            source="S",
            sink="T",
        )
        # Из S выходят 6.25, но в T входят только X->T(1.75) + Y->T(2.5) = 4.25;
        # по S->X можно пустить 1.75 (в T) + 0.75 (в Y), по S->Y пустить 1.75 => итог 4.25.
        for strat in ("bfs", "dfs", "bad_dfs"):
            frac_task["strategy"] = strat
            res = solve_ford_fulkerson(frac_task)
            self._assert_valid_flow_and_cut(frac_task, res, expected_max_flow=4.25)

        # Кейс 3: параллельные дуги, цикл, нулевая дуга и изолированный узел (max flow = 15)
        complex_task = build_custom_network(
            ["S", "A", "B", "C", "Iso", "T"],
            [
                ("S", "A", 7.0),
                ("S", "A", 5.0),   # параллельная дуга, сумма 12
                ("S", "B", 8.0),
                ("A", "C", 10.0),
                ("B", "A", 4.0),
                ("B", "C", 3.0),
                ("C", "B", 2.0),   # цикл B <-> C
                ("B", "T", 0.0),   # нулевая пропускная способность
                ("C", "T", 15.0),
            ],
            source="S",
            sink="T",
        )
        # Разрез {S, A, B, C} vs {T}: дуги B->T(0) и C->T(15) => 15.
        # Поток: S->A(12)->C(10) и A->? Нет: B->A(4), если S->B(8)->C(3) + S->B->A(4)->C:
        # C получает max 10 (от A) + 3 (от B) = 13! Разрез {S, A, B} vs {C, T}: A->C(10) + B->C(3) + B->T(0) = 13!
        for strat in ("bfs", "dfs", "bad_dfs"):
            complex_task["strategy"] = strat
            res = solve_ford_fulkerson(complex_task)
            self._assert_valid_flow_and_cut(complex_task, res, expected_max_flow=13.0)

    def test_task4_scene_and_panel_custom_gui(self) -> None:
        app = QApplication.instance() or QApplication([])
        _ = app

        scene = Task4Scene()
        panel = scene.create_control_panel()
        self.assertIsInstance(panel, Task4Panel)
        assert isinstance(panel, Task4Panel)

        # Переключаемся в режим "Свой граф"
        custom_idx = panel._net_combo.findData("custom")
        self.assertGreaterEqual(custom_idx, 0)
        panel._net_combo.setCurrentIndex(custom_idx)
        self.assertEqual(scene.network_key, "custom")
        self.assertTrue(panel._custom_box.isVisibleTo(panel) or not panel._custom_box.isHidden())

        # Стартовый произвольный граф: S->A(10), S->B(8), A->B(4), A->T(7), B->T(9) -> max flow = 16
        self.assertAlmostEqual(scene.last_result["max_flow"] or 0.0, 16.0, places=9)
        self.assertEqual(len(scene.nodes), 4)
        self.assertEqual(scene.nodes[0].shape_kind, "source")
        self.assertEqual(scene.nodes[3].shape_kind, "sink")

        # Очищаем дуги, добавляем узел C и строим сеть вручную через элементы панели
        panel._on_clear_edges()
        self.assertAlmostEqual(scene.last_result["max_flow"] or 0.0, 0.0, places=9)

        panel._vertex_input.setText("C")
        panel._on_add_vertex()
        self.assertEqual(len(scene.nodes), 5)

        for u_lbl, v_lbl, cap in (
            ("S", "A", 6.0),
            ("A", "C", 5.0),
            ("C", "T", 4.5),
            ("S", "B", 3.0),
            ("B", "T", 3.0),
        ):
            panel._edge_u_combo.setCurrentText(u_lbl)
            panel._edge_v_combo.setCurrentText(v_lbl)
            panel._edge_cap_spin.setValue(cap)
            panel._on_add_edge()

        # Max flow = min(6, 5, 4.5) + min(3, 3) = 4.5 + 3.0 = 7.5
        self.assertAlmostEqual(scene.last_result["max_flow"] or 0.0, 7.5, places=9)
        self.assertEqual(len(scene.edges), 5)
        self.assertTrue(all(e.style_kind == "pipe" and e.directed for e in scene.edges))

        # Изменяем стоимость дуги C->T в таблице (строка 2, столбец 2) с 4.5 на 6.0 -> max flow = 8.0
        cap_item = panel._custom_edges_table.item(2, 2)
        self.assertIsNotNone(cap_item)
        assert cap_item is not None
        cap_item.setText("6")
        self.assertAlmostEqual(scene.last_result["max_flow"] or 0.0, 8.0, places=9)

        # Прогоняем шаги визуализации на сцене
        has_more = True
        steps_count = 0
        while has_more:
            has_more, _msg = scene.step_forward()
            steps_count += 1
            self.assertLess(steps_count, 50)
        self.assertGreaterEqual(steps_count, 2)
        scene.reset_visualization()
        self.assertEqual(scene.edges[0].badge_text, "0/6")

        # Проверка послойного размещения вершин в границах сцены
        pos = compute_layered_positions(
            scene.current_task["graph"]["num_vertices"],
            scene.current_task["graph"]["edges"],
            scene.current_task["source"],
            scene.current_task["sink"],
        )
        self.assertLess(pos[scene.current_task["source"]][0], pos[scene.current_task["sink"]][0])
        for x, y in pos.values():
            self.assertGreaterEqual(x, -400.0)
            self.assertLessEqual(x, 400.0)
            self.assertGreaterEqual(y, -240.0)
            self.assertLessEqual(y, 240.0)

        panel.deleteLater()
        scene.deleteLater()


if __name__ == "__main__":
    unittest.main()
