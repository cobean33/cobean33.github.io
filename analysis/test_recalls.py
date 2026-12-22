"""Run with: python analysis/test_recalls.py"""
import unittest

import recalls


class Checks(unittest.TestCase):
    def test_survival_matches_published_example(self):
        # Freireich et al. 1963, 6-MP group: a standard textbook dataset with known answers.
        done = [6, 6, 6, 7, 10, 13, 16, 22, 23]
        censored = [6, 9, 10, 11, 17, 19, 20, 25, 32, 32, 34, 35]
        steps = dict(recalls.survival([(d, True) for d in done] + [(d, False) for d in censored]))
        for day, share in {6: 0.857, 7: 0.807, 10: 0.753, 13: 0.690, 16: 0.627, 22: 0.538, 23: 0.448}.items():
            self.assertAlmostEqual(steps[day], share, places=3)
        self.assertEqual(recalls.median(list(steps.items())), 23)

    def test_wilson_reference_value(self):
        low, high = recalls.wilson(10, 100)
        self.assertAlmostEqual(low, 0.0552, places=4)
        self.assertAlmostEqual(high, 0.1744, places=4)

    def test_home_use_devices_are_excluded(self):
        self.assertTrue(recalls.NOT_LABORATORY.search("Alternate Controller Enabled Insulin Infusion Pump"))
        for device in ("Glucose Oxidase, Glucose", "Radioimmunoassay, Immunoreactive Insulin"):
            self.assertFalse(recalls.NOT_LABORATORY.search(device))

    def test_every_event_is_counted_once(self):
        rows, _ = recalls.load()
        self.assertEqual(len(rows), len({row["event"] for row in rows}))
        self.assertEqual(sum(recalls.analyze(rows, recalls.END)["quarters"].values()), len(rows))


if __name__ == "__main__":
    unittest.main()
