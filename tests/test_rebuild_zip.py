"""Run the rebuild script on tiny local fixtures; never download or execute the package."""
import codecs
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "packages" / "Modex-MH-Agent-portable-20260628"
SCRIPT = PACKAGE / "rebuild-zip.ps1"
ARCHIVE = "Modex-MH-Agent-portable-20260628.zip"
POWERSHELL = next((candidate for candidate in (
    shutil.which("powershell.exe"),
    str(Path(os.environ.get("SystemRoot", "C:/Windows")) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"),
) if candidate and Path(candidate).is_file()), None)


class ScriptEncodingTests(unittest.TestCase):
    def test_script_retains_utf8_bom_for_windows_powershell(self):
        self.assertTrue(SCRIPT.read_bytes().startswith(codecs.BOM_UTF8))


@unittest.skipUnless(POWERSHELL, "Windows PowerShell 5.1 is required")
class RebuildTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.output = self.directory / ARCHIVE
        self.fragments = [f"part-{number:03d}\n".encode("ascii") for number in range(1, 27)]
        self.expected = b"".join(self.fragments)
        expected_hash = hashlib.sha256(self.expected).hexdigest().upper()
        source = SCRIPT.read_text(encoding="utf-8-sig")
        source, replacements = re.subn(
            r'(?m)^\$expectedHash = "[0-9A-Fa-f]{64}"$',
            f'$expectedHash = "{expected_hash}"',
            source,
        )
        self.assertEqual(replacements, 1, "fixture must replace only the expected archive hash")
        self.fixture_script = self.directory / "rebuild-zip.ps1"
        self.fixture_script.write_text(source, encoding="utf-8-sig")
        for number, data in enumerate(self.fragments, 1):
            self.part(number).write_bytes(data)

    def part(self, number):
        return self.directory / f"{ARCHIVE}.part-{number:03d}"

    def rebuild(self):
        return subprocess.run(
            [POWERSHELL, "-NoLogo", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
             "-File", str(self.fixture_script)],
            cwd=self.directory,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=20,
        )

    def assert_no_temporary_output(self):
        self.assertEqual(list(self.directory.glob("*.tmp")), [])

    def test_complete_parts_create_expected_output_in_numeric_order(self):
        result = self.rebuild()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.output.read_bytes(), self.expected)
        self.assertIn(b"SHA256 OK:", result.stdout)
        self.assert_no_temporary_output()

    def test_verified_output_replaces_existing_archive(self):
        self.output.write_bytes(b"previous archive")
        result = self.rebuild()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.output.read_bytes(), self.expected)
        self.assert_no_temporary_output()

    def test_missing_part_preserves_existing_archive(self):
        self.output.write_bytes(b"previous archive")
        self.part(13).unlink()
        result = self.rebuild()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.output.read_bytes(), b"previous archive")
        self.assertIn(b"Missing archive parts:", result.stderr)
        self.assert_no_temporary_output()

    def test_extra_part_or_backup_preserves_existing_archive(self):
        for suffix in ("027", "013.bak"):
            with self.subTest(suffix=suffix):
                extra = self.directory / f"{ARCHIVE}.part-{suffix}"
                extra.write_bytes(b"unexpected fragment")
                self.output.write_bytes(b"previous archive")
                try:
                    result = self.rebuild()
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(self.output.read_bytes(), b"previous archive")
                    self.assertIn(b"Unexpected archive parts:", result.stderr)
                    self.assert_no_temporary_output()
                finally:
                    extra.unlink()

    def test_bad_hash_preserves_existing_archive_and_cleans_candidate(self):
        self.output.write_bytes(b"previous archive")
        self.part(13).write_bytes(b"corrupted fragment")
        result = self.rebuild()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.output.read_bytes(), b"previous archive")
        self.assertIn(b"SHA256 check failed.", result.stderr)
        self.assert_no_temporary_output()

    def test_bad_hash_does_not_publish_new_archive(self):
        self.part(13).write_bytes(b"corrupted fragment")
        result = self.rebuild()
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.output.exists())
        self.assert_no_temporary_output()

    def test_directory_named_as_part_is_rejected_before_output_changes(self):
        self.output.write_bytes(b"previous archive")
        self.part(13).unlink()
        self.part(13).mkdir()
        result = self.rebuild()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.output.read_bytes(), b"previous archive")
        self.assertIn(b"Archive parts must be files.", result.stderr)
        self.assert_no_temporary_output()


@unittest.skipUnless(POWERSHELL and os.name == "nt", "Windows command processor is required")
class LauncherTests(unittest.TestCase):
    def test_launcher_preserves_powershell_exit_status_across_pause(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            launcher = folder / "rebuild-zip.bat"
            launcher.write_bytes((PACKAGE / "rebuild-zip.bat").read_bytes())
            environment = dict(os.environ)
            environment["PATH"] = str(Path(POWERSHELL).parent) + os.pathsep + environment.get("PATH", "")
            command = os.environ.get("COMSPEC") or str(Path(os.environ.get("SystemRoot", "C:/Windows")) / "System32" / "cmd.exe")
            for status in (0, 7):
                with self.subTest(status=status):
                    (folder / "rebuild-zip.ps1").write_text(f"exit {status}\n", encoding="utf-8-sig")
                    result = subprocess.run(
                        [command, "/d", "/c", str(launcher)],
                        cwd=folder,
                        env=environment,
                        input=b"\r\n",
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        timeout=10,
                    )
                    self.assertEqual(result.returncode, status, result.stderr)


if __name__ == "__main__":
    unittest.main()
