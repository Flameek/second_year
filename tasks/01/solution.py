"""ДЗ 1: проверка исходного quicksort и исправление."""
from pathlib import Path
import csv, random, statistics, time, sys
from collections import Counter
import importlib.util
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('original', HERE.parent/'teacher/dz01-ai-code.py')
original = importlib.util.module_from_spec(spec)
spec.loader.exec_module(original)

def quicksort(data):
    if len(data) < 2:
        return list(data)
    pivot = data[len(data)//2]
    less, equal, greater = [], [], []
    for x in data:
        (less if x < pivot else greater if x > pivot else equal).append(x)
    return quicksort(less) + equal + quicksort(greater)

def verify(fn, seed):
    rng = random.Random(seed)
    cases = [[], [1], [2,1], [1,1], [7]*20, list(range(40)), list(range(40,0,-1)), [-4,0,-4,1]]
    cases += [[rng.randint(-30,30) for _ in range(rng.randrange(200))] for _ in range(300)]
    failures = []
    for i, xs in enumerate(cases):
        saved = xs[:]
        actual = fn(xs)
        if not (all(a<=b for a,b in zip(actual,actual[1:])) and Counter(actual)==Counter(saved)
                and actual==sorted(saved) and xs==saved):
            failures.append(i)
    return len(cases), failures

def bench(fn, xs):
    try:
        fn(xs)
        times=[]
        for _ in range(5):
            t=time.perf_counter(); fn(xs); times.append(time.perf_counter()-t)
        return statistics.median(times)
    except RecursionError:
        return 'RecursionError'

def main():
    seed=69
    for name,fn in [('original',original.quicksort),('fixed',quicksort)]:
        total,bad=verify(fn,seed)
        print(name, 'cases=',total,'failed=',len(bad),'first=',bad[:8])
        if name=='fixed': assert not bad
    rng=random.Random(seed)
    with (HERE/'benchmark.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['n','input','original_s','fixed_s'])
        for n in (500,1000,2000,4000,8000):
            random_data=rng.sample(range(n*3),n)
            for name,xs in [('random',random_data),('sorted',sorted(random_data)),('reversed',sorted(random_data,reverse=True))]:
                w.writerow([n,name,bench(original.quicksort,xs),bench(quicksort,xs)])
if __name__=='__main__': main()
