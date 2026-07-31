'''Command line interface for diskrep.'''
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .core import format_table, scan, to_json


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog='diskrep', description='Report disk usage by immediate child directory.')
    parser.add_argument('path', nargs='?', default='.', help='directory to inspect (default: .)')
    parser.add_argument('--top', type=int, default=15, help='number of entries to show (default: 15)')
    parser.add_argument('--min-mb', type=float, default=0.0, help='hide entries smaller than this many MiB')
    parser.add_argument('--json', action='store_true', dest='as_json', help='emit JSON instead of a table')
    parser.add_argument('--no-files', action='store_true', help='ignore top-level files')
    parser.add_argument('--exclude', action='append', default=[], metavar='NAME', help='skip a top-level name; repeatable')
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.top < 1:
        parser.error('--top must be at least 1')
    if args.min_mb < 0:
        parser.error('--min-mb must be non-negative')
    try:
        result = scan(
            Path(args.path),
            min_bytes=int(args.min_mb * 1024 * 1024),
            top=args.top,
            include_files=not args.no_files,
            exclude=args.exclude,
        )
    except FileNotFoundError:
        print(f'diskrep: path not found: {args.path}', file=sys.stderr)
        return 2
    except NotADirectoryError:
        print(f'diskrep: not a directory: {args.path}', file=sys.stderr)
        return 2
    except PermissionError:
        print(f'diskrep: permission denied: {args.path}', file=sys.stderr)
        return 2
    if args.as_json:
        print(to_json(result))
    else:
        print(format_table(result))
        if result.errors:
            print(f'diskrep: {len(result.errors)} warning(s); use --json for details', file=sys.stderr)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
