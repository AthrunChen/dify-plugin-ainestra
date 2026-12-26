import pathlib
import unittest
import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORKFLOWS_DIR = ROOT / "workflows"
MODELS_DIR = ROOT / "models" / "llm"


class TestDifyWorkflowDSLTemplates(unittest.TestCase):
    def setUp(self):
        self.predefined_models = {p.stem for p in MODELS_DIR.glob("*.yaml") if p.stem != "_position"}
        self.dsl_files = sorted(WORKFLOWS_DIR.glob("*.yml"))

    def test_workflows_exist_and_have_valid_dify_graph(self):
        self.assertGreaterEqual(len(self.dsl_files), 2)
        for path in self.dsl_files:
            with self.subTest(workflow=path.name):
                raw = path.read_text(encoding="utf-8")
                self.assertNotIn("sk-", raw, f"Hardcoded API key found in {path.name}")
                doc = yaml.safe_load(raw)
                self.assertEqual(doc.get("kind"), "app")
                self.assertEqual(doc.get("app", {}).get("mode"), "workflow")
                graph = doc.get("workflow", {}).get("graph", {})
                nodes = graph.get("nodes", [])
                edges = graph.get("edges", [])
                self.assertGreaterEqual(len(nodes), 3)
                self.assertGreaterEqual(len(edges), 2)

                node_ids = {n["id"] for n in nodes}
                for edge in edges:
                    self.assertIn(edge["source"], node_ids, f"Broken edge source in {path.name}")
                    self.assertIn(edge["target"], node_ids, f"Broken edge target in {path.name}")

                llm_nodes = [n for n in nodes if n.get("data", {}).get("type") == "llm"]
                self.assertGreaterEqual(len(llm_nodes), 2)
                for node in llm_nodes:
                    model = node["data"]["model"]
                    self.assertEqual(model.get("provider"), "athrunchen/ainestra/ainestra")
                    self.assertIn(
                        model.get("name"),
                        self.predefined_models,
                        f"Model {model.get('name')} must exist in predefined models/llm/",
                    )
                    fb = model.get("completion_params", {}).get("fallback_model")
                    if fb:
                        self.assertIn(
                            fb,
                            self.predefined_models,
                            f"Fallback model {fb} must exist in predefined models/llm/",
                        )


if __name__ == "__main__":
    unittest.main()
