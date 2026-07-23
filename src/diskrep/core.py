'''Disk usage aggregation for the diskrep CLI.'''
from __future__ import annotations

import json
import os
import stat
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence


@dataclass(frozen=True)
class EntryUsage:
    '''One immediate child of the scan root.'''
    name: str
    path: str
    size: int
    is_dir: bool


@dataclass(frozen=True)
class ScanResult:
    '''Aggregated result returned to the CLI.'''
    root: str
    entries: tuple[EntryUsage, ...]
    total_bytes: int
    scanned_entries: int
    skipped_entries: int
    errors: tuple[str, ...]


def _size_of(path: Path, excluded: set[str], errors: list[str]) -> int:
    try:
        info = path.lstat()
    except OSError as exc:
        errors.append(f'{path}: {exc.strerror or exc}')
        return 0
    if stat.S_ISLNK(info.st_mode):
        return 0
    if stat.S_ISREG(info.st_mode):
        return info.st_size
    if not stat.S_ISDIR(info.st_mode):
        return 0
    total = 0
    try:
        with os.scandir(path) as children:
            for child in children:
                if child.name in excluded:
                    continue
                total += _size_of(Path(child.path), excluded, errors)
    except OSError as exc:
        errors.append(f'{path}: {exc.strerror or exc}')
    return total


def scan(root: str | Path, *, min_bytes: int = 0, top: int | None = None,
         include_files: bool = True, exclude: Sequence[str] = ()) -> ScanResult:
    '''Aggregate apparent sizes for immediate children of root.'''
    root_path = Path(root).expanduser()
    if not root_path.exists():
        raise FileNotFoundError(str(root_path))
    if not root_path.is_dir():
        raise NotADirectoryError(str(root_path))
    excluded = set(exclude)
    entries: list[EntryUsage] = []
    errors: list[str] = []
    total_bytes = 0
    scanned = 0
    skipped = 0
    with os.scandir(root_path) as children:
        for child in children:
            if child.name in excluded:
                skipped += 1
                continue
            scanned += 1
            is_dir = child.is_dir(follow_symlinks=False)
            if not include_files and not is_dir:
                continue
            size = _size_of(Path(child.path), excluded, errors)
            entries.append(EntryUsage(child.name, child.path, size, is_dir))
            total_bytes += size
    kept = [entry for entry in entries if entry.size >= min_bytes]
    kept.sort(key=lambda entry: (-entry.size, entry.name))
    if top is not None:
        kept = kept[:top]
    return ScanResult(str(root_path), tuple(kept), total_bytes, scanned, skipped, tuple(errors))


def format_bytes(value: int) -> str:
    '''Return a compact binary size string.'''
    units = ('B', 'KB', 'MB', 'GB', 'TB', 'PB')
    amount = float(value)
    for unit in units:
        if amount < 1024 or unit == units[-1]:
            if unit == 'B':
                return f'{int(amount)} B'
            return f'{amount:.1f} {unit}'
        amount /= 1024
    return f'{value} B'


def format_table(result: ScanResult) -> str:
    '''Render a fixed-width table with a total line.'''
    lines = [f'ROOT  {result.root}', f'TOTAL {format_bytes(result.total_bytes)}']
    if result.entries:
        width = max(len(format_bytes(entry.size)) for entry in result.entries)
        size_header = 'SIZE'
        lines.append(f'{size_header:<{width}}  TYPE  NAME')
        for entry in result.entries:
            kind = 'dir' if entry.is_dir else 'file'
            lines.append(f'{format_bytes(entry.size):<{width}}  {kind:<4}  {entry.name}')
    else:
        lines.append('No entries matched the filters.')
    if result.errors:
        lines.append(f'Warnings: {len(result.errors)} path(s) could not be fully read.')
    return chr(10).join(lines)


def to_json(result: ScanResult) -> str:
    '''Serialize a scan result as indented JSON.'''
    payload = {
        'root': result.root,
        'total_bytes': result.total_bytes,
        'scanned_entries': result.scanned_entries,
        'skipped_entries': result.skipped_entries,
        'entries': [
            {'name': entry.name, 'path': entry.path, 'size': entry.size, 'is_dir': entry.is_dir}
            for entry in result.entries
        ],
        'errors': list(result.errors),
    }
    return json.dumps(payload, indent=2, sort_keys=False)
