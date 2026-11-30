from spaceone.inventory.libs.schema.cloud_service_type import (
    CloudServiceTypeResource, CloudServiceTypeResponse, CloudServiceTypeMeta,
)
from spaceone.inventory.libs.schema.metadata.dynamic_field import TextDyField, DateTimeDyField, SearchField

from spaceone.inventory.conf.cloud_service_conf import ASSET_URL

FIELDS = [
    ("Project", "project"), ("Location", "location"),
    ("Management type", "management_type"), ("Provisioning state", "provisioning_state"),
    ("Domains", "domains"), ("Validity at collection", "validity"),
    ("Days remaining at collection", "days_remaining"),
]
certificate_type = CloudServiceTypeResource({
    "name": "CertificateManagerCertificate", "provider": "google_cloud",
    "group": "Certificates", "service_code": "Certificate Manager",
    "is_primary": True, "is_major": True, "labels": ["Security"],
    "tags": {"spaceone:display_name": "Certificate Manager Certificates",
             "spaceone:icon": f"{ASSET_URL}/Load_Balancing.svg"},
})
certificate_type._metadata = CloudServiceTypeMeta.set_meta(
    fields=[TextDyField.data_source(label, "data." + key) for label, key in FIELDS]
    + [DateTimeDyField.data_source("Expiration", "data.expire_time")],
    search=[SearchField.set(name=label, key="data." + key) for label, key in FIELDS
            if key != "days_remaining"]
    + [SearchField.set(name="Days remaining", key="data.days_remaining", data_type="integer"),
       SearchField.set(name="Expiration", key="data.expire_time", data_type="datetime")],
)
CLOUD_SERVICE_TYPES = [CloudServiceTypeResponse({"resource": certificate_type})]
