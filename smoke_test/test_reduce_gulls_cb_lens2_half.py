"""Lens-2 close-approach half weight for the two new reducers.

Does not run a gulls simulation. Toy catalogs and in-memory frames only.
The 1/2 gate, the unchanged norm, and survival of secondary draws are covered.
"""
import importlib.util
import math
import os
import tempfile
import unittest

import numpy as np
import pandas as pd


REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


def load_script(name):
    script = os.path.join(REPO_ROOT, 'scripts', name)
    spec = importlib.util.spec_from_file_location(name.replace('.py', ''), script)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _row(**overrides):
    """One event. Defaults are a heavier companion on a track through lens 1.

    cb_qb = 3 and cb_sb = 1 give s = 2 in the drawn star's Einstein radius.
    cb_alpha = 0 and u0lens1 = 0 then give distance 0. The outfile column
    alpha is 90, which would not halve if it were used as psi.
    """
    row = {
        'Field': 1,
        'raw_weight': 1.0,
        'weight': 1.0,
        'Lens_ID': 10,
        'Lens_primary_ID': 10,
        'cb_sb': 1.0,
        'cb_qb': 3.0,
        'cb_alpha': 0.0,
        'u0lens1': 0.0,
        'u0max': 1.0,
        'alpha': 90.0,
        'ObsGroup_0_chi2_bin': 100.0,
        'ObsGroup_0_chi2_pl': 0.0,
        'ObsGroup_0_flatchi2_bin': 1.0,
        'ObsGroup_0_flatchi2_pl': 0.0,
    }
    row.update(overrides)
    return row


def gate_frame():
    """Rows that pin the 1/2 gate, the boundary, and the psi branches.

    Weights are the raw weights. Distances below use s = cb_sb*sqrt(1+cb_qb)
    and distance = abs(s*sin(psi) - u0lens1), with psi in degrees.
    """
    return pd.DataFrame([
        # distance 0 < 1. Heavier, psi = cb_alpha = 0. Half.
        _row(raw_weight=4.0, weight=4.0, Lens_ID=10, Lens_primary_ID=10),
        # distance = abs(0 - 1) = 1, not strictly inside u0max. No half.
        _row(raw_weight=6.0, weight=6.0, Lens_ID=11, Lens_primary_ID=11,
             u0lens1=1.0),
        # Heavier, psi = 90, s = 2, distance = abs(2 - 1.5) = 0.5. Half.
        _row(raw_weight=2.0, weight=2.0, Lens_ID=12, Lens_primary_ID=12,
             cb_alpha=90.0, u0lens1=1.5),
        # Lighter (qb < 1). psi = 270, s = 2, distance = abs(-2 - 1.5) = 3.5.
        _row(raw_weight=8.0, weight=8.0, Lens_ID=13, Lens_primary_ID=13,
             cb_qb=0.0, cb_sb=2.0, cb_alpha=90.0, u0lens1=1.5),
        # Equal mass, drawn catalog primary. psi = cb_alpha + 180 = 270.
        # distance 3.5. No half.
        _row(raw_weight=5.0, weight=5.0, Lens_ID=14, Lens_primary_ID=14,
             cb_qb=1.0, cb_sb=math.sqrt(2.0), cb_alpha=90.0, u0lens1=1.5),
        # Equal mass, drawn companion. psi = cb_alpha = 90. distance 0.5. Half.
        _row(raw_weight=7.0, weight=7.0, Lens_ID=15, Lens_primary_ID=14,
             cb_qb=1.0, cb_sb=math.sqrt(2.0), cb_alpha=90.0, u0lens1=1.5),
        # Single: non-finite cb columns. No half, and the raw weight stays.
        _row(raw_weight=3.0, weight=3.0, Lens_ID=16, Lens_primary_ID=16,
             cb_sb=np.nan, cb_qb=np.nan, cb_alpha=np.nan, u0lens1=0.0),
        # Finite separation but non-finite cb_alpha. No half.
        _row(raw_weight=9.0, weight=9.0, Lens_ID=17, Lens_primary_ID=17,
             cb_alpha=np.nan),
        # Same close geometry as the first row. alpha = 90 must not cancel it.
        _row(raw_weight=1.0, weight=1.0, Lens_ID=18, Lens_primary_ID=18,
             alpha=90.0),
    ])


# Index in gate_frame of the only secondary draw.
SECONDARY = 5
EXPECTED_DISTANCE = [0.0, 1.0, 0.5, 3.5, 3.5, 0.5, np.nan, np.nan, 0.0]
EXPECTED_FACTOR = [0.5, 1.0, 0.5, 1.0, 1.0, 0.5, 1.0, 1.0, 0.5]


def rates_for(nevents):
    return pd.DataFrame(
        {'nevents_per_tile': [float(nevents)]},
        index=pd.Index([1], name='ID_src'),
    )


class TestLens2HalfWeight(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.all_draws = load_script('reduce_gulls_cb_lens2_half.py')
        cls.primary_norm = load_script('reduce_gulls_cb_primary_norm_lens2_half.py')

    def test_distance_and_half_gate(self):
        data = gate_frame()
        for mod in (self.all_draws, self.primary_norm):
            distance = mod.lens2_approach_distance(data)
            factor = mod.lens2_weight_factor(data)
            self.assertEqual(len(distance), len(EXPECTED_DISTANCE))
            for i, (got, expected) in enumerate(zip(distance, EXPECTED_DISTANCE)):
                if expected != expected:
                    self.assertTrue(np.isnan(got), msg='row %d' % i)
                else:
                    self.assertAlmostEqual(float(got), expected, places=12, msg='row %d' % i)
            self.assertEqual(list(factor), EXPECTED_FACTOR)
            # The outfile alpha column is not the binary-axis angle.
            self.assertTrue((data['alpha'] == 90.0).all())

    def test_lighter_mass_ratio_adds_180(self):
        """qb = 1/3 is lighter, so psi = cb_alpha + 180 and this track is outside.

        s = sqrt(3) * sqrt(1 + 1/3) = 2. psi = 270, sin(psi) = -1.
        distance = abs(-2 - 1.5) = 3.5, which is not < u0max. The heavier
        branch on this same cb_alpha would be distance 0.5 and would halve.
        """
        data = pd.DataFrame([_row(
            cb_qb=1.0 / 3.0,
            cb_sb=math.sqrt(3.0),
            cb_alpha=90.0,
            u0lens1=1.5,
            u0max=1.0,
        )])
        for mod in (self.all_draws, self.primary_norm):
            distance = float(mod.lens2_approach_distance(data)[0])
            self.assertAlmostEqual(distance, 3.5, places=12)
            self.assertEqual(float(mod.lens2_weight_factor(data)[0]), 1.0)

    def test_all_draw_norm_is_the_raw_sum(self):
        data = gate_frame()
        raw = data['raw_weight'].tolist()
        rates = rates_for(sum(raw))
        rates = self.all_draws.accumulate_norms([data], rates)
        self.assertAlmostEqual(float(rates.loc[1, 'norm']), sum(raw))
        prepared, rates = self.all_draws.prepare_frames([data], rates, False, 432.0)
        out = prepared[0]
        self.assertEqual(out['raw_weight'].tolist(), raw)
        scale = float(rates.loc[1, 'nevents_per_tile']) / float(rates.loc[1, 'norm'])
        for i, factor in enumerate(EXPECTED_FACTOR):
            self.assertAlmostEqual(
                float(out.loc[i, 'norm_weight']), raw[i] / sum(raw),
            )
            self.assertAlmostEqual(
                float(out.loc[i, 'final_weight']), scale * raw[i] * factor,
            )
        # Halving changes the rate sum and does not change the norm.
        self.assertAlmostEqual(float(rates.loc[1, 'norm']), 45.0)
        self.assertAlmostEqual(float(rates.loc[1, 'final_rate']), 38.0)
        self.assertNotAlmostEqual(float(rates.loc[1, 'final_rate']), 45.0)

    def test_primary_norm_keeps_secondaries(self):
        data = gate_frame()
        raw = data['raw_weight'].to_numpy(dtype=float)
        primary = data['Lens_ID'].to_numpy() == data['Lens_primary_ID'].to_numpy()
        primary_sum = float(raw[primary].sum())
        self.assertEqual(primary_sum, 38.0)
        self.assertFalse(bool(primary[SECONDARY]))

        rates = rates_for(primary_sum)
        rates = self.primary_norm.accumulate_norms([data], rates)
        self.assertAlmostEqual(float(rates.loc[1, 'norm']), primary_sum)
        self.assertEqual(data['raw_weight'].tolist(), raw.tolist())

        prepared, rates = self.primary_norm.prepare_frames([data], rates, False, 432.0)
        out = prepared[0]
        self.assertEqual(out['raw_weight'].tolist(), raw.tolist())
        self.assertEqual(out['weight'].tolist(), raw.tolist())
        self.assertEqual(float(out.loc[SECONDARY, 'Lens_ID']), 15.0)
        self.assertAlmostEqual(float(out.loc[SECONDARY, 'norm_weight']), 7.0 / 38.0)
        self.assertAlmostEqual(float(out.loc[SECONDARY, 'final_weight']), 3.5)
        self.assertAlmostEqual(float(rates.loc[1, 'norm']), 38.0)
        # 38 includes the secondary's halved final_weight of 3.5.
        self.assertAlmostEqual(float(rates.loc[1, 'final_rate']), 38.0)

        detrates = rates.copy()
        detrates['stable_final_weight_sum'] = 0.0
        detrates['stable_norm_weight_sum'] = 0.0
        detrates['ObsGroup_Roman_final_rate'] = 0.0
        detrates['ObsGroup_Roman_final_rate_err2'] = 0.0
        with tempfile.TemporaryDirectory() as tmp:
            with pd.HDFStore(os.path.join(tmp, 'out.h5'), 'w') as outstore, \
                    pd.HDFStore(os.path.join(tmp, 'det.h5'), 'w') as detstore, \
                    pd.HDFStore(os.path.join(tmp, 'stable.h5'), 'w') as stablestore:
                self.primary_norm.write_products(
                    [out], outstore, detstore, stablestore, detrates,
                    ['Roman'], 50.0, ['Field', 'Lens_ID', 'final_weight'], True,
                )
                stored_out = outstore.select('out')
                stored_det = detstore.select('Roman')
                stored_stable = stablestore.select('stable')
        for stored in (stored_out, stored_det, stored_stable):
            self.assertIn(15, [int(value) for value in stored['Lens_ID']])
            self.assertEqual(len(stored), len(out))
        self.assertAlmostEqual(float(detrates.loc[1, 'ObsGroup_Roman_final_rate']), 38.0)
        self.assertAlmostEqual(float(detrates.loc[1, 'stable_final_weight_sum']), 38.0)
        self.assertAlmostEqual(
            float(detrates.loc[1, 'stable_norm_weight_sum']), 45.0 / 38.0,
        )

    def test_only_secondaries_keep_raw_weight_when_norm_is_zero(self):
        data = pd.DataFrame([_row(
            Field=2, raw_weight=5.0, weight=5.0, Lens_ID=8, Lens_primary_ID=3,
        )])
        rates = pd.DataFrame(
            {'nevents_per_tile': [10.0]},
            index=pd.Index([2], name='ID_src'),
        )
        rates = self.primary_norm.accumulate_norms([data], rates)
        self.assertEqual(float(rates.loc[2, 'norm']), 0.0)
        prepared, rates = self.primary_norm.prepare_frames([data], rates, False, 432.0)
        out = prepared[0]
        self.assertEqual(float(out.loc[0, 'raw_weight']), 5.0)
        self.assertEqual(float(out.loc[0, 'weight']), 5.0)
        self.assertEqual(float(out.loc[0, 'final_weight']), 0.0)
        self.assertEqual(float(out.loc[0, 'norm_weight']), 0.0)
        self.assertEqual(float(self.primary_norm.lens2_weight_factor(data)[0]), 0.5)
        self.assertEqual(float(rates.loc[2, 'final_rate']), 0.0)

    def test_bad_weights_keep_a_secondary_and_still_halve(self):
        rows = [
            _row(raw_weight=4.0, weight=99.0, Lens_ID=10, Lens_primary_ID=10,
                 cb_alpha=90.0, u0lens1=0.0, u0max=1.0),
            _row(raw_weight=4.0, weight=99.0, Lens_ID=30, Lens_primary_ID=10,
                 cb_alpha=0.0, u0lens1=0.0, u0max=1.0),
        ]
        for row in rows:
            row['Planet_q'] = 1.0
            row['tE_ref'] = 1.0
            row['tE_helio'] = 1.0
        data = pd.DataFrame(rows)
        rates = rates_for(4.0)
        rates = self.primary_norm.accumulate_norms([data], rates)
        self.assertAlmostEqual(float(rates.loc[1, 'norm']), 4.0)
        prepared, rates = self.primary_norm.prepare_frames([data], rates, True, 365.25)
        out = prepared[0]
        # Far primary: weight rebuilt as 4, no half. Close secondary: 4, then 1/2.
        self.assertAlmostEqual(float(out.loc[0, 'weight']), 4.0)
        self.assertAlmostEqual(float(out.loc[1, 'weight']), 4.0)
        self.assertAlmostEqual(float(out.loc[0, 'final_weight']), 4.0)
        self.assertAlmostEqual(float(out.loc[1, 'final_weight']), 2.0)
        self.assertAlmostEqual(float(out.loc[1, 'norm_weight']), 1.0)
        self.assertAlmostEqual(float(rates.loc[1, 'final_rate']), 6.0)

    def test_analysis_products_use_new_suffixes(self):
        expected = {
            self.all_draws: 'cb_full_1.0.lens2_half',
            self.primary_norm: 'cb_full_1.0.primary_norm_lens2_half',
        }
        for mod, stem in expected.items():
            with tempfile.TemporaryDirectory() as tmp:
                run_dir = os.path.join(tmp, 'cb_full_1.0')
                os.makedirs(run_dir)
                outroot, outfiledir = mod.output_directories(
                    {'RUN_NAME': 'cb_full_1.0', 'FINAL_DIR': tmp},
                    False,
                )
            self.assertEqual(outfiledir, os.path.abspath(run_dir))
            self.assertEqual(
                outroot,
                os.path.join(os.path.abspath(run_dir), 'analysis', stem),
            )
            names = [
                os.path.basename(outroot + ending)
                for ending in ('.out.hdf5', '.det.hdf5', '.stable.hdf5', '.det.rates')
            ]
            self.assertEqual(names, [
                stem + '.out.hdf5',
                stem + '.det.hdf5',
                stem + '.stable.hdf5',
                stem + '.det.rates',
            ])
            for name in names:
                self.assertNotEqual(name, 'cb_full_1.0.out.hdf5')
                self.assertNotEqual(name, 'cb_full_1.0.primary_lens.out.hdf5')
                self.assertFalse(name.startswith('cb_full_1.0.primary_lens.'))

    def test_rates_file_is_named_not_hardcoded(self):
        import io
        from contextlib import redirect_stdout

        cases = (
            (self.all_draws, 'rates/binary_src_gulls_surot2d_H2024_V2.rates', False),
            (self.primary_norm,
             'rates/binary_src_gulls_surot2d_H2024_V2.primary_lens.rates', False),
            (self.all_draws, 'rates/other.rates', True),
        )
        for mod, named, warn in cases:
            buf = io.StringIO()
            with redirect_stdout(buf):
                mod.report_expected_rates_file({'RATES_FILE': named})
            text = buf.getvalue()
            self.assertIn(mod.EXPECTED_RATES_BASENAME, text)
            self.assertIn(named, text)
            self.assertIn('No absolute path is hardcoded', text)
            self.assertNotIn('/users/', text)
            if warn:
                self.assertIn('Warning:', text)
            else:
                self.assertNotIn('Warning:', text)


if __name__ == '__main__':
    unittest.main()
