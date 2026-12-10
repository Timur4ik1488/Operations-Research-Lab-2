"""Реестр заданий по авторам и типам задач команды Говнокодеров."""

from dataclasses import dataclass
from typing import Callable

from src.core.problem import ExperimentResult, TaskType
from src.methods.kirichenko import Task4Scene, run_benchmark_stub as run_bench_4
from src.methods.lebedev import Task1Scene, run_benchmark as run_bench_1
from src.methods.mimohod import Task2Scene, run_benchmark_stub as run_bench_2
from src.methods.sarana import Task3Scene, run_benchmark as run_bench_3
from src.ui.scene_base import SpaceScene


@dataclass(frozen=True)
class TaskSpec:
    """Описание одного задания: тип, автор, кнопка пульта, сцена и замер."""

    number: int
    task_type: TaskType
    author: str
    button_title: str
    subtitle: str
    scene_cls: type[SpaceScene]
    benchmark_fn: Callable[[], ExperimentResult]


TASK_SPECS: tuple[TaskSpec, ...] = (
    TaskSpec(
        number=1,
        task_type="topological_sort",
        author="Лебедев",
        button_title="ЗАДАНИЕ 1",
        subtitle="Топологическая сортировка",
        scene_cls=Task1Scene,
        benchmark_fn=run_bench_1,
    ),
    TaskSpec(
        number=2,
        task_type="prim",
        author="Мимоход",
        button_title="ЗАДАНИЕ 2",
        subtitle="Прим",
        scene_cls=Task2Scene,
        benchmark_fn=run_bench_2,
    ),
    TaskSpec(
        number=3,
        task_type="dijkstra",
        author="Сарана",
        button_title="ЗАДАНИЕ 3",
        subtitle="Дейкстра",
        scene_cls=Task3Scene,
        benchmark_fn=run_bench_3,
    ),
    TaskSpec(
        number=4,
        task_type="ford_fulkerson",
        author="Кириченко",
        button_title="ЗАДАНИЕ 4",
        subtitle="Форд-Фалкерсон",
        scene_cls=Task4Scene,
        benchmark_fn=run_bench_4,
    ),
)

TASK_BY_TYPE: dict[TaskType, TaskSpec] = {spec.task_type: spec for spec in TASK_SPECS}

__all__ = ["TASK_BY_TYPE", "TASK_SPECS", "TaskSpec"]
