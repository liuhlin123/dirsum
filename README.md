# dirsum

A tiny command-line tool that tells you what is inside a directory: how many files you have, how much space each file type takes, and which files are the biggest.

Built as a small, well-tested Python project — useful on its own and easy to extend.

## Features

- Recursively counts files and folders
- Groups files by extension with sizes and percentages
- Lists the largest files
- Detects duplicate files by content (SHA-256) and reports reclaimable space
- Glob-style exclusion patterns (`--exclude '*.log'`)
- Minimum size filter (`--min-size`)
- Plain-text, JSON (`--json`) or CSV (`--csv`) output
- Save any report to a file with `--output FILE` (Excel-friendly UTF-8 BOM for CSV)
- Graceful handling of unreadable paths

## Installation

```bash
git clone https://github.com/liuhlin123/dirsum.git
cd dirsum
python -m pip install -e ".[dev]"
```

Requires Python 3.10 or newer. No runtime dependencies.

## Usage

```bash
# Scan the current directory
dirsum

# Scan a specific folder, showing the 10 largest files
dirsum ~/Downloads --top 10

# Skip caches and log files
dirsum . --exclude '*.log' --exclude '__pycache__'

# Ignore small files and emit JSON
dirsum . --min-size 1048576 --json

# Find duplicate files and show how much space you could reclaim
dirsum ~/Downloads --duplicates

# Export every file as a CSV row, including duplicate markers
dirsum ~/Downloads --duplicates --csv --output report.csv
```

Duplicate detection first groups files by size, then hashes only files of
equal size with SHA-256, so it stays fast on large directories. Each group is
sorted by the space it could reclaim, largest first.

CSV output has one row per file with `path`, `extension`, `size_bytes` and
`size_human`. With `--duplicates` it also includes `sha256` and
`duplicate_group` columns. Files written via `--output` use a UTF-8 BOM so
Chinese and other non-ASCII paths display correctly in Excel.

Example output:

```
Directory : /home/me/Downloads
Files     : 1,284
Folders   : 37
Total size: 842.3 MB

By extension (largest first):
  .zip   42 files    512.0 MB  60.8%
  .pdf  118 files    198.4 MB  23.6%
  .py   311 files     22.1 MB   2.6%
```

You can also run it without installing:

```bash
python -m dirsum .
```

## Development

```bash
python -m pip install -e ".[dev]"
pytest
```

The test suite covers the scanner, formatters and CLI. CI runs the tests on every push via GitHub Actions.

## License

MIT — see [LICENSE](LICENSE).
