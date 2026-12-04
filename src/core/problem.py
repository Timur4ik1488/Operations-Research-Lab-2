"""Общие форматы графов, задач, экспериментов и результатов."""

from typing import Any, Literal, Optional, TypedDict


TaskType = Literal["topological_sort", "prim", "dijkstra", "ford_fulkerson"]  # Тип задания команды Говнокодеров.
SolveStatus = Literal["ok", "no_solution", "error"]  # Чем закончилось решение.
PrimImpl = Literal["heap", "matrix", "both"]  # Версия алгоритма Прима.
DijkstraImpl = Literal["heap", "naive", "both"]  # Версия алгоритма Дейкстры.
FlowStrategy = Literal["dfs", "bfs", "bad_dfs"]  # Стратегия поиска увеличивающего пути.


# ============================================================================
# Общие структуры: граф, БД-пресеты и замеры экспериментов
# ============================================================================


class Edge(TypedDict):
    """Ребро (или дуга) графа."""

    u: int  # Начальная вершина (индекс 0..V-1).
    v: int  # Конечная вершина (индекс 0..V-1).
    weight: float  # Вес ребра (или пропускная способность; 1.0 для невзвешенных графов).


class GraphData(TypedDict):
    """Универсальное описание графа для всех заданий, БД и интерфейса."""

    num_vertices: int  # Количество вершин V (индексы 0..V-1).
    edges: list[Edge]  # Список рёбер / дуг графа.
    directed: bool  # True — ориентированный граф, False — неориентированный.
    weighted: bool  # True — взвешенный граф, False — невзвешенный.
    vertex_labels: Optional[list[str]]  # Названия вершин (если None — номера 0..V-1).


class SavedPreset(TypedDict):
    """Сохранённый в БД набор входных данных для автозаполнения формы."""

    id: Optional[int]  # ID записи в БД; None до сохранения.
    title: str  # Название примера в списке выбора.
    task_type: TaskType  # К какому заданию относится пресет.
    graph: GraphData  # Сохранённый граф.
    params: dict[str, Any]  # Доп. параметры (source, sink, target, start_vertex и т.д.).
    description: Optional[str]  # Краткое описание примера.


class BenchmarkPoint(TypedDict):
    """Одна точка замера производительности для экспериментов и графиков."""

    algorithm: str  # Название алгоритма/реализации (например, "Kahn", "Prim (heap)").
    num_vertices: int  # Число вершин V.
    num_edges: int  # Число рёбер E.
    elapsed_ms: float  # Время работы в миллисекундах.
    density_label: Optional[str]  # Метка плотности ("E≈V", "E≈V²", "E=5V" и т.п.).
    iterations: Optional[int]  # Число итераций (актуально для Форда-Фалкерсона).


class ExperimentResult(TypedDict):
    """Набор точек замера и вывод по эксперименту."""

    task_type: TaskType  # Тип задания.
    points: list[BenchmarkPoint]  # Точки замеров для таблиц и графиков.
    summary: Optional[str]  # Краткий текстовый вывод по эксперименту.


# ============================================================================
# Задание 1 (Лебедев): Топологическая сортировка (алгоритм Кана и DFS)
# ============================================================================


class TopoSortTask(TypedDict):
    """Входные данные для топологической сортировки."""

    graph: GraphData  # Ориентированный граф (DAG).
    run_kahn: bool  # Запускать ли алгоритм Кана (BFS).
    run_dfs: bool  # Запускать ли DFS-версию.


class TopoSortResult(TypedDict):
    """Результат топологической сортировки двумя способами."""

    status: SolveStatus  # "ok", если граф ацикличен; "no_solution", если есть цикл.
    is_dag: bool  # True, если в графе нет циклов.
    kahn_order: Optional[list[int]]  # Порядок вершин по алгоритму Кана.
    dfs_order: Optional[list[int]]  # Порядок вершин по DFS-версии.
    kahn_valid: Optional[bool]  # Корректен ли порядок, найденный алгоритмом Кана.
    dfs_valid: Optional[bool]  # Корректен ли порядок, найденный DFS-версией.
    orders_differ: Optional[bool]  # Различаются ли два допустимых порядка.
    kahn_time_ms: Optional[float]  # Время работы алгоритма Кана (мс).
    dfs_time_ms: Optional[float]  # Время работы DFS-версии (мс).
    steps: list[dict[str, object]]  # Промежуточные шаги работы алгоритмов.
    message: Optional[str]  # Пояснение к результату (например, найденный цикл).


# ============================================================================
# Задание 2 (Мимоход): Алгоритм Прима (двоичная куча и матрица смежности)
# ============================================================================


class PrimTask(TypedDict):
    """Входные данные для построения MST алгоритмом Прима."""

    graph: GraphData  # Взвешенный неориентированный граф.
    start_vertex: int  # Стартовая вершина (обычно 0).
    implementation: PrimImpl  # Какую версию запускать: "heap", "matrix" или "both".


class PrimResult(TypedDict):
    """Минимальное остовное дерево и его суммарный вес."""

    status: SolveStatus  # "ok" или "no_solution" (если граф несвязный).
    is_connected: bool  # Связен ли граф.
    total_weight: Optional[float]  # Суммарный вес MST.
    mst_edges: Optional[list[Edge]]  # Список рёбер, вошедших в MST.
    heap_time_ms: Optional[float]  # Время версии с двоичной кучей (мс).
    matrix_time_ms: Optional[float]  # Время матричной версии O(V²) (мс).
    steps: list[dict[str, object]]  # Шаги добавления рёбер в остов.
    message: Optional[str]  # Пояснение к результату.


# ============================================================================
# Задание 3 (Сарана): Алгоритм Дейкстры (двоичная куча и наивная O(V²))
# ============================================================================


class DijkstraTask(TypedDict):
    """Входные данные для поиска кратчайших путей от одного источника."""

    graph: GraphData  # Взвешенный граф с неотрицательными весами.
    source: int  # Начальная вершина (источник).
    target: Optional[int]  # Целевая вершина для выделения пути (если нужна).
    implementation: DijkstraImpl  # Какую версию запускать: "heap", "naive" или "both".


class DijkstraResult(TypedDict):
    """Кратчайшие расстояния, предки и восстановленные пути."""

    status: SolveStatus  # Чем закончилось решение.
    source: int  # Исходная вершина.
    distances: dict[int, float]  # Кратчайшие расстояния от source до всех вершин.
    predecessors: dict[int, Optional[int]]  # Предки вершин для восстановления путей.
    paths: dict[int, list[int]]  # Восстановленные пути от source до достижимых вершин.
    target_path: Optional[list[int]]  # Кратчайший путь до target, если он задан.
    heap_time_ms: Optional[float]  # Время версии с двоичной кучей (мс).
    naive_time_ms: Optional[float]  # Время наивной версии O(V²) (мс).
    steps: list[dict[str, object]]  # Шаги релаксации вершин/рёбер.
    message: Optional[str]  # Пояснение к результату.


# ============================================================================
# Задание 4 (Кириченко): Алгоритм Форда-Фалкерсона (max flow / min cut)
# ============================================================================


class FlowEdge(TypedDict):
    """Итоговый поток и пропускная способность на одной дуге сети."""

    u: int  # Начальная вершина дуги.
    v: int  # Конечная вершина дуги.
    capacity: float  # Пропускная способность.
    flow: float  # Величина потока по дуге.


class FordFulkersonTask(TypedDict):
    """Входные данные для поиска максимального потока и минимального разреза."""

    graph: GraphData  # Ориентированная сеть (веса рёбер = пропускные способности).
    source: int  # Исток сети.
    sink: int  # Сток сети.
    strategy: FlowStrategy  # Стратегия выбора пути: "dfs", "bfs" или "bad_dfs".


class FordFulkersonResult(TypedDict):
    """Максимальный поток, минимальный разрез и распределение потоков."""

    status: SolveStatus  # Чем закончилось решение.
    max_flow: Optional[float]  # Величина максимального потока.
    min_cut_edges: Optional[list[Edge]]  # Рёбра минимального разреза (из S в T).
    min_cut_s: Optional[list[int]]  # Вершины стороны истока S.
    min_cut_t: Optional[list[int]]  # Вершины стороны стока T.
    edge_flows: list[FlowEdge]  # Поток по каждой дуге сети.
    iterations: int  # Число найденных увеличивающих путей.
    elapsed_ms: Optional[float]  # Время работы алгоритма (мс).
    steps: list[dict[str, object]]  # Увеличивающие пути и протолкнутый поток по шагам.
    message: Optional[str]  # Пояснение к результату.
