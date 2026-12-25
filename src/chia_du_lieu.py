"""Split archived tariffs chronologically, keeping UTC days together.

Run: python -m src.chia_du_lieu
"""
from pathlib import Path
import argparse
import hashlib
import json

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'data/processed/octopus_london_2019.csv'
OUTPUT = ROOT / 'data/splits'
PRICE = 'price_p_per_kwh'
SPLITS = ('train', 'validation', 'test')


def chronological_split(frame, train_ratio=.70, validation_ratio=.15):
    """Sort by time and allocate whole UTC days; reject ambiguous inputs."""
    if not (np.isfinite([train_ratio, validation_ratio]).all()
            and 0 < train_ratio < 1 and 0 < validation_ratio < 1
            and train_ratio + validation_ratio < 1):
        raise ValueError('Ratios must be positive and leave a nonempty test fraction')
    df = frame.copy()
    df['timestamp'] = pd.to_datetime(df['timestamp'], utc=True, errors='raise')
    prices = pd.to_numeric(df[PRICE], errors='raise')
    if df.timestamp.isna().any() or not np.isfinite(prices).all():
        raise ValueError('Timestamps and prices must be valid and finite')
    if df.timestamp.duplicated().any():
        raise ValueError('Duplicate timestamps must be resolved before splitting')
    df = df.sort_values('timestamp').reset_index(drop=True)
    day = df.timestamp.dt.floor('D')
    days = day.drop_duplicates().reset_index(drop=True)
    train_end = int(len(days) * train_ratio)
    validation_end = int(len(days) * (train_ratio + validation_ratio))
    if not 0 < train_end < validation_end < len(days):
        raise ValueError('Too few UTC days for three nonempty partitions')
    masks = (day < days.iloc[train_end],
             (day >= days.iloc[train_end]) & (day < days.iloc[validation_end]),
             day >= days.iloc[validation_end])
    return {name: df.loc[mask].reset_index(drop=True)
            for name, mask in zip(SPLITS, masks)}


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_splits(source=SOURCE, output=OUTPUT, train_ratio=.70, validation_ratio=.15):
    source, output = Path(source), Path(output)
    # Validate everything before writing any files.
    parts = chronological_split(pd.read_csv(source), train_ratio, validation_ratio)
    if source.resolve() in {(output / f'{name}.csv').resolve() for name in SPLITS}:
        raise ValueError('Output must not overwrite the source')
    output.mkdir(parents=True, exist_ok=True)
    total = sum(len(part) for part in parts.values())
    records = {}
    for name, part in parts.items():
        path = output / f'{name}.csv'
        part.to_csv(path, index=False)
        records[name] = dict(file=path.name, rows=len(part),
                             days=int(part.timestamp.dt.floor('D').nunique()),
                             row_fraction=len(part) / total,
                             start=part.timestamp.iloc[0].isoformat(),
                             end=part.timestamp.iloc[-1].isoformat(), sha256=sha256(path))
    manifest = dict(version=1, source=str(source.resolve()), source_sha256=sha256(source),
                    strategy='chronological_whole_UTC_days', timezone='UTC',
                    requested_ratios=dict(train=train_ratio, validation=validation_ratio,
                                          test=1-train_ratio-validation_ratio),
                    rounding='floor cumulative day boundaries; remainder goes to test',
                    total_rows=total, total_days=sum(r['days'] for r in records.values()),
                    price_ref_train=float(parts['train'][PRICE].median()),
                    splits=records)
    (output / 'manifest.json').write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return manifest


def load_split(name, output=OUTPUT):
    """Load a verified partition and reference price computed from TRAIN only."""
    if name not in SPLITS:
        raise ValueError(f'Unknown split: {name}. Expected {SPLITS}')
    output = Path(output)
    manifest = json.loads((output / 'manifest.json').read_text(encoding='utf-8'))
    # Verify training data too: its reference is shared by every partition.
    for key in dict.fromkeys(('train', name)):
        record = manifest['splits'][key]
        if record['file'] != f'{key}.csv':
            raise ValueError('Unexpected split filename in manifest')
        if sha256(output / record['file']) != record['sha256']:
            raise ValueError(f'Checksum mismatch for {key}; regenerate the splits')
    train = pd.read_csv(output / 'train.csv')
    price_ref = float(train[PRICE].median())
    if price_ref != manifest['price_ref_train']:
        raise ValueError('Training reference does not match the manifest')
    frame = train if name == 'train' else pd.read_csv(output / f'{name}.csv')
    frame.timestamp = pd.to_datetime(frame.timestamp, utc=True)
    return frame, price_ref


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=SOURCE)
    parser.add_argument('--output', type=Path, default=OUTPUT)
    parser.add_argument('--train-ratio', type=float, default=.70)
    parser.add_argument('--validation-ratio', type=float, default=.15)
    args = parser.parse_args()
    manifest = write_splits(args.source, args.output, args.train_ratio, args.validation_ratio)
    for name, record in manifest['splits'].items():
        print(f"{name}: {record['rows']} rows, {record['days']} days, "
              f"{record['start']} -> {record['end']}")
    print(f"Saved to {args.output}")


if __name__ == '__main__':
    main()
