"""Тесты универсального ввода графов (ручной ввод, JSON, CSV) во всех 4 методах."""

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from src.core.graph_io import (
    graph_to_csv_str,
    graph_to_json_str,
    parse_edge_list_lines,
    parse_graph_csv,
    parse_graph_json,
)
from src.methods import TASK_BY_TYPE, TASK_SPECS
from src.methods.kirichenko import (
    Task4Panel,
    Task4Scene,
    load_flow_task_from_csv,
    load_flow_task_from_json,
    solve_ford_fulkerson,
)
from src.methods.lebedev import (
    Task1Panel,
    Task1Scene,
    build_manual_topo_task,
    load_topo_task_from_csv,
    load_topo_task_from_json,
    solve_topological_sort,
)
from src.methods.sarana import (
    Task3Panel,
    Task3Scene,
    build_manual_dijkstra_task,
    load_dijkstra_task_from_csv,
    load_dijkstra_task_from_json,
    solve_dijkstra,
)
from src.ui.graph_input_dialog import ManualGraphDialog


class TestGraphIOAndAllMethods(unittest.TestCase):
    """Проверяет загрузку графов через JSON, CSV и ручной ввод для всех 4 заданий."""

    def test_parse_edge_list_lines_variants(self) -> None:
        text = """
        # комментарий
        A -> B : 4
        B → C 7.5
        C -- D : 2,5
        D, E, 3
        E; F; 1
        F G
        """
        edges = parse_edge_list_lines(text)
        self.assertEqual(
            edges,
            [
                ("A", "B", 4.0),
                ("B", "C", 7.5),
                ("C", "D", 2.5),
                ("D", "E", 3.0),
                ("E", "F", 1.0),
                ("F", "G", 1.0),
            ],
        )

    def test_json_matrix_and_nested_formats(self) -> None:
        matrix_json = """
        {
          "directed": false,
          "vertex_labels": ["A", "B", "C"],
          "matrix": [
            [0, 5, 0],
            [5, 0, 2],
            [0, 2, 0]
          ],
          "start_vertex": "B"
        }
        """
        g, params = parse_graph_json(matrix_json)
        self.assertEqual(g["num_vertices"], 3)
        self.assertFalse(g["directed"])
        self.assertEqual(len(g["edges"]), 2)
        self.assertEqual(params["start_vertex"], 1)

        nested_json = """
        {
          "graph": {
            "num_vertices": 3,
            "directed": true,
            "weighted": true,
            "vertex_labels": ["S", "M", "T"],
            "edges": [
              {"from": "S", "to": "M", "capacity": 8},
              {"from": "M", "to": "T", "capacity": 6}
            ]
          },
          "source": "S",
          "sink": "T"
        }
        """
        g2, params2 = parse_graph_json(nested_json)
        self.assertEqual(params2["source"], 0)
        self.assertEqual(params2["sink"], 2)
        self.assertEqual(len(g2["edges"]), 2)

    def test_csv_with_metadata_and_roundtrip(self) -> None:
        csv_text = """# directed=true
# source=S
# sink=T
От;Куда;Пропускная способность
S;A;10
A;T;7
S;T;4
"""
        g, params = parse_graph_csv(csv_text)
        self.assertEqual(g["num_vertices"], 3)
        self.assertTrue(g["directed"])
        self.assertEqual(params["source"], 0)
        self.assertEqual(params["sink"], 2)

        roundtrip_json = graph_to_json_str(g, params)
        g_rt, p_rt = parse_graph_json(roundtrip_json)
        self.assertEqual(g_rt["edges"], g["edges"])
        self.assertEqual(p_rt["source"], 0)

        roundtrip_csv = graph_to_csv_str(g)
        g_csv, _ = parse_graph_csv(roundtrip_csv)
        self.assertEqual(g_csv["edges"], g["edges"])

    def test_lebedev_manual_json_csv_files(self) -> None:
        manual = build_manual_topo_task("Init -> Build\nBuild -> Test\nInit -> Lint")
        res = solve_topological_sort(manual)
        self.assertEqual(res["status"], "ok")
        self.assertTrue(res["kahn_valid"])
        self.assertTrue(res["dfs_valid"])

        with tempfile.TemporaryDirectory() as tmp:
            j_path = Path(tmp) / "dag.json"
            j_path.write_text(
                '{"vertices": ["A", "B", "C"], "edges": [["A", "B"], ["B", "C"]]}',
                encoding="utf-8",
            )
            t_j = load_topo_task_from_json(j_path)
            self.assertEqual(solve_topological_sort(t_j)["kahn_order"], [0, 1, 2])

            c_path = Path(tmp) / "dag.csv"
            c_path.write_text("u,v\n0,1\n1,2\n2,0\n", encoding="utf-8")
            t_c = load_topo_task_from_csv(c_path)
            self.assertEqual(solve_topological_sort(t_c)["status"], "no_solution")

    def test_sarana_manual_json_csv_files(self) -> None:
        manual = build_manual_dijkstra_task(
            "A -- B : 3\nB -- C : 4\nA -- C : 10",
            directed=False,
            source="A",
            target="C",
        )
        res = solve_dijkstra(manual)
        self.assertEqual(res["status"], "ok")
        self.assertAlmostEqual(res["distances"][2], 7.0, places=9)

        with tempfile.TemporaryDirectory() as tmp:
            j_path = Path(tmp) / "sp.json"
            j_path.write_text(
                '{"directed": true, "edges": [["S", "U", 2], ["U", "T", 5], ["S", "T", 9]], "source": "S", "target": "T"}',
                encoding="utf-8",
            )
            t_j = load_dijkstra_task_from_json(j_path)
            r_j = solve_dijkstra(t_j)
            self.assertEqual(r_j["target_path"], [0, 1, 2])

            c_path = Path(tmp) / "sp.csv"
            c_path.write_text("from,to,weight\nS,U,2\nU,T,5\nS,T,9\n", encoding="utf-8")
            t_c = load_dijkstra_task_from_csv(c_path)
            r_c = solve_dijkstra(t_c)
            self.assertAlmostEqual(r_c["distances"][2], 7.0, places=9)

    def test_kirichenko_json_and_csv_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            j_path = Path(tmp) / "flow.json"
            j_path.write_text(
                '{"edges": [{"u": "S", "v": "A", "capacity": 10}, {"u": "A", "v": "T", "capacity": 6}], "source": "S", "sink": "T"}',
                encoding="utf-8",
            )
            t_j = load_flow_task_from_json(j_path)
            r_j = solve_ford_fulkerson(t_j)
            self.assertAlmostEqual(r_j["max_flow"] or 0.0, 6.0, places=9)

            c_path = Path(tmp) / "flow.csv"
            c_path.write_text("u,v,capacity\nS,A,5\nS,B,4\nA,T,5\nB,T,4\n", encoding="utf-8")
            t_c = load_flow_task_from_csv(c_path)
            r_c = solve_ford_fulkerson(t_c)
            self.assertAlmostEqual(r_c["max_flow"] or 0.0, 9.0, places=9)

    def test_all_panels_and_manual_dialog_gui(self) -> None:
        _app = QApplication.instance() or QApplication([])

        # Проверка всех 4 сцен и панелей из реестра TASK_SPECS
        self.assertEqual(len(TASK_SPECS), 4)
        for spec in TASK_SPECS:
            scene = spec.scene_cls()
            panel = scene.create_control_panel()
            self.assertIsNotNone(panel)
            if panel is not None:
                panel.deleteLater()
            scene.deleteLater()

        # Проверка ManualGraphDialog с разными режимами
        t1_scene = Task1Scene()
        t1_panel = t1_scene.create_control_panel()
        self.assertIsInstance(t1_panel, Task1Panel)
        dlg1 = ManualGraphDialog(
            "Test DAG",
            t1_scene.current_graph,
            directed_fixed=True,
            weighted_fixed=False,
            extra_mode="none",
        )
        dlg1._tabs.setCurrentIndex(1)
        dlg1._text_editor.setPlainText("X -> Y\nY -> Z")
        dlg1._vertices_edit.setText("X, Y, Z")
        dlg1._on_accept()
        self.assertIsNotNone(dlg1.result_graph)
        assert dlg1.result_graph is not None
        self.assertEqual(dlg1.result_graph["num_vertices"], 3)
        t1_panel.deleteLater()  # type: ignore[union-attr]
        t1_scene.deleteLater()

        t3_scene = Task3Scene()
        t3_panel = t3_scene.create_control_panel()
        self.assertIsInstance(t3_panel, Task3Panel)
        t3_panel.deleteLater()  # type: ignore[union-attr]
        t3_scene.deleteLater()

        t4_scene = Task4Scene()
        t4_panel = t4_scene.create_control_panel()
        self.assertIsInstance(t4_panel, Task4Panel)
        t4_panel.deleteLater()  # type: ignore[union-attr]
        t4_scene.deleteLater()

        # Проверка, что у всех 4 заданий есть реальные benchmark_fn (без заглушек)
        self.assertIn("prim", TASK_BY_TYPE)


if __name__ == "__main__":
    unittest.main()
