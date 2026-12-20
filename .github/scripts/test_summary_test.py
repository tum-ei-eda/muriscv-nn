import unittest

from test_summary import render, test_results as parse_results


class SummaryTest(unittest.TestCase):
    def test_runner_output(self):
        lines = [
            "2026-12-20T04:36:08.34Z 5: /src/test.c:110:scratch_size:FAIL: Expected 0 Was 4464",
            "5/26 Test  #5: conv .....................***Failed  0.06 sec",
            "9/26 Test  #9: sum ......................   Passed  0.01 sec",
            "10/26 Test #10: fft .....................***Not Run (Disabled)  0.00 sec",
            "[ RUN      ] MatMul.NullBias",
            "[  FAILED  ] MatMul.NullBias",
            "[  FAILED  ] MatMul.NullBias",  # Final failure listing.
        ]
        self.assertEqual(
            parse_results(lines),
            [
                ("Unity", "scratch_size", "failed"),
                ("CTest", "conv", "failed"),
                ("CTest", "sum", "passed"),
                ("CTest", "fft", "not run"),
                ("GoogleTest", "MatMul.NullBias", "failed"),
            ],
        )

    def test_setup_failure_and_missing_log(self):
        job = {
            "name": "Test_RISCV (GCC)",
            "html_url": "https://example.com/job/1",
            "conclusion": "failure",
            "steps": [{"name": "Restore compiler", "conclusion": "failure"}],
        }
        summary = render("unit", "2", [job], [([], "Log unavailable")])
        for expected in ["attempt 2", "1 failed", "Restore compiler", "Log unavailable", job["html_url"]]:
            self.assertIn(expected, summary)
        self.assertNotIn("Reported executions", summary)


if __name__ == "__main__":
    unittest.main()
