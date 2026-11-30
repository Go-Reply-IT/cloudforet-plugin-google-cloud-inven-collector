"""Test normalization directly without requiring the plugin runtime."""
import ast
from datetime import datetime, timezone
import json
from pathlib import Path
import unittest

path = Path(__file__).resolve().parents[2] / "src/spaceone/inventory/manager/certificates/certificate_manager_manager.py"
tree = ast.parse(path.read_text())
functions = ast.Module(body=[node for node in tree.body if isinstance(node, ast.FunctionDef)], type_ignores=[])
namespace = {"datetime": datetime, "json": json}
exec(compile(functions, str(path), "exec"), namespace)
normalize = namespace["normalize_certificate"]


class NormalizationTest(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        self.source = {
            "name": "projects/p/locations/global/certificates/c",
            "managed": {"state": "ACTIVE", "domains": ["example.com"]},
        }

    def test_managed_fields_and_future_attributes(self):
        self.source.update({"expireTime": "2026-01-03T00:00:00Z", "future": {"field": True}})
        result = normalize(self.source, "p", self.now)
        self.assertEqual(result["days_remaining"], 2)
        self.assertEqual(result["validity"], "NOT_EXPIRED")
        self.assertEqual(result["domains"], ["example.com"])
        self.assertIn({"path": "future.field", "value": "true"}, result["attributes"])

    def test_recursive_key_removal_without_mutation(self):
        self.source["selfManaged"] = {"pemPrivateKey": "secret", "pemCertificate": "public"}
        self.source["nested"] = [{"private_key": "secret"}]
        result = normalize(self.source, "p", self.now)
        self.assertNotIn("secret", json.dumps(result))
        self.assertEqual(self.source["selfManaged"]["pemPrivateKey"], "secret")
        self.assertEqual(result["source"]["selfManaged"]["pemCertificate"], "public")

    def test_pending_certificate_has_unknown_expiry(self):
        result = normalize(self.source, "p", self.now)
        self.assertEqual(result["validity"], "UNKNOWN")
        self.assertNotIn("days_remaining", result)

    def test_expired_and_regional_self_managed_certificate(self):
        result = normalize({
            "name": "projects/p/locations/europe-west1/certificates/c",
            "selfManaged": {}, "sanDnsnames": ["*.example.com"],
            "expireTime": "2025-12-31T00:00:00Z",
        }, "p", self.now)
        self.assertEqual(result["location"], "europe-west1")
        self.assertEqual(result["management_type"], "SELF_MANAGED")
        self.assertEqual(result["validity"], "EXPIRED")
        self.assertEqual(result["days_remaining"], -1)

    def test_invalid_expiry_is_reported_as_error(self):
        self.source["expireTime"] = "invalid"
        with self.assertRaises(ValueError):
            normalize(self.source, "p", self.now)
