import unittest
from decimal import Decimal
from logic.azure_openai_logic import count_digit, rate_str_display  # 替換成你的模組名稱


class TestRateStrDisplay(unittest.TestCase):

    def test_count_digit(self):
        self.assertEqual(count_digit("0.1"), 1)
        self.assertEqual(count_digit("0.005"), 3)
        self.assertEqual(count_digit("0.005484"), 3)
        self.assertEqual(count_digit("0.00000068"), 7)
        self.assertEqual(count_digit("0"), 0)
        self.assertEqual(count_digit("1.23"), 1)

    def test_rate_str_display(self):
        data = [
            "0.1",
            "0.005",
            "0.005484",
            "0.00000068",
            "0",
            "0.0200008895",
        ]
        expected = ["10%", "0.5%", "0.5484%", "0.00007%", "0%", "2.00009%"]
        self.assertEqual(rate_str_display(data), expected)

    def test_zero_and_one(self):
        self.assertEqual(rate_str_display([0, 1]), ["0%", "100%"])

    def test_rounding_behavior(self):
        data = ["0.1234"]
        result = rate_str_display(data)
        self.assertEqual(result, ["12%"])  # 1st non-zero digit is at 1st decimal place


if __name__ == "__main__":
    unittest.main()
