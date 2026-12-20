"""Exercise the Spike launcher and the Unity result checker without a toolchain."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SUMMARY = "example.c:10:test_example:PASS\n\n-----------------------\n1 Tests 0 Failures 0 Ignored \nOK\n"


class SpikeRunnerTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name) / "path with spaces"
        self.bin = base / "bin"
        self.bin.mkdir(parents=True)
        self.launcher = shutil.copy(ROOT / "Sim/Spike/run.sh", base)
        spike = self.bin / "spike"
        spike.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$ARGS"\n' 'printf "%s" "$OUTPUT"\nexit "$STATUS"\n')
        spike.chmod(0o755)
        self.args = base / "arguments"

    def run_guest(self, arch, *extra, output="", status=0, unity=False):
        command = [self.launcher, "guest binary.elf", arch, *extra]
        if unity:
            command = [sys.executable, ROOT / "Scripts/check_unity.py", *command]
        return subprocess.run(
            command,
            env=dict(os.environ, OUTPUT=output, STATUS=str(status), ARGS=str(self.args)),
            capture_output=True,
        )

    def test_unity_results(self):
        for output, status, success in [
            (SUMMARY, 0, True),
            (SUMMARY.replace("\n", "\r\n"), 0, True),
            ("", 0, False),
            ("../machine/minit.c:90: assertion failed\nPower off\n", 0, False),
            ("OK\n", 0, False),
            (SUMMARY.rsplit("OK", 1)[0], 0, False),
            (SUMMARY.replace("0 Failures", "1 Failures").replace("OK", "FAIL"), 0, False),
            (SUMMARY.replace("1 Tests", "0 Tests"), 0, False),
            (SUMMARY.replace("0 Ignored", "1 Ignored"), 0, False),
            (SUMMARY, 23, False),
            ("", 139, False),
        ]:
            with self.subTest(output=output, status=status):
                result = self.run_guest("rv32gc", output=output, status=status, unity=True)
                self.assertEqual(result.returncode == 0, success, result.stderr)

    def test_architectures_and_guest_arguments(self):
        for arch, base, abi, vlen, elen in [
            ("rv32gc", "rv32gc", "ilp32d", 0, 0),
            ("rv32gcp", "rv32gcp", "ilp32d", 0, 0),
            ("rv64gc", "rv64gc", "lp64d", 0, 0),
            ("rv32im", "rv32im_zicsr_zifencei", "ilp32", 0, 0),
            ("rv32gcv", "rv32gcv_zvl512b", "ilp32d", 512, 64),
            ("rv32imv", "rv32im_zicsr_zifencei_zve64x_zvl128b", "ilp32", 128, 64),
            ("rv32imzve32x", "rv32im_zicsr_zifencei_zve32x_zvl64b", "ilp32", 64, 32),
            ("rv32im_zicsr_zifencei_zve32x", "rv32im_zicsr_zifencei_zve32x_zvl128b", "ilp32", 128, 32),
            ("rv32im_zicsr_zifencei_zve32x_zve64x", "rv32im_zicsr_zifencei_zve64x_zvl512b", "ilp32", 512, 64),
        ]:
            with self.subTest(arch=arch):
                result = self.run_guest(arch, str(vlen), str(elen), "guest argument", status=17)
                self.assertEqual(result.returncode, 17)
                self.assertEqual(
                    self.args.read_text().splitlines(),
                    [f"--isa={base}_zicntr_zihpm", str(self.bin / f"pk_{abi}"), "guest binary.elf", "guest argument"],
                )

    def test_unsupported_configuration(self):
        for arch, vlen, elen in [
            ("unknown", "128", "64"),
            ("rv32gcv", "127", "64"),
            ("rv32im_zicsr_zifencei_zve32x_zve64x", "128", "32"),
        ]:
            with self.subTest(arch=arch):
                result = self.run_guest(arch, vlen, elen, unity=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(arch.encode(), result.stdout)
                self.assertFalse(self.args.exists())
        self.assertIn(b"unknown", self.run_guest("unknown").stderr)


if __name__ == "__main__":
    unittest.main()
