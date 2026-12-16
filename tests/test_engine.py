"""Basic checks of the radio engine. Run: py -m unittest discover tests"""
import unittest

import numpy as np

from pilotvoice.engine import BLOCK_SIZE, SAMPLE_RATE, RadioEngine


def voice(seconds, seed=1):
    """speech-like test signal: noise bursts shaped like syllables"""
    rng = np.random.default_rng(seed); n = int(seconds * SAMPLE_RATE); t = np.arange(n) / SAMPLE_RATE
    envelope = np.clip(np.sin(2 * np.pi * 3 * t), 0, None) ** 2
    return rng.standard_normal(n) * 0.05 * envelope


def run(engine, x):
    x = np.concatenate([x, np.zeros((-len(x)) % BLOCK_SIZE)])
    return np.concatenate([engine.process(x[i:i + BLOCK_SIZE]) for i in range(0, len(x), BLOCK_SIZE)])


class EngineTest(unittest.TestCase):
    def test_output_is_valid(self):
        for role in ("pilot", "atc"):
            e = RadioEngine(role, seed=3)
            e.key_down(); y = run(e, voice(2)); e.key_up(); y = np.concatenate([y, run(e, np.zeros(SAMPLE_RATE))])
            self.assertEqual(y.dtype, np.float32)
            self.assertTrue(np.all(np.isfinite(y)))
            self.assertLessEqual(np.max(np.abs(y)), 1.0)

    def test_silent_when_not_transmitting(self):
        for role in ("pilot", "atc"):
            e = RadioEngine(role, seed=3)
            y = run(e, np.zeros(SAMPLE_RATE))
            self.assertLess(np.max(np.abs(y)), 1e-6, role)

    def test_key_controls_carrier(self):
        e = RadioEngine("atc", seed=3)
        e.key_down(); run(e, voice(0.5)); self.assertTrue(e.transmitting)
        e.key_up(); run(e, np.zeros(SAMPLE_RATE // 2)); self.assertFalse(e.transmitting)

    def test_deterministic_with_seed(self):
        a, b = RadioEngine("pilot", seed=7), RadioEngine("pilot", seed=7)
        x = voice(1)
        for e in (a, b): e.key_down()
        self.assertTrue(np.array_equal(run(a, x), run(b, x)))

    def test_atc_release_clack_then_hard_cut(self):
        e = RadioEngine("atc", seed=3)
        e.key_down(); run(e, voice(1.0)); e.key_up()
        tail = run(e, np.zeros(SAMPLE_RATE // 2)); ms = SAMPLE_RATE // 1000
        clack = np.max(np.abs(tail[: 60 * ms]))
        self.assertGreater(clack, 0.3)                                 # the Peiker clack is clearly there
        self.assertLess(np.max(np.abs(tail[100 * ms:])), 1e-6)         # no noise burst by default

    def test_peiker_clack_can_be_turned_down(self):
        ms = SAMPLE_RATE // 1000; peaks = []
        for vol in (1.0, 0.0):
            e = RadioEngine("atc", seed=3); e.peiker_volume = vol
            e.key_down(); run(e, voice(1.0)); e.key_up()
            peaks.append(np.max(np.abs(run(e, np.zeros(SAMPLE_RATE // 2))[20 * ms: 60 * ms])))
        self.assertLess(peaks[1], peaks[0] * 0.3)                      # 0 = no clack, only the end of the voice

    def test_noise_burst_when_wanted(self):
        e = RadioEngine("atc", seed=3); e.set_squelch_volume(1.0)
        e.key_down(); run(e, voice(1.0)); e.key_up()
        tail = run(e, np.zeros(SAMPLE_RATE // 2)); ms = SAMPLE_RATE // 1000
        self.assertGreater(np.sqrt(np.mean(tail[70 * ms:130 * ms] ** 2)), 0.01)

    def test_settings_are_clamped(self):
        e = RadioEngine()
        e.set_tone("pilot", 99); self.assertEqual(e.pilot_tone, 4.0)
        e.set_atc_noise(-200); self.assertEqual(e.atc_noise_db, -70.0)


if __name__ == "__main__":
    unittest.main()
