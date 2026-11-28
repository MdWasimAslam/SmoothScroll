import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from smoother import ScrollAxis


class TestScrollAxis(unittest.TestCase):
    def _drain(self, axis: ScrollAxis, dt: float = 1 / 120, smoothness: float = 0.065) -> list[int]:
        emitted = []
        for _ in range(500):
            if axis.is_idle():
                break
            val = axis.step(dt, smoothness)
            if val != 0:
                emitted.append(val)
        return emitted

    def test_single_notch_exact_conservation(self) -> None:
        axis = ScrollAxis()
        axis.add(120)
        emitted = self._drain(axis)
        self.assertTrue(axis.is_idle())
        self.assertGreater(len(emitted), 3)
        self.assertEqual(sum(emitted), 120)

    def test_negative_notch_exact_conservation(self) -> None:
        axis = ScrollAxis()
        axis.add(-240)
        emitted = self._drain(axis)
        self.assertTrue(axis.is_idle())
        self.assertEqual(sum(emitted), -240)

    def test_direction_reversal_conservation(self) -> None:
        axis = ScrollAxis()
        axis.add(120)
        part1 = [axis.step(1 / 120, 0.065) for _ in range(4)]
        axis.add(-120)
        part2 = self._drain(axis)
        self.assertTrue(axis.is_idle())
        self.assertEqual(sum(part1) + sum(part2), 0)

    def test_subpixel_remainder_not_lost(self) -> None:
        axis = ScrollAxis()
        axis.add(1)
        emitted = self._drain(axis)
        self.assertTrue(axis.is_idle())
        self.assertEqual(sum(emitted), 1)


if __name__ == "__main__":
    unittest.main()
