from pathlib import Path
import tempfile
import unittest

import numpy as np
import pandas as pd

from src.chia_du_lieu import chronological_split, load_split, write_splits


class SplitTests(unittest.TestCase):
    def prices(self):
        return pd.DataFrame({
            'timestamp': pd.date_range('2019-01-01', periods=20*48, freq='30min', tz='UTC'),
            'price_p_per_kwh': np.arange(20*48, dtype=float) - 10,
            'region_name': 'London',
        })

    def test_complete_ordered_disjoint_days_preserve_all_rows(self):
        original = self.prices()
        parts = chronological_split(original.sample(frac=1, random_state=42))
        self.assertEqual([len(p)//48 for p in parts.values()], [14, 3, 3])
        pd.testing.assert_frame_equal(pd.concat(parts.values(), ignore_index=True), original)
        previous = None
        seen_days = set()
        for part in parts.values():
            self.assertTrue(part.timestamp.is_monotonic_increasing)
            if previous is not None:
                self.assertLess(previous, part.timestamp.min())
            previous = part.timestamp.max()
            days = set(part.timestamp.dt.date)
            self.assertFalse(days & seen_days)
            seen_days.update(days)
        self.assertEqual(parts['train'].price_p_per_kwh.iloc[0], -10)

    def test_bad_data_and_ratios_rejected(self):
        for train, validation in [(0, .15), (.9, .2), (np.nan, .15)]:
            with self.subTest(ratios=(train, validation)), self.assertRaises(ValueError):
                chronological_split(self.prices(), train, validation)
        for kind in ('duplicate', 'missing_time', 'infinite_price', 'short'):
            frame = self.prices()
            if kind == 'duplicate':
                frame.loc[1, 'timestamp'] = frame.loc[0, 'timestamp']
            elif kind == 'missing_time':
                frame.loc[0, 'timestamp'] = pd.NaT
            elif kind == 'infinite_price':
                frame.loc[0, 'price_p_per_kwh'] = np.inf
            else:
                frame = frame.iloc[:48]
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                chronological_split(frame)

    def test_exports_reproducible_and_reference_uses_train_only(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source, output = root / 'source.csv', root / 'splits'
            self.prices().to_csv(source, index=False)
            before = source.read_bytes()
            first = write_splits(source, output)
            second = write_splits(source, output)
            self.assertEqual(first, second)
            self.assertEqual(source.read_bytes(), before)
            train, ref = load_split('train', output)
            for name in ('validation', 'test'):
                frame, other_ref = load_split(name, output)
                self.assertEqual(other_ref, train.price_p_per_kwh.median())
                self.assertEqual(ref, other_ref)
                self.assertNotEqual(ref, frame.price_p_per_kwh.median())
            with (output / 'test.csv').open('a') as handle:
                handle.write('\n')
            with self.assertRaisesRegex(ValueError, 'Checksum mismatch'):
                load_split('test', output)
            with self.assertRaises(ValueError):
                load_split('all', output)


if __name__ == '__main__':
    unittest.main()
