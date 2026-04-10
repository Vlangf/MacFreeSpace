"""Filesystem scanning engine."""

import heapq
import os
import shutil
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

# Lower process priority to avoid starving the system
try:
    os.nice(10)
except OSError:
    pass

_MAX_WORKERS = 4


def get_disk_usage(path: str = "/") -> dict:
    usage = shutil.disk_usage(path)
    return {
        "total": usage.total,
        "used": usage.used,
        "free": usage.free,
    }


def _real_size(stat) -> int:
    """Return actual disk usage (handles sparse files)."""
    return stat.st_blocks * 512


def _get_dir_size_and_children(path: str) -> tuple[int, int]:
    """Compute total size and direct children count in a single walk."""
    total = 0
    children_count = 0
    is_root = True
    stack = [path]
    while stack:
        current = stack.pop()
        try:
            with os.scandir(current) as entries:
                for entry in entries:
                    if is_root:
                        children_count += 1
                    try:
                        if entry.is_file(follow_symlinks=False):
                            total += _real_size(entry.stat(follow_symlinks=False))
                        elif entry.is_dir(follow_symlinks=False):
                            stack.append(entry.path)
                    except (PermissionError, OSError):
                        pass
        except (PermissionError, OSError):
            pass
        is_root = False
    return total, children_count


def scan_directory_shallow(path: str) -> dict:
    """Scan a directory and return children instantly. Dirs have size=None."""
    path = os.path.realpath(path)
    if not os.path.isdir(path):
        return {"error": f"Not a directory: {path}"}

    try:
        entries = list(os.scandir(path))
    except PermissionError:
        return {
            "path": path,
            "name": os.path.basename(path) or path,
            "total_size": 0,
            "children": [],
            "dir_count": 0,
            "error": "Permission denied",
        }

    children = []
    dir_count = 0

    for entry in entries:
        try:
            if entry.is_dir(follow_symlinks=False):
                dir_count += 1
                children.append({
                    "name": entry.name,
                    "path": entry.path,
                    "size": None,
                    "is_dir": True,
                })
            elif entry.is_file(follow_symlinks=False):
                try:
                    stat = entry.stat(follow_symlinks=False)
                    children.append({
                        "name": entry.name,
                        "path": entry.path,
                        "size": _real_size(stat),
                        "is_dir": False,
                    })
                except (PermissionError, OSError):
                    children.append({
                        "name": entry.name,
                        "path": entry.path,
                        "size": 0,
                        "is_dir": False,
                        "error": True,
                    })
        except (PermissionError, OSError):
            pass

    return {
        "path": path,
        "name": os.path.basename(path) or path,
        "children": children,
        "dir_count": dir_count,
    }


def compute_dir_sizes(path: str):
    """Generator yielding {path, name, size, children_count} for each subdir."""
    path = os.path.realpath(path)
    try:
        entries = list(os.scandir(path))
    except (PermissionError, OSError):
        return

    dirs = []
    for entry in entries:
        try:
            if entry.is_dir(follow_symlinks=False):
                dirs.append(entry)
        except (PermissionError, OSError):
            pass

    with ThreadPoolExecutor(max_workers=_MAX_WORKERS) as pool:
        futures = {
            pool.submit(_get_dir_size_and_children, d.path): d
            for d in dirs
        }
        for future in as_completed(futures):
            entry = futures[future]
            size, children_count = future.result()
            yield {
                "path": entry.path,
                "name": entry.name,
                "size": size,
                "children_count": children_count,
            }


def get_biggest_files(path: str, limit: int = 50) -> list:
    """Find the biggest files under path using a heap."""
    path = os.path.realpath(path)
    heap: list[tuple[int, str, str]] = []
    stack = [path]

    while stack:
        current = stack.pop()
        try:
            with os.scandir(current) as entries:
                for entry in entries:
                    try:
                        if entry.is_file(follow_symlinks=False):
                            size = _real_size(entry.stat(follow_symlinks=False))
                            if len(heap) < limit:
                                heapq.heappush(heap, (size, entry.path, entry.name))
                            elif size > heap[0][0]:
                                heapq.heapreplace(heap, (size, entry.path, entry.name))
                        elif entry.is_dir(follow_symlinks=False):
                            stack.append(entry.path)
                    except (PermissionError, OSError):
                        pass
        except (PermissionError, OSError):
            pass

    result = sorted(heap, key=lambda x: x[0], reverse=True)
    return [{"size": size, "path": p, "name": name} for size, p, name in result]
