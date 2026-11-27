"""Unit tests for linear algebra solver logic."""

from fractions import Fraction
import unittest

from solver import parse_cell, parse_equation, solve_linear_system


class SolverTests(unittest.TestCase):
    def test_parse_equation_variants(self):
        # Standard form
        self.assertEqual(
            parse_equation("2x + 3y - z = 5", 3),
            [Fraction(2), Fraction(3), Fraction(-1), Fraction(5)],
        )
        # Terms on both sides & constants on LHS
        self.assertEqual(
            parse_equation("2x - 5 = -3y + z", 3),
            [Fraction(2), Fraction(3), Fraction(-1), Fraction(5)],
        )
        # Fractions, decimals, and x/2 syntax
        self.assertEqual(
            parse_equation("x/2 + 0.5y - 3/4*z = 1.5", 3),
            [Fraction(1, 2), Fraction(1, 2), Fraction(-3, 4), Fraction(3, 2)],
        )

    def test_parse_equation_errors(self):
        for bad in ["", "2x + y", "2x = y = 3", "2x + = 1", "2q = 1", "x/0 = 1"]:
            with self.assertRaises(ValueError):
                parse_equation(bad, 3)

    def test_parse_cell(self):
        self.assertEqual(parse_cell(" -3/4 "), Fraction(-3, 4))
        self.assertEqual(parse_cell("0.25"), Fraction(1, 4))
        with self.assertRaises(ValueError):
            parse_cell("1/0")

    def test_unique_solution_ref_and_rref(self):
        rows = [
            parse_equation("2x + y - z = 8", 3),
            parse_equation("-3x - y + 2z = -11", 3),
            parse_equation("-2x + y + 2z = -3", 3),
        ]
        for rref in (False, True):
            steps, sol = solve_linear_system(rows, rref=rref)
            self.assertEqual(sol["status"], "unique")
            self.assertEqual(sol["values"], [Fraction(2), Fraction(3), Fraction(-1)])
            self.assertEqual(sol["rank_a"], 3)
            self.assertEqual(sol["rank_ab"], 3)
            self.assertTrue(sol["verified"])
            self.assertGreater(len(steps), 2)

    def test_inconsistent_system(self):
        rows = [
            parse_equation("x + y = 2", 2),
            parse_equation("2x + 2y = 5", 2),
        ]
        _, sol = solve_linear_system(rows, rref=True)
        self.assertEqual(sol["status"], "inconsistent")
        self.assertEqual(sol["rank_a"], 1)
        self.assertEqual(sol["rank_ab"], 2)

    def test_infinite_solutions_clean_parametric_in_ref_and_rref(self):
        rows = [
            parse_equation("x + y - z = 0", 3),
            parse_equation("2x + 2y - 2z = 0", 3),
            parse_equation("x - y + z = 2", 3),
        ]
        for rref in (False, True):
            _, sol = solve_linear_system(rows, rref=rref)
            self.assertEqual(sol["status"], "infinite")
            self.assertEqual(sol["free_vars"], ["z"])
            self.assertTrue(sol["verified"])
            # Ensure no ugly "0 +" formatting
            for line in sol["equations"]:
                self.assertNotIn("0 +", line)
                self.assertNotIn("0 -", line)
            self.assertIn("x = 1", sol["equations"])
            self.assertIn("y = -1 + z", sol["equations"])


if __name__ == "__main__":
    unittest.main()
