# diskrep-cli

`diskrep` reports apparent disk usage for the immediate children of a directory. It answers questions like which top-level directory under /var is using the most space, without pulling in a dependency tree.

## Quick start

```sh
python -m diskrep /var --top 15 --min-mb 100
```

Sample output:

```text
ROOT  /var
TOTAL 42.7 GB
SIZE     TYPE  NAME
18.2 GB  dir   lib
9.4 GB   dir   log
3.1 GB   dir   cache
```

For machine-readable output:

```sh
python -m diskrep /srv --top 5 --json
```

## How it works

`diskrep` walks each immediate child of the root once, accumulating apparent file sizes with `os.scandir`. Symlinks are skipped, not followed, so a link farm cannot trap the scan in a loop. The root itself is not included in the totals.

Sizes are apparent bytes (`st_size`), not allocated blocks. That makes results portable across filesystems but different from `du` on sparse files.

## Options

| Flag | Default | Purpose |
| --- | --- | --- |
| `PATH` | `.` | Directory to inspect |
| `--top N` | `15` | Keep the N largest entries |
| `--min-mb MB` | `0` | Hide entries below this size |
| `--json` | off | Emit JSON instead of a table |
| `--no-files` | off | Ignore top-level files |
| `--exclude NAME` | none | Skip a top-level name; repeatable |

Exit codes: `0` success, `2` invalid arguments or unreadable root.

## Output format

The table prints one row per kept entry. JSON output contains the same entries plus totals and scan counters:

```json
{
  "root": "/var",
  "total_bytes": 45812920320,
  "entries": [
    {"name": "lib", "size": 19542101248, "is_dir": true}
  ],
  "errors": []
}
```

## Development

```sh
python -m unittest discover -s tests -v
```

The package uses only the Python standard library and requires Python 3.10 or newer. Source lives under `src/diskrep`; tests live under `tests`.

## Limitations

Directory sizes are summed from file sizes and can be affected by hard links. Permission errors are collected in JSON output; the table prints a short warning to stderr. The tool reports apparent size, not disk blocks.

## License

MIT. See `LICENSE`.
