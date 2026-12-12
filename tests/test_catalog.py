"""Catalogo: struttura delle skill (scripts/check_skills.py) e, per ogni validatore di scheda, il passo di CI e la riga
del README che lo eseguono sull'esempio della skill."""
import pathlib, re, subprocess, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def validators():
    return sorted(p.name for p in (ROOT / "scripts").glob("validate_*.py"))


class Catalog(unittest.TestCase):
    def test_check_skills_passes(self):
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / "check_skills.py")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_every_validator_runs_in_ci_on_an_existing_example(self):
        ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        for v in validators():
            with self.subTest(validator=v):
                m = re.search(rf"python3 scripts/{re.escape(v)} (\S+\.json)", ci)
                self.assertIsNotNone(m, f"passo di CI mancante per {v}")
                self.assertTrue((ROOT / m.group(1)).is_file(), m.group(1))

    def test_every_validator_in_readme(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for v in validators():
            with self.subTest(validator=v):
                self.assertTrue(f"scripts/{v}" in readme, f"riga del README mancante per {v}")

    def test_ci_runs_unit_tests(self):
        ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertIn("python3 -m unittest discover -s tests", ci)


if __name__ == "__main__":
    unittest.main()
