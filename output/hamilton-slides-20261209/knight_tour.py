"""Reproducible knight-tour experiment. Standard library only, Python 3.11+."""
import argparse
import csv
import json
import platform
from pathlib import Path
import statistics
import time

# The order below is also the deterministic tie-break order.
MOVES = ((2, 1), (1, 2), (-1, 2), (-2, 1), (-2, -1), (-1, -2), (1, -2), (2, -1))


def graph(rows, cols):
    return [[nr * cols + nc for dr, dc in MOVES
             if 0 <= (nr := r + dr) < rows and 0 <= (nc := c + dc) < cols]
            for r in range(rows) for c in range(cols)]


def valid(path, adjacency, start, closed=False):
    return (len(path) == len(adjacency) and len(set(path)) == len(adjacency)
            and path[0] == start and all(b in adjacency[a] for a, b in zip(path, path[1:]))
            and (not closed or start in adjacency[path[-1]]))


def solve(adjacency, start, algorithm='ordered', budget=20000, closed=False):
    visited = [False] * len(adjacency)
    visited[start] = True
    path = [start]
    nodes = 1
    backtracks = 0

    def candidates(u):
        choices = [v for v in adjacency[u] if not visited[v]]
        if algorithm != 'dfs':
            choices.sort(key=lambda v: sum(not visited[w] for w in adjacency[v]))
        return choices

    if algorithm == 'greedy':
        while len(path) < len(adjacency):
            choices = candidates(path[-1])
            if not choices:
                return {'status': 'dead_end', 'path': path, 'nodes': nodes, 'backtracks': 0}
            v = choices[0]
            path.append(v)
            visited[v] = True
            nodes += 1
        status = 'found' if valid(path, adjacency, start, closed) else 'not_closed'
        return {'status': status, 'path': path, 'nodes': nodes, 'backtracks': 0}

    class BudgetReached(Exception):
        pass

    def dfs(u):
        nonlocal nodes, backtracks
        if len(path) == len(adjacency):
            return not closed or start in adjacency[u]
        for v in candidates(u):
            if nodes >= budget:
                raise BudgetReached
            visited[v] = True
            path.append(v)
            nodes += 1
            if dfs(v):
                return True
            path.pop()
            visited[v] = False
            backtracks += 1
        return False

    try:
        status = 'found' if dfs(start) else 'exhausted'
    except BudgetReached:
        status = 'budget'
    return {'status': status, 'path': path if status == 'found' else [],
            'nodes': nodes, 'backtracks': backtracks}


def experiment(output):
    output.mkdir(exist_ok=True)
    records = []
    for n in (5, 6, 8):
        adjacency = graph(n, n)
        for algorithm in ('dfs', 'greedy', 'ordered'):
            for start in range(n * n):
                times = []
                for repeat in range(3):
                    before = time.perf_counter_ns()
                    result = solve(adjacency, start, algorithm)
                    times.append((time.perf_counter_ns() - before) / 1e6)
                    if result['status'] == 'found':
                        assert valid(result['path'], adjacency, start)
                records.append({'board': n, 'start': start, 'algorithm': algorithm,
                                **result, 'median_ms': statistics.median(times)})
            subset = [r for r in records if r['board'] == n and r['algorithm'] == algorithm]
            print(n, algorithm, sum(r['status'] == 'found' for r in subset), '/', n*n, flush=True)
    groups = []
    for n in (5, 6, 8):
        for algorithm in ('dfs', 'greedy', 'ordered'):
            group = [r for r in records if r['board'] == n and r['algorithm'] == algorithm]
            groups.append({'board': n, 'algorithm': algorithm, 'cases': len(group),
                           'found': sum(r['status'] == 'found' for r in group),
                           'budget': sum(r['status'] == 'budget' for r in group),
                           'dead_end': sum(r['status'] == 'dead_end' for r in group),
                           'exhausted': sum(r['status'] == 'exhausted' for r in group),
                           'median_nodes': statistics.median(r['nodes'] for r in group),
                           'median_ms': statistics.median(r['median_ms'] for r in group)})
    # Find one verified closed 8x8 tour without relabelling an open tour.
    closed = None
    for start in range(64):
        result = solve(graph(8, 8), start, 'ordered', budget=200000, closed=True)
        if result['status'] == 'found':
            assert valid(result['path'], graph(8, 8), start, closed=True)
            closed = {'start': start, **result}
            break
    assert closed is not None
    # Explicit negative case: 3x3 has an isolated centre, hence no spanning tour.
    negative = solve(graph(3, 3), 0, 'ordered')
    assert negative['status'] == 'exhausted'
    meta = {'python': platform.python_version(), 'platform': platform.platform(),
            'processor': platform.processor(), 'repeats': 3, 'node_budget': 20000,
            'timing_includes': 'solve only, excludes graph construction and rendering',
            'goal': 'Hamilton path, no closure required',
            'distinct_start_cases': 125, 'algorithm_cases': len(records),
            'total_solver_calls': len(records)*3,
            'graph8': {'vertices': 64, 'edges': sum(map(len, graph(8, 8)))//2}}
    data = {'metadata': meta, 'summary': groups, 'records': records,
            'closed8': closed, 'negative3': negative}
    (output / 'results.json').write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    with (output / 'summary.csv').open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(groups[0]));writer.writeheader();writer.writerows(groups)
    return data


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('results'))
    args = parser.parse_args()
    data = experiment(args.output)
    print(json.dumps(data['summary'], indent=2))
