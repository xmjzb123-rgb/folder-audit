# Folder Audit

A small, dependency-free command-line tool for finding large files, exact duplicates, and files that have not changed recently. It only reads the folder you scan and writes a JSON report; it never deletes or modifies scanned files.

## Requirements

Python 3.9 or later. No third-party packages.

## Usage

```bash
python folder_audit.py /path/to/folder
```

By default, it lists the 20 largest files, groups exact duplicates by SHA-256, lists files older than 365 days, and writes `folder-audit-report.json` in the current directory.

```bash
python folder_audit.py ~/Downloads --top 50 --older-than 180 --output downloads-report.json
```

The JSON report includes the scanned root, scan time, file count, total size, largest files, duplicate groups, old files, and any unreadable entries. Symbolic links are skipped so a scan does not follow paths outside the selected tree.

## Notes

- Duplicate detection reads file contents only when at least two files have the same size.
- Large folders can take a while because duplicate candidates are hashed in full.
- The report may contain local file paths. Review it before sharing publicly.

## License

MIT. See [LICENSE](LICENSE).
