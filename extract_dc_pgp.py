import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / 'lds-scriptures.txt'
OUT = ROOT / 'dc_pgp_from_lds.txt'

INCLUDE_PREFIXES = {
    'Doctrine and Covenants',
    'Moses',
    'Abraham',
    'Joseph Smith--History',
    'Joseph Smith--Matthew',
    'Articles of Faith',
}

VERSE_RE = re.compile(r'^([A-Za-z0-9 &\-]+?)\s+(\d+):(\d+)\s+')


def should_keep(line: str) -> bool:
    m = VERSE_RE.match(line)
    if not m:
        return False
    prefix = m.group(1).strip()
    return prefix in INCLUDE_PREFIXES


def main() -> None:
    lines = SRC.read_text(encoding='utf-8', errors='ignore').splitlines()
    kept = [line for line in lines if should_keep(line)]
    OUT.write_text('\n'.join(kept) + '\n', encoding='utf-8')

    counts = {name: 0 for name in sorted(INCLUDE_PREFIXES)}
    for line in kept:
        m = VERSE_RE.match(line)
        if m:
            counts[m.group(1).strip()] += 1

    print(f'Source lines: {len(lines)}')
    print(f'Kept lines: {len(kept)}')
    print(f'Wrote: {OUT}')
    for name, count in counts.items():
        print(f'{name}: {count}')


if __name__ == '__main__':
    main()
