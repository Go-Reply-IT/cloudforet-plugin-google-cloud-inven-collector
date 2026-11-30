"""Run with PYTHONPATH=src in an environment containing collector dependencies."""
import unittest
from unittest.mock import MagicMock

from spaceone.inventory.manager.certificates.certificate_manager_manager import CertificateManagerManager
from spaceone.inventory.connector.certificates.certificate_manager import IncompleteCertificateCollectionError
from spaceone.inventory.service.collector_service import CollectorService


class CertificateManagerRuntimeTest(unittest.TestCase):
    def setUp(self):
        self.manager = CertificateManagerManager.__new__(CertificateManagerManager)
        self.manager.locator = MagicMock()
        self.connector = self.manager.locator.get_connector.return_value
        self.connector.project_id = "project"
        self.connector.list_certificate_locations.return_value = ["global", "europe-west1"]

    @staticmethod
    def certificate(location="global", name="certificate"):
        return {
            "name": f"projects/project/locations/{location}/certificates/{name}",
            "managed": {"state": "ACTIVE", "domains": ["example.com"]},
            "labels": {"team": "platform"}, "futureField": [{"nested": True}],
            "selfManaged": {"pemPrivateKey": "must-not-serialize"},
        }

    def test_resources_validate_serialize_and_keep_distinct_location_ids(self):
        self.connector.list_certificates.side_effect = [
            [self.certificate()], [self.certificate("europe-west1")]
        ]
        resources, errors = self.manager.collect_cloud_service({})
        self.assertEqual(errors, [])
        self.assertEqual(len(resources), 2)
        ids = []
        for response in resources:
            response.validate()
            payload = response.to_primitive()
            resource = payload["resource"]
            ids.append(resource["reference"]["resource_id"])
            self.assertEqual(resource["cloud_service_group"], "Certificates")
            self.assertTrue(resource["data"]["source"]["futureField"][0]["nested"])
            self.assertNotIn("must-not-serialize", str(payload))
            self.assertEqual(resource["tags"], {"team": "platform"})
            self.assertEqual(len(resource["metadata"]["view"]["sub_data"]["layouts"]), 2)
        self.assertEqual(len(set(ids)), 2)

    def test_location_failure_emits_error_and_preserves_other_location(self):
        self.connector.list_certificates.side_effect = [
            IncompleteCertificateCollectionError(["global"]),
            [self.certificate("europe-west1")],
        ]
        resources, errors = self.manager.collect_cloud_service({})
        self.assertEqual(len(resources), 1)
        self.assertEqual(len(errors), 1)
        errors[0].validate()
        self.assertEqual(errors[0].to_primitive()["state"], "FAILURE")

    def test_invalid_resource_does_not_drop_valid_resource(self):
        self.connector.list_certificates.side_effect = [
            [{"name": "invalid"}, self.certificate()], []
        ]
        resources, errors = self.manager.collect_cloud_service({})
        self.assertEqual((len(resources), len(errors)), (1, 1))

    def test_discovery_failure_emits_group_error_through_base_manager(self):
        self.connector.list_certificate_locations.side_effect = RuntimeError("discovery failed")
        responses = self.manager.collect_resources({})
        payloads = [response.to_primitive() for response in responses]
        self.assertTrue(any(p["state"] == "FAILURE" for p in payloads))
        self.assertTrue(any(p["resource_type"] == "inventory.CloudServiceType" for p in payloads))

    def test_both_certificate_types_emit_display_metadata_with_custom_assets(self):
        from spaceone.inventory.manager.certificates.compute_ssl_manager import ComputeSSLCertificateManager
        for manager_class in (CertificateManagerManager, ComputeSSLCertificateManager):
            manager = manager_class.__new__(manager_class)
            responses = list(manager.collect_cloud_service_type({
                "options": {"custom_asset_url": "https://assets.example.com"}
            }))
            self.assertEqual(len(responses), 1)
            responses[0].validate()
            resource = responses[0].to_primitive()["resource"]
            self.assertEqual(resource["group"], "Certificates")
            self.assertTrue(resource["is_primary"])
            self.assertTrue(resource["is_major"])
            self.assertTrue(resource["tags"]["spaceone:display_name"])
            self.assertEqual(resource["tags"]["spaceone:icon"],
                             "https://assets.example.com/Load_Balancing.svg")

    def test_category_selection_and_absent_metrics(self):
        from spaceone.core import config
        config.init_conf(package="spaceone.inventory")
        service = CollectorService({})
        self.assertEqual(service._get_target_execute_manager(
            {"cloud_service_types": ["Certificates"]}), ["CertificateManagerManager", "ComputeSSLCertificateManager"])
        self.assertEqual(list(service.collect_metrics("Certificates")), [])


if __name__ == "__main__":
    unittest.main()
