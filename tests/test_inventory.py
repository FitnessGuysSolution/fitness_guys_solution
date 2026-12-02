"""Exercise the inventory rules used by the simulator."""

import unittest

from scooter_rebalance.inventory import apply_stop


class ApplyStopTests(unittest.TestCase):
    def test_drop_precedes_pickup(self):
        self.assertEqual(apply_stop(0, 10, pickup=4, drop=4, capacity=10), (0, 10))
        self.assertEqual(apply_stop(2, 5, pickup=4, drop=3, capacity=10), (1, 6))

    def test_rejects_invalid_transfers(self):
        for stock, load, pickup, drop, capacity, error in (
            (1, 0, 2, 0, 10, "stock"),
            (3, 0, 0, 1, 10, "load"),
            (3, 9, 2, 0, 10, "capacity"),
            (3, 11, 0, 2, 10, "capacity"),
            (3, 0, 0, 0, 0, "capacity"),
            (True, 0, 0, 0, 10, "stock"),
            (3, -1, 0, 0, 10, "load"),
            (3, 0, 1.0, 0, 10, "pickup"),
            (3, 0, 0, -1, 10, "drop"),
        ):
            with self.subTest(error=error, values=(stock, load, pickup, drop, capacity)):
                with self.assertRaisesRegex(ValueError, error):
                    apply_stop(stock, load, pickup=pickup, drop=drop, capacity=capacity)
