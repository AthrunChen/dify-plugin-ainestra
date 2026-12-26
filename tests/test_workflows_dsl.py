import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORKFLOWS_DIR = ROOT / "workflows"
MODELS_DIR = ROOT / "models" / "llm"

try:
    import yaml  # type: ignore
except ImportError:
    yaml = None


class TestDifyWorkflowDSLTemplates(unittest.TestCase):
    def setUp(self):
        self.predefined_models = {
            p.stem for p in MODELS_DIR.glob("*.yaml") if p.stem != "_position"
        }
        self.dsl_files = sorted(WORKFLOWS_DIR.glob("*.yml"))

    def test_workflows_exist_and_have_valid_dify_graph(self):
        self.assertGreaterEqual(len(self.dsl_files), 2)
        for path in self.dsl_files:
            with self.subTest(workflow=path.name):
                raw = path.read_text(encoding="utf-8")
                self.assertNotIn("sk-", raw, f"Hardcoded API key found in {path.name}")
                self.assertIn("\nkind: app\n", raw)
                self.assertIn("  mode: workflow\n", raw)
                self.assertIn("  graph:\n", raw)

                node_ids = set(re.findall(r"(?m)^      - id:\s+([a-zA-Z0-9_-]+)\s*$", raw))
                sources = re.findall(r"(?m)^        source:\s+([a-zA-Z0-9_-]+)\s*$", raw)
                targets = re.findall(r"(?m)^        target:\s+([a-zA-Z0-9_-]+)\s*$", raw)
                self.assertGreaterEqual(len(node_ids), 3)
                self.assertEqual(len(sources), len(targets))
                self.assertGreaterEqual(len(sources), 2)
                for src in sources:
                    self.assertIn(src, node_ids, f"Broken edge source {src} in {path.name}")
                for tgt in targets:
                    self.assertIn(tgt, node_ids, f"Broken edge target {tgt} in {path.name}")

                providers = re.findall(r"(?m)^            provider:\s+([^\s]+)\s*$", raw)
                model_names = re.findall(r"(?m)^            name:\s+([^\s]+)\s*$", raw)
                fallbacks = re.findall(r"(?m)^              fallback_model:\s+([^\s]+)\s*$", raw)
                self.assertGreaterEqual(len(providers), 2)
                self.assertEqual(len(providers), len(model_names))
                for prov in providers:
                    self.assertEqual(prov, "athrunchen/ainestra/ainestra")
                for m in model_names:
                    self.assertIn(
                        m,
                        self.predefined_models,
                        f"Model {m} must exist in predefined models/llm/",
                    )
                for fb in fallbacks:
                    self.assertIn(
                        fb,
                        self.predefined_models,
                        f"Fallback model {fb} must exist in predefined models/llm/",
                    )

                if yaml is not None:
                    doc = yaml.safe_load(raw)
                    self.assertEqual(doc.get("kind"), "app")
                    self.assertEqual(doc.get("app", {}).get("mode"), "workflow")


if __name__ == "__main__":
    unittest.main()
