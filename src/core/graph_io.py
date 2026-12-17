"""Универсальный парсинг, загрузка и экспорт графов (ручной ввод, JSON, CSV)."""

from __future__ import annotations

import csv
import io
import json
import math
from pathlib import Path
from typing import Any, Optional, Sequence, Union

from src.core.problem import Edge, GraphData

VertexRef = Union[int, str]

_HEADER_TOKENS = {
    "u",
    "v",
    "from",
    "to",
    "src",
    "dst",
    "source",
    "target",
    "start",
    "end",
    "weight",
    "w",
    "cap",
    "capacity",
    "cost",
    "от",
    "куда",
    "к",
    "начало",
    "конец",
    "источник",
    "сток",
    "вес",
    "стоимость",
    "пропускная способность",
}


def _parse_finite_float(raw: Any, *, field_name: str = "вес") -> float:
    """Преобразует значение в конечное число с плавающей точкой."""
    if isinstance(raw, bool):
        raise ValueError(f"Некорректный {field_name}: '{raw}'.")
    if isinstance(raw, (int, float)):
        val = float(raw)
    elif isinstance(raw, str):
        cleaned = raw.strip().replace(",", ".")
        if not cleaned:
            raise ValueError(f"Пустой {field_name}.")
        try:
            val = float(cleaned)
        except ValueError as exc:
            raise ValueError(f"Некорректный {field_name}: '{raw}'.") from exc
    else:
        raise ValueError(f"Некорректный {field_name}: '{raw}'.")

    if math.isnan(val) or math.isinf(val):
        raise ValueError(f"Некорректный {field_name}: {val} (допустимы только конечные числа).")
    return val


def _split_arrow_line(line: str) -> Optional[tuple[str, str, Optional[str]]]:
    """Разбирает строку со связью вида 'U -> V : W', 'U -- V : W', 'U -> V W' или 'U -> V'."""
    sep = None
    for candidate in ("<->", "->", "→", "--", "—"):
        if candidate in line:
            sep = candidate
            break
    if sep is None:
        return None
    left, right = line.split(sep, 1)
    u_str = left.strip()
    right = right.strip()
    if not u_str or not right:
        return ("", "", "")

    for delim in (":", ";"):
        if delim in right:
            v_part, w_part = right.split(delim, 1)
            return u_str, v_part.strip(), w_part.strip()

    if "," in right:
        parts = [p.strip() for p in right.split(",")]
        if len(parts) == 2 and all(parts):
            return u_str, parts[0], parts[1]
        return ("", "", "")

    parts = right.split()
    if len(parts) == 1:
        return u_str, parts[0].strip(), None
    if len(parts) == 2:
        return u_str, parts[0].strip(), parts[1].strip()
    return ("", "", "")


def parse_edge_list_lines(
    text: str,
    *,
    default_weight: float = 1.0,
    weighted: bool = True,
) -> list[tuple[str, str, float]]:
    """Разбирает текстовое описание рёбер/дуг графа.

    Поддерживаются форматы строк (пустые строки и комментарии '#' игнорируются):
        A -> B : 4
        A -> B 4
        A -> B        (если вес не указан, берётся default_weight)
        A B 4
        A B           (если weighted=False или для веса по умолчанию)
        A, B, 4
        A; B; 4
    """
    parsed: list[tuple[str, str, float]] = []
    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.split("#", 1)[0].strip()
        if not line:
            continue

        arrow_parts = _split_arrow_line(line)
        if arrow_parts is not None:
            u_str, v_str, w_str = arrow_parts
            if not u_str or not v_str or (w_str is not None and not w_str):
                raise ValueError(
                    f"Строка {line_no}: ожидалось 'От -> Куда : Вес' или 'От -> Куда', получено '{raw_line}'."
                )
        else:
            if ";" in line:
                parts = [p.strip() for p in line.split(";")]
            elif "," in line:
                parts = [p.strip() for p in line.split(",")]
            else:
                parts = line.split()

            if len(parts) == 2 and all(parts):
                u_str, v_str, w_str = parts[0], parts[1], None
            elif len(parts) == 3 and all(parts):
                u_str, v_str, w_str = parts[0], parts[1], parts[2]
            else:
                raise ValueError(
                    f"Строка {line_no}: ожидалось 2 или 3 значения (От, Куда[, Вес]), получено '{raw_line}'."
                )

        if w_str is None:
            weight = float(default_weight)
        else:
            try:
                weight = _parse_finite_float(w_str)
            except ValueError as exc:
                raise ValueError(f"Строка {line_no}: {exc}") from exc

        if not weighted and w_str is None:
            weight = float(default_weight)

        parsed.append((u_str, v_str, weight))

    return parsed


def _is_nonneg_int_str(token: str) -> bool:
    return token.isdigit()


def build_graph_from_edge_tuples(
    edges_raw: Sequence[tuple[VertexRef, VertexRef, float]],
    *,
    directed: bool,
    weighted: bool,
    vertex_labels: Optional[Sequence[str]] = None,
    num_vertices: Optional[int] = None,
) -> GraphData:
    """Собирает GraphData из списка рёбер (u, v, weight) с индексами или метками вершин."""
    labels: list[str]
    label_to_id: dict[str, int] = {}
    explicit_vertices = vertex_labels is not None or num_vertices is not None

    if vertex_labels is not None:
        labels = []
        for raw_lbl in vertex_labels:
            clean = str(raw_lbl).strip()
            if not clean:
                raise ValueError("Имя вершины не может быть пустым.")
            if clean in label_to_id:
                raise ValueError(f"Повторяющееся имя вершины: '{clean}'.")
            label_to_id[clean] = len(labels)
            labels.append(clean)
        if num_vertices is not None and num_vertices != len(labels):
            raise ValueError(
                f"num_vertices ({num_vertices}) не совпадает с числом меток ({len(labels)})."
            )
    elif num_vertices is not None:
        if num_vertices < 0:
            raise ValueError("Количество вершин не может быть отрицательным.")
        labels = [str(i) for i in range(num_vertices)]
        label_to_id = {lbl: i for i, lbl in enumerate(labels)}
    else:
        # Автоматический вывод вершин из списка рёбер
        str_tokens: list[str] = []
        all_nonneg_ints = True
        has_zero = False
        max_int = -1

        for u_raw, v_raw, _w in edges_raw:
            for ref in (u_raw, v_raw):
                if isinstance(ref, bool):
                    raise ValueError("Идентификатор вершины не может быть bool.")
                if isinstance(ref, int):
                    if ref < 0:
                        raise ValueError(f"Отрицательный индекс вершины: {ref}.")
                    has_zero = has_zero or (ref == 0)
                    max_int = max(max_int, ref)
                    str_tokens.append(str(ref))
                else:
                    tok = str(ref).strip()
                    if not tok:
                        raise ValueError("Имя вершины не может быть пустым.")
                    str_tokens.append(tok)
                    if _is_nonneg_int_str(tok):
                        val = int(tok)
                        has_zero = has_zero or (val == 0)
                        max_int = max(max_int, val)
                    else:
                        all_nonneg_ints = False

        if edges_raw and all_nonneg_ints and has_zero and max_int <= 5000:
            labels = [str(i) for i in range(max_int + 1)]
        else:
            labels = []
            seen: set[str] = set()
            for tok in str_tokens:
                if tok not in seen:
                    seen.add(tok)
                    labels.append(tok)
        label_to_id = {lbl: i for i, lbl in enumerate(labels)}

    def _resolve(ref: VertexRef) -> int:
        if isinstance(ref, bool):
            raise ValueError("Идентификатор вершины не может быть bool.")
        if isinstance(ref, int):
            if not (0 <= ref < len(labels)):
                raise ValueError(
                    f"Индекс вершины {ref} вне диапазона [0, {max(0, len(labels) - 1)}]."
                )
            return ref
        tok = str(ref).strip()
        if not tok:
            raise ValueError("Имя вершины не может быть пустым.")
        if tok in label_to_id:
            return label_to_id[tok]
        if explicit_vertices and _is_nonneg_int_str(tok):
            idx = int(tok)
            if 0 <= idx < len(labels):
                return idx
        raise ValueError(f"Вершина '{tok}' не найдена в списке вершин.")

    edges: list[Edge] = []
    for u_raw, v_raw, w_raw in edges_raw:
        u_idx = _resolve(u_raw)
        v_idx = _resolve(v_raw)
        w = _parse_finite_float(w_raw)
        edges.append(Edge(u=u_idx, v=v_idx, weight=w if weighted else 1.0))

    return GraphData(
        num_vertices=len(labels),
        edges=edges,
        directed=directed,
        weighted=weighted,
        vertex_labels=labels,
    )


def _resolve_param_vertex(
    value: Any,
    labels: list[str],
    name: str,
) -> Optional[int]:
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError(f"Параметр '{name}' не может быть bool.")
    n = len(labels)
    if isinstance(value, int):
        if not (0 <= value < n):
            raise ValueError(f"Параметр '{name}'={value} вне диапазона [0, {n - 1}].")
        return value
    if isinstance(value, str):
        tok = value.strip()
        if not tok:
            return None
        if tok in labels:
            return labels.index(tok)
        if _is_nonneg_int_str(tok):
            idx = int(tok)
            if 0 <= idx < n:
                return idx
        raise ValueError(f"Вершина '{tok}' для параметра '{name}' не найдена в графе.")
    raise ValueError(f"Некорректный формат параметра '{name}': {value}.")


def _extract_edge_tuple(raw_edge: Any, idx: int, *, default_weight: float) -> tuple[VertexRef, VertexRef, float]:
    if isinstance(raw_edge, (list, tuple)):
        if len(raw_edge) == 2:
            return raw_edge[0], raw_edge[1], float(default_weight)
        if len(raw_edge) == 3:
            return raw_edge[0], raw_edge[1], _parse_finite_float(raw_edge[2])
        raise ValueError(f"Ребро #{idx}: ожидался массив из 2 или 3 элементов.")

    if isinstance(raw_edge, dict):
        u_val = None
        for key in ("u", "from", "source", "src"):
            if key in raw_edge:
                u_val = raw_edge[key]
                break
        v_val = None
        for key in ("v", "to", "target", "dst"):
            if key in raw_edge:
                v_val = raw_edge[key]
                break
        if u_val is None or v_val is None:
            raise ValueError(f"Ребро #{idx}: отсутствуют ключи 'u'/'v' (или 'from'/'to').")

        w_val: Any = None
        for key in ("weight", "w", "capacity", "cap", "cost"):
            if key in raw_edge and raw_edge[key] is not None:
                w_val = raw_edge[key]
                break
        w = float(default_weight) if w_val is None else _parse_finite_float(w_val)
        return u_val, v_val, w

    raise ValueError(f"Ребро #{idx}: ожидался объект или массив [u, v, weight].")


def parse_graph_json(
    raw_text: str,
    *,
    default_directed: bool = True,
    default_weighted: bool = True,
) -> tuple[GraphData, dict[str, Any]]:
    """Разбирает граф и необязательные параметры задачи из JSON-строки.

    Поддерживает стандартный формат GraphData, вложенный формат {'graph': {...}, ...},
    список вершин 'vertices'/'vertex_labels', рёбра-словари или массивы [u, v, w],
    а также матрицу смежности 'matrix' / 'adjacency_matrix'.
    """
    try:
        payload = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Ошибка синтаксиса JSON (строка {exc.lineno}, столбец {exc.colno}): {exc.msg}.") from exc

    if not isinstance(payload, dict):
        raise ValueError("Корневой элемент JSON должен быть объектом ({...}).")

    extra_raw = dict(payload)
    graph_obj = payload.get("graph")
    if isinstance(graph_obj, dict):
        data = dict(graph_obj)
    else:
        data = dict(payload)

    directed = data.get("directed", extra_raw.get("directed", default_directed))
    if not isinstance(directed, bool):
        raise ValueError("Поле 'directed' в JSON должно быть логическим (true/false).")

    weighted = data.get("weighted", extra_raw.get("weighted", default_weighted))
    if not isinstance(weighted, bool):
        raise ValueError("Поле 'weighted' в JSON должно быть логическим (true/false).")

    labels_raw = data.get("vertex_labels")
    if labels_raw is None:
        labels_raw = data.get("vertices")
    if labels_raw is None:
        labels_raw = data.get("nodes")

    explicit_labels: Optional[list[str]] = None
    if labels_raw is not None:
        if isinstance(labels_raw, int) and not isinstance(labels_raw, bool):
            explicit_labels = [str(i) for i in range(labels_raw)]
        elif isinstance(labels_raw, list):
            explicit_labels = []
            for item in labels_raw:
                if isinstance(item, dict):
                    lbl = item.get("label") or item.get("name") or item.get("id")
                    if lbl is None:
                        raise ValueError("Элемент списка вершин должен содержать 'label', 'name' или 'id'.")
                    explicit_labels.append(str(lbl))
                else:
                    explicit_labels.append(str(item))
        else:
            raise ValueError("Поле 'vertex_labels' / 'vertices' должно быть списком или числом.")

    num_vertices_raw = data.get("num_vertices")
    if num_vertices_raw is not None:
        if isinstance(num_vertices_raw, bool) or not isinstance(num_vertices_raw, int):
            raise ValueError("Поле 'num_vertices' должно быть целым числом.")

    matrix_raw = data.get("matrix")
    if matrix_raw is None:
        matrix_raw = data.get("adjacency_matrix")

    if matrix_raw is not None:
        if not isinstance(matrix_raw, list) or not all(isinstance(r, list) for r in matrix_raw):
            raise ValueError("Поле 'matrix' должно быть двумерным массивом.")
        n = len(matrix_raw)
        if num_vertices_raw is not None and num_vertices_raw != n:
            raise ValueError(f"Размер матрицы ({n}) не совпадает с num_vertices ({num_vertices_raw}).")
        for r in matrix_raw:
            if len(r) != n:
                raise ValueError("Матрица смежности должна быть квадратной (N × N).")

        has_null = any(cell is None for row in matrix_raw for cell in row)
        edge_tuples: list[tuple[VertexRef, VertexRef, float]] = []
        for i in range(n):
            j_start = 0 if directed else i + 1
            for j in range(j_start, n):
                if i == j:
                    continue
                cell = matrix_raw[i][j]
                if cell is None:
                    continue
                if isinstance(cell, str) and cell.strip().lower() in ("", "inf", "+inf", "∞", "none", "null"):
                    continue
                val = _parse_finite_float(cell)
                if not has_null and val == 0.0:
                    continue
                edge_tuples.append((i, j, val))
        graph = build_graph_from_edge_tuples(
            edge_tuples,
            directed=directed,
            weighted=weighted,
            vertex_labels=explicit_labels,
            num_vertices=n if explicit_labels is None else None,
        )
    else:
        if "edges" not in data:
            raise ValueError("В JSON отсутствует поле 'edges' (или 'matrix').")
        edges_raw_list = data["edges"]
        if not isinstance(edges_raw_list, list):
            raise ValueError("Поле 'edges' в JSON должно быть списком.")

        edge_tuples = [
            _extract_edge_tuple(item, idx, default_weight=1.0)
            for idx, item in enumerate(edges_raw_list, start=1)
        ]

        # Если список вершин не задан явно, а num_vertices задан — проверяем границы индексов
        if explicit_labels is None and num_vertices_raw is None and not edge_tuples:
            raise ValueError("Граф в JSON пуст: укажите 'num_vertices', 'vertex_labels' или 'edges'.")

        graph = build_graph_from_edge_tuples(
            edge_tuples,
            directed=directed,
            weighted=weighted,
            vertex_labels=explicit_labels,
            num_vertices=num_vertices_raw,
        )

    labels = graph.get("vertex_labels") or [str(i) for i in range(graph["num_vertices"])]
    params: dict[str, Any] = {}
    for key in ("source", "sink", "target", "start_vertex", "start"):
        raw_val = extra_raw.get(key)
        if raw_val is None and isinstance(graph_obj, dict):
            raw_val = graph_obj.get(key)
        resolved = _resolve_param_vertex(raw_val, labels, key)
        if resolved is not None:
            norm_key = "start_vertex" if key == "start" else key
            params[norm_key] = resolved

    if "strategy" in extra_raw and isinstance(extra_raw["strategy"], str):
        params["strategy"] = extra_raw["strategy"]
    if "implementation" in extra_raw and isinstance(extra_raw["implementation"], str):
        params["implementation"] = extra_raw["implementation"]

    return graph, params


def _detect_csv_delimiter(sample_lines: list[str]) -> str:
    for line in sample_lines:
        if ";" in line:
            return ";"
        if "\t" in line:
            return "\t"
        if "," in line:
            return ","
    return ","


def _looks_like_csv_header(row: list[str]) -> bool:
    if len(row) < 2:
        return False
    c0 = row[0].strip().lower()
    c1 = row[1].strip().lower()
    if c0 in _HEADER_TOKENS and c1 in _HEADER_TOKENS:
        return True
    if len(row) >= 3:
        c2 = row[2].strip().lower()
        if c2 in _HEADER_TOKENS:
            return True
        try:
            _parse_finite_float(row[2])
        except ValueError:
            return True
    return False


def _parse_bool_token(raw: str) -> bool:
    val = raw.strip().lower()
    if val in ("1", "true", "yes", "да"):
        return True
    if val in ("0", "false", "no", "нет"):
        return False
    raise ValueError(f"Некорректное булево значение: '{raw}'.")


def parse_graph_csv(
    raw_text: str,
    *,
    default_directed: bool = True,
    default_weighted: bool = True,
) -> tuple[GraphData, dict[str, Any]]:
    """Разбирает граф из CSV-строки со списком рёбер (2 или 3 столбца: u, v[, weight]).

    Поддерживает разделители ',', ';' и TAB, необязательную строку заголовка,
    а также метаданные в комментариях вида '# directed=true', '# source=S', '# sink=T'.
    """
    directed = default_directed
    weighted = default_weighted
    raw_params: dict[str, str] = {}
    explicit_labels: Optional[list[str]] = None
    data_lines: list[str] = []

    for raw_line in raw_text.splitlines():
        stripped = raw_line.strip()
        if not stripped:
            continue
        if stripped.startswith("#"):
            meta_line = stripped[1:].strip()
            if "=" in meta_line:
                k, v = meta_line.split("=", 1)
                k_norm = k.strip().lower()
                v_clean = v.strip()
                if k_norm == "directed":
                    directed = _parse_bool_token(v_clean)
                elif k_norm == "weighted":
                    weighted = _parse_bool_token(v_clean)
                elif k_norm in ("vertices", "vertex_labels"):
                    explicit_labels = [p.strip() for p in v_clean.split(",") if p.strip()]
                elif k_norm in ("source", "sink", "target", "start_vertex", "start"):
                    raw_params[k_norm] = v_clean
            continue
        data_lines.append(stripped)

    if not data_lines:
        raise ValueError("CSV-файл не содержит строк с рёбрами графа.")

    delimiter = _detect_csv_delimiter(data_lines)
    reader = csv.reader(io.StringIO("\n".join(data_lines)), delimiter=delimiter)
    rows = [[cell.strip() for cell in row] for row in reader if any(cell.strip() for cell in row)]

    if not rows:
        raise ValueError("CSV-файл пуст.")

    start_idx = 1 if _looks_like_csv_header(rows[0]) else 0
    if start_idx >= len(rows):
        raise ValueError("CSV-файл содержит только заголовок без рёбер.")

    edge_tuples: list[tuple[VertexRef, VertexRef, float]] = []
    for row_num, row in enumerate(rows[start_idx:], start=start_idx + 1):
        if len(row) == 2:
            u_tok, v_tok = row[0], row[1]
            if not u_tok or not v_tok:
                raise ValueError(f"CSV строка {row_num}: пустое имя вершины.")
            edge_tuples.append((u_tok, v_tok, 1.0))
        elif len(row) == 3:
            u_tok, v_tok, w_tok = row[0], row[1], row[2]
            if not u_tok or not v_tok:
                raise ValueError(f"CSV строка {row_num}: пустое имя вершины.")
            if w_tok == "":
                w = 1.0
            else:
                try:
                    w = _parse_finite_float(w_tok)
                except ValueError as exc:
                    raise ValueError(f"CSV строка {row_num}: {exc}") from exc
            edge_tuples.append((u_tok, v_tok, w))
        else:
            raise ValueError(
                f"CSV строка {row_num}: ожидалось 2 или 3 столбца (От, Куда[, Вес]), получено {len(row)}."
            )

    graph = build_graph_from_edge_tuples(
        edge_tuples,
        directed=directed,
        weighted=weighted,
        vertex_labels=explicit_labels,
    )
    labels = graph.get("vertex_labels") or [str(i) for i in range(graph["num_vertices"])]

    params: dict[str, Any] = {}
    for key, val in raw_params.items():
        resolved = _resolve_param_vertex(val, labels, key)
        if resolved is not None:
            norm_key = "start_vertex" if key == "start" else key
            params[norm_key] = resolved

    return graph, params


def load_graph_from_json_file(
    file_path: str | Path,
    *,
    default_directed: bool = True,
    default_weighted: bool = True,
) -> tuple[GraphData, dict[str, Any]]:
    """Загружает граф и параметры из JSON-файла."""
    path = Path(file_path)
    try:
        text = path.read_text(encoding="utf-8-sig")
    except OSError as exc:
        raise ValueError(f"Не удалось прочитать JSON-файл '{path}': {exc}") from exc
    return parse_graph_json(text, default_directed=default_directed, default_weighted=default_weighted)


def load_graph_from_csv_file(
    file_path: str | Path,
    *,
    default_directed: bool = True,
    default_weighted: bool = True,
) -> tuple[GraphData, dict[str, Any]]:
    """Загружает граф и параметры из CSV-файла."""
    path = Path(file_path)
    try:
        text = path.read_text(encoding="utf-8-sig")
    except OSError as exc:
        raise ValueError(f"Не удалось прочитать CSV-файл '{path}': {exc}") from exc
    return parse_graph_csv(text, default_directed=default_directed, default_weighted=default_weighted)


def graph_to_json_str(graph: GraphData, params: Optional[dict[str, Any]] = None) -> str:
    """Сериализует GraphData (и опциональные параметры) в отформатированный JSON."""
    payload: dict[str, Any] = dict(graph)
    if params:
        for k, v in params.items():
            if v is not None:
                payload[k] = v
    return json.dumps(payload, ensure_ascii=False, indent=2)


def graph_to_csv_str(graph: GraphData) -> str:
    """Сериализует рёбра GraphData в CSV-строку."""
    labels = graph.get("vertex_labels") or [str(i) for i in range(graph["num_vertices"])]
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    if graph["weighted"]:
        writer.writerow(["u", "v", "weight"])
        for e in graph["edges"]:
            writer.writerow([labels[e["u"]], labels[e["v"]], f"{e['weight']:g}"])
    else:
        writer.writerow(["u", "v"])
        for e in graph["edges"]:
            writer.writerow([labels[e["u"]], labels[e["v"]]])
    return buf.getvalue()
