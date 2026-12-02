#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЛР 6. Линейный, бинарный и интерполяционный поиск — завершённая заготовка.

Решение КИМ-06. Проверка и результаты замеров описаны в README.md.

Каждая функция поиска работает с отсортированным по неубыванию массивом
и возвращает пару (индекс найденного элемента или -1, число сравнений ключей).

Запуск: python lab06-search-completed.py --variant N
"""
from __future__ import annotations

import argparse
import bisect
import csv
import random
import statistics
import time
from pathlib import Path

# ---------------------------------------------------------------------------
# 1. Алгоритмы поиска (реализуются вручную, без in/index/bisect в основной части)
# ---------------------------------------------------------------------------


def linear_search(a: list[int], key: int) -> tuple[int, int]:
    """Первое вхождение или −1 и число сравнений с ключом, O(n)."""
    for index, value in enumerate(a):
        if value == key:
            return index, index + 1
    return -1, len(a)


def binary_search(a: list[int], key: int) -> tuple[int, int]:
    """Любое вхождение или −1 и число сравнений с ключом, O(log n)."""
    lo, hi = 0, len(a) - 1
    comparisons = 0
    while lo <= hi:
        # Если ключ существует, хотя бы одно вхождение лежит в [lo, hi].
        mid = (lo + hi) // 2
        value = a[mid]
        comparisons += 1
        if key == value:
            return mid, comparisons
        comparisons += 1
        if key < value:
            hi = mid - 1
        else:
            lo = mid + 1
    return -1, comparisons


def interpolation_search(a: list[int], key: int) -> tuple[int, int]:
    """Любое вхождение или −1 и число сравнений с ключом.

    Ожидается O(log log n) при равномерных данных, в худшем случае O(n).
    """
    lo, hi = 0, len(a) - 1
    comparisons = 0
    while lo <= hi:
        left, right = a[lo], a[hi]
        comparisons += 1
        if key < left:
            break
        comparisons += 1
        if key > right:
            break
        if left == right:
            # Обе проверки границ прошли, поэтому все элементы равны key.
            return lo, comparisons
        mid = lo + (key - left) * (hi - lo) // (right - left)
        value = a[mid]
        comparisons += 1
        if key == value:
            return mid, comparisons
        comparisons += 1
        if key < value:
            hi = mid - 1
        else:
            lo = mid + 1
    return -1, comparisons


# ---------------------------------------------------------------------------
# 2. Данные по варианту: два распределения, присутствующие/отсутствующие ключи
# ---------------------------------------------------------------------------


def make_dataset(n: int, distribution: str, rng: random.Random) -> list[int]:
    """Отсортированный массив n ключей: 'uniform' — равномерное распределение,
    'exponential' — неравномерное (экспоненциальное, значения сгущаются у нуля)."""
    if distribution == "uniform":
        return sorted(rng.randint(0, 10 * n) for _ in range(n))
    if distribution == "exponential":
        return sorted(int(rng.expovariate(1.0 / 1000.0)) for _ in range(n))
    raise ValueError(f"неизвестное распределение: {distribution!r}")


def pick_keys(
    a: list[int], rng: random.Random, count: int, present: bool
) -> list[int]:
    """count ключей для серии поисков: присутствующие берутся из массива,
    отсутствующие подбираются вне множества его значений."""
    if present:
        return [a[rng.randrange(len(a))] for _ in range(count)]
    have = set(a)
    hi = (a[-1] if a else 0) + 2
    keys: list[int] = []
    while len(keys) < count:
        k = rng.randint(-hi, hi)
        if k not in have:
            keys.append(k)
    return keys


# ---------------------------------------------------------------------------
# 3. Репрезентативные тесты и инварианты (шаги 1–3 методики верификации)
# ---------------------------------------------------------------------------

ALGORITHMS = [
    ("linear", linear_search),
    ("binary", binary_search),
    ("interpolation", interpolation_search),
]


def self_check() -> None:
    """Граничные случаи + сверка с эталоном (оператор in, list.index, bisect)."""
    for name, fn in ALGORITHMS:
        # Пустой массив: элемент не найден, сравнений нет.
        assert fn([], 1) == (-1, 0), f"{name}: пустой массив"
        # Один элемент: найден / не найден.
        assert fn([7], 7)[0] == 0, f"{name}: один элемент, ключ найден"
        assert fn([7], 3)[0] == -1, f"{name}: один элемент, ключ отсутствует"
        # Первый, последний и отсутствующие ключи (внутри и вне диапазона).
        a = [1, 3, 3, 5, 8, 13, 21]
        assert fn(a, 1)[0] == 0, f"{name}: первый элемент"
        assert fn(a, 21)[0] == len(a) - 1, f"{name}: последний элемент"
        assert fn(a, 4)[0] == -1, f"{name}: отсутствующий ключ внутри диапазона"
        assert fn(a, 100)[0] == -1, f"{name}: ключ вне диапазона"

    # Сверка с эталоном стандартной библиотеки на случайных массивах.
    rng = random.Random(0)
    for _ in range(300):
        a = sorted(rng.randint(0, 60) for _ in range(rng.randint(1, 40)))
        key = rng.randint(-5, 65)
        # Эталон присутствия ключа — bisect_left (и, эквивалентно, оператор in).
        j = bisect.bisect_left(a, key)
        present = j < len(a) and a[j] == key
        assert present == (key in a)
        for name, fn in ALGORITHMS:
            idx, cmp_count = fn(a, key)
            assert cmp_count >= 1, f"{name}: счётчик сравнений не ведётся"
            if present:
                # При дубликатах бинарный/интерполяционный могут вернуть
                # любое вхождение — проверяем значение по индексу.
                assert idx != -1 and a[idx] == key, f"{name}: ключ не найден"
            else:
                assert idx == -1, f"{name}: найден отсутствующий ключ"
        # Линейный поиск обязан возвращать первое вхождение — эталон list.index.
        if present:
            assert linear_search(a, key)[0] == a.index(key)
    print("self_check: OK")


def check_edge_cases() -> None:
    """Сверка индексов и счётчиков на входах с известным ответом."""
    cases = [
        ([7, 7, 7], 7, [(0, 1), (1, 1), (0, 2)]),
        ([7, 7, 7], 6, [(-1, 3), (-1, 4), (-1, 1)]),
        ([7, 7, 7], 8, [(-1, 3), (-1, 4), (-1, 2)]),
        ([-10, 0, 10], -10, [(0, 1), (0, 3), (0, 3)]),
        ([1, 2], 2, [(1, 2), (1, 3), (1, 3)]),
        ([0, 2, 4], 3, [(-1, 3), (-1, 4), (-1, 5)]),
    ]
    for array, key, expected in cases:
        for (name, fn), result in zip(ALGORITHMS, expected):
            assert fn(array, key) == result, (name, array, key)

    n = 1_000
    array = list(range(n - 1)) + [n * n]
    assert binary_search(array, n - 2)[0] == n - 2
    assert interpolation_search(array, n - 2) == (n - 2, 4 * (n - 2) + 3)
    print("Дополнительные проверки счётчиков и худшего случая: OK")


# ---------------------------------------------------------------------------
# 4. Бенчмарк: сравнения и время от n (методика — docs/reproducibility.md)
# ---------------------------------------------------------------------------

SIZES = [1_000, 3_000, 10_000, 30_000, 100_000]
REPEATS = 5      # число повторов серии замеров (берётся медиана)
N_KEYS = 200     # число ключей в одной серии поисков


def bench(fn, a: list[int], keys: list[int]) -> float:
    """Медиана времени одной серии поисков по REPEATS запускам, с прогревом."""
    for k in keys:  # прогрев — не учитывается
        fn(a, k)
    times = []
    for _ in range(REPEATS):
        t0 = time.perf_counter()
        for k in keys:
            fn(a, k)
        times.append(time.perf_counter() - t0)
    return statistics.median(times)


def mean_comparisons(fn, a: list[int], keys: list[int]) -> float:
    """Среднее число сравнений ключей на один поиск."""
    return statistics.mean(fn(a, k)[1] for k in keys)


def run_benchmarks(seed: int, csv_path: Path | None) -> None:
    rng = random.Random(seed)
    rows = []
    for distribution in ("uniform", "exponential"):
        for n in SIZES:
            a = make_dataset(n, distribution, rng)
            for present in (True, False):
                keys = pick_keys(a, rng, N_KEYS, present)
                key_status = "present" if present else "absent"
                in_range = sum(a[0] <= key <= a[-1] for key in keys)
                for name, fn in ALGORITHMS:
                    comparisons = mean_comparisons(fn, a, keys)
                    seconds = bench(fn, a, keys)
                    rows.append(
                        (distribution, n, key_status, name, in_range,
                         comparisons, seconds)
                    )
                    print(
                        f"{distribution:<11} n={n:>6} {key_status:<7} "
                        f"{name:<13} сравнений={comparisons:>10.2f} "
                        f"t={seconds:.9f} с",
                        flush=True,
                    )
    if csv_path is not None:
        with csv_path.open("w", encoding="utf-8", newline="") as output:
            writer = csv.writer(output)
            writer.writerow(
                ("distribution", "n", "key_status", "algorithm", "keys_in_range",
                 "mean_comparisons", "median_batch_s")
            )
            writer.writerows(rows)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--variant", type=int, required=True, help="номер варианта")
    ap.add_argument("--csv", type=Path, help="путь для сохранения замеров")
    args = ap.parse_args()
    seed = 30 + args.variant
    self_check()
    check_edge_cases()
    run_benchmarks(seed, args.csv)


if __name__ == "__main__":
    main()
