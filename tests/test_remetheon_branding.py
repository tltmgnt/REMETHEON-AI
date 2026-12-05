"""REMETHEON brand consistency checks (identity and scope, not trademark clearance).

The public brand must not silently promote planned memory/AI experiences
to delivered features or undermine the existing TECT-X proof status.
"""
from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "docs/brand/remetheon.brand.json"
GUIDE = ROOT / "docs/brand/REMETHEON.md"
README = ROOT / "README.md"


class RemetheonBrandConsistencyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        cls.guide = GUIDE.read_text(encoding="utf-8")
        cls.readme = README.read_text(encoding="utf-8")

    def test_public_name_descriptor_and_tagline(self):
        self.assertEqual(self.manifest["schema_version"], "1.0")
        self.assertEqual(self.manifest["brand_id"], "remetheon")
        self.assertEqual(self.manifest["display_name"], "REMETHEON AI")
        self.assertEqual(self.manifest["descriptor"], "Mathematical Memory Intelligence")
        self.assertEqual(self.manifest["tagline"],
                         "Every insight remembered. Every proof advanced.")

    def test_readme_uses_canonical_public_identity(self):
        self.assertTrue(self.readme.startswith("# [![REMETHEON AI"))
        self.assertIn("](docs/brand/readme-hero.svg)](#development-status)", self.readme)
        self.assertNotIn("math" + "os", self.readme.casefold())
        for name in ("REMETHEON AI", "TECT-X", "docs/brand/REMETHEON.md",
                     "docs/brand/remetheon.brand.json"):
            with self.subTest(name=name):
                self.assertIn(name, self.readme)
        self.assertIn("python -m remetheon.workspace", self.readme)
        self.assertTrue((ROOT / "RESEARCH_CATALOG.md").is_file())
        self.assertIn("## Millennium Ω research assurance", self.readme)
        self.assertIn("## TECT-X: source-scoped thematic research assurance", self.readme)

    def test_readme_hero_and_relative_links(self):
        hero = ROOT / "docs/brand/readme-hero.svg"
        node = ET.parse(hero).getroot()
        self.assertEqual(node.tag, "{http://www.w3.org/2000/svg}svg")
        self.assertEqual(node.attrib["viewBox"], "0 0 1200 1780")
        text = " ".join(node.itertext())
        for label in (
            self.manifest["display_name"], self.manifest["descriptor"],
            self.manifest["tagline"], "Mathematical intelligence",
            "Exact verification", "Topological gap analysis", "Adaptive learning",
            "Research discovery", "Evidence replay",
            "Zero former-name occurrences in README",
            "All internal README file links checked", "View updated README",
        ):
            self.assertIn(label, text)
        self.assertNotIn("math" + "os", text.casefold())
        for element in node.iter():
            self.assertNotIn(element.tag.rsplit("}", 1)[-1], ("script", "foreignObject", "image", "use"))
            self.assertFalse(any(k.rsplit("}", 1)[-1].startswith("on") for k in element.attrib))
        for target in re.findall(r"\]\(([^)\s]+)\)", self.readme):
            if not target.startswith(("#", "https://", "http://")):
                self.assertTrue((ROOT / target.split("#", 1)[0]).is_file(), target)

    def test_five_unique_public_product_families(self):
        families = self.manifest["product_family"]
        names = [entry["name"] for entry in families]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(set(names), {
            "Remetheon TGA", "Remetheon Kernel", "Remetheon Chronicle",
            "Remetheon Research", "Remetheon Scholar",
        })

    def test_planned_memory_and_learning_are_not_claimed_as_implemented(self):
        families = {entry["name"]: entry for entry in self.manifest["product_family"]}
        self.assertEqual(families["Remetheon Chronicle"]["status"], "planned")
        self.assertEqual(families["Remetheon Scholar"]["status"], "planned")
        self.assertEqual(families["Remetheon Research"]["status"], "planned_product_experience")
        for product in ("Remetheon Chronicle", "Remetheon Research", "Remetheon Scholar"):
            self.assertIsNone(families[product]["source"])
        self.assertIn("not shipped", self.readme)
        self.assertIn("roadmap", self.guide.lower())

    def test_existing_scoped_research_tools_keep_scope_labels_and_sources(self):
        families = {entry["name"]: entry for entry in self.manifest["product_family"]}
        self.assertEqual(families["Remetheon TGA"]["status"], "implemented_research_prototype")
        self.assertEqual(families["Remetheon Kernel"]["status"],
                         "implemented_scoped_research_prototype")
        for name in ("Remetheon TGA", "Remetheon Kernel"):
            path = families[name]["source"]
            self.assertIsInstance(path, str)
            self.assertTrue((ROOT / path).is_file(), name)
            self.assertIn("research", path)

    def test_partial_migration_matches_installed_workspace(self):
        m = self.manifest["migration_policy"]
        self.assertTrue(m["github_repo_rename"])
        self.assertTrue(m["rename_imports_or_files"])
        self.assertTrue(m["preserve_legacy_identifiers"])
        self.assertEqual(self.manifest["repository"], "tltmgnt/REMETHEON-AI")
        self.assertNotIn("former_project_name", self.manifest)
        self.assertEqual(m["status"], "partial_workspace_namespace_migration")
        self.assertEqual(m["installed_workspace"], "remetheon.workspace")
        self.assertTrue((ROOT / "remetheon/workspace.py").is_file())
        self.assertFalse((ROOT / ("math" + "os") / "workspace.py").exists())
        self.assertEqual(self.manifest["research_technology"], "TECT-X")
        self.assertTrue((ROOT / ("math" + "os")).is_dir())
        self.assertTrue((ROOT / "docs/research/TECT_X_THEMATIC_REGISTER.v1.json").is_file())

    def test_proof_scope_and_brand_legal_claims_remain_unverified(self):
        caveats = self.manifest["scope_notes"]
        self.assertIn("not introduce persistent memory", caveats["current"])
        self.assertIn("no running memory agent", caveats["temporal_memory"])
        self.assertIn("not", caveats["certification"])
        self.assertIn("No trademark registration", caveats["trademark"])
        self.assertIn("no", self.guide.lower())
        self.assertIn("not a claim", self.guide.lower())

    def test_docs_reference_brand_without_rewriting_theorem_scope(self):
        docs = {
            "docs/research/TECT_X_INTELLIGENT_PROOF_VERIFIER.md": "Remetheon TGA",
            "docs/research/TECT_X_FORMAL_VERIFICATION.md": "Remetheon Kernel",
            "docs/research/TECT_X_TYPED_ARGUMENT_VERIFICATION.md": "Remetheon Kernel",
        }
        for path, new_name in docs.items():
            with self.subTest(path=path):
                text = (ROOT / path).read_text(encoding="utf-8")
                self.assertIn(new_name, text)
                self.assertIn("../brand/REMETHEON.md", text)
                self.assertIn("TECT-X", text)

    def test_brand_guide_contains_math_memory_provenance_proposal(self):
        for field in ("record_id", "created_at", "revision_of", "claim_status",
                      "verification_artifacts", "privacy_scope"):
            with self.subTest(field=field):
                self.assertIn(field, self.guide)
        self.assertIn("future product requirement", self.guide)

    def test_no_automated_legal_clearance_claimed(self):
        self.assertIn("trademark", self.guide.lower())
        self.assertIn("have **not** been performed", self.guide)
        self.assertNotIn("registered trademark", self.manifest["purpose"].lower())


if __name__ == "__main__":
    unittest.main()
