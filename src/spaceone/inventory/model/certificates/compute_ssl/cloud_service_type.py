from spaceone.inventory.libs.schema.cloud_service_type import (
    CloudServiceTypeResource, CloudServiceTypeResponse,
)
from spaceone.inventory.model.certificates.certificate_manager.cloud_service_type import certificate_type

from spaceone.inventory.conf.cloud_service_conf import ASSET_URL

compute_ssl_type = CloudServiceTypeResource({
    "name": "ComputeSSLCertificate", "provider": "google_cloud",
    "group": "Certificates", "service_code": "Compute Engine",
    "is_primary": True, "is_major": True, "labels": ["Security"],
    "tags": {"spaceone:display_name": "Compute SSL Certificates",
             "spaceone:icon": f"{ASSET_URL}/Load_Balancing.svg"},
})
compute_ssl_type._metadata = certificate_type._metadata
CLOUD_SERVICE_TYPES = [CloudServiceTypeResponse({"resource": compute_ssl_type})]
