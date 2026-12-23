"""Independent regression checks executed in the fixture container."""

import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, "/source")

from app.rules import InvalidParcel, quote_parcel


class TariffTests(unittest.TestCase):
    def test_exact_and_fractional_weights(self):
        for weight, price in ((1, 625), (999, 625), (1000, 625), (1001, 750)):
            with self.subTest(weight=weight):
                self.assertEqual(quote_parcel(weight, "local"), price)

    def test_validation(self):
        for weight, zone in ((0, "local"), (-1, "local"), (1000, "invalid")):
            with self.subTest(weight=weight, zone=zone), self.assertRaises(InvalidParcel):
                quote_parcel(weight, zone)


if __name__ == "__main__":
    unittest.main(verbosity=2)
