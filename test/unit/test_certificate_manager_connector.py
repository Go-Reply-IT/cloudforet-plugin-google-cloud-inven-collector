"""Offline connector tests; no credentials or installed plugin runtime required."""

import importlib.util
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import MagicMock, patch


def load_connector():
    # Isolate the external base class only. Execute the actual connector source.
    base = types.ModuleType("spaceone.inventory.libs.connector")
    base.GoogleCloudConnector = type("GoogleCloudConnector", (), {})
    path = (
        Path(__file__).resolve().parents[2]
        / "src/spaceone/inventory/connector/certificates/certificate_manager.py"
    )
    spec = importlib.util.spec_from_file_location("certificate_connector_under_test", path)
    module = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {"spaceone.inventory.libs.connector": base}):
        spec.loader.exec_module(module)
    return module


module = load_connector()


class CertificateManagerConnectorTest(unittest.TestCase):
    def setUp(self):
        self.connector = module.CertificateManagerConnector()
        self.connector.project_id = "test-project"
        self.connector.client = MagicMock()
        self.locations = self.connector.client.projects.return_value.locations.return_value
        self.certificates = self.locations.certificates.return_value

    @staticmethod
    def pages(service, responses):
        requests = [MagicMock() for _ in responses]
        for request, response in zip(requests, responses):
            request.execute.return_value = response
        service.list.return_value = requests[0]
        service.list_next.side_effect = requests[1:] + [None]
        return requests

    def test_collects_all_pages_and_preserves_source_attributes(self):
        first = {"name": "first", "managed": {"state": "ACTIVE"}, "futureField": 1}
        second = {"name": "second", "selfManaged": {}}
        requests = self.pages(self.certificates, [
            {"certificates": [first], "nextPageToken": "next"},
            {"certificates": [second]},
        ])
        self.assertEqual(self.connector.list_certificates("europe-west1"), [first, second])
        self.certificates.list.assert_called_once_with(
            parent="projects/test-project/locations/europe-west1"
        )
        self.certificates.list_next.assert_any_call(
            previous_request=requests[0],
            previous_response={"certificates": [first], "nextPageToken": "next"},
        )

    def test_empty_response(self):
        self.pages(self.certificates, [{}])
        self.assertEqual(self.connector.list_certificates(), [])
        self.certificates.list.assert_called_once_with(
            parent="projects/test-project/locations/global"
        )

    def test_unreachable_on_later_page_raises(self):
        self.pages(self.certificates, [
            {"certificates": [{"name": "first"}], "nextPageToken": "next"},
            {"unreachable": ["europe-west1"]},
        ])
        with self.assertRaises(module.IncompleteCertificateCollectionError) as caught:
            self.connector.list_certificates()
        self.assertEqual(caught.exception.unreachable, ("europe-west1",))

    def test_unreachable_with_certificates_is_still_incomplete(self):
        self.pages(self.certificates, [{
            "certificates": [{"name": "first"}], "unreachable": ["global"]
        }])
        with self.assertRaises(module.IncompleteCertificateCollectionError):
            self.connector.list_certificates()

    def test_api_failure_does_not_become_empty_inventory(self):
        requests = self.pages(self.certificates, [{}, {}])
        requests[1].execute.side_effect = RuntimeError("permission denied")
        with self.assertRaisesRegex(RuntimeError, "permission denied"):
            self.connector.list_certificates()

    def test_location_discovery_paginates_and_deduplicates_global(self):
        self.pages(self.locations, [
            {"locations": [{"locationId": "europe-west1"}], "nextPageToken": "next"},
            {"locations": [{"locationId": "global"}, {"locationId": "us-central1"}]},
        ])
        self.assertEqual(self.connector.list_certificate_locations(),
                         ["global", "europe-west1", "us-central1"])
        self.locations.list.assert_called_once_with(name="projects/test-project")

    def test_empty_locations_keeps_global(self):
        self.pages(self.locations, [{}])
        self.assertEqual(self.connector.list_certificate_locations(), ["global"])

    def test_location_discovery_failure_propagates(self):
        requests = self.pages(self.locations, [{}])
        requests[0].execute.side_effect = RuntimeError("API disabled")
        with self.assertRaisesRegex(RuntimeError, "API disabled"):
            self.connector.list_certificate_locations()


if __name__ == "__main__":
    unittest.main()
