from datetime import datetime, timezone

from spaceone.inventory.libs.manager import GoogleCloudManager
from spaceone.inventory.manager.certificates.certificate_manager_manager import sanitize, attribute_rows
from spaceone.inventory.model.certificates.compute_ssl.cloud_service_type import CLOUD_SERVICE_TYPES
from spaceone.inventory.model.certificates.compute_ssl.cloud_service import (
    ComputeSSLCertificateResource, ComputeSSLCertificateResponse,
)


def normalize_compute_certificate(certificate, project, now):
    source = sanitize(certificate)
    name = source["name"]
    location = source.get("region", "global").rsplit("/", 1)[-1]
    scope = "global" if location == "global" else "regions/" + location
    resource_name = f"projects/{project}/{scope}/sslCertificates/{name}"
    managed = source.get("managed", {})
    data = {
        "name": resource_name, "project": project, "location": location,
        "management_type": "GOOGLE_MANAGED" if source.get("type") == "MANAGED" or managed else "SELF_MANAGED",
        "provisioning_state": managed.get("status"),
        "domains": source.get("subjectAlternativeNames") or managed.get("domains", []),
        "expire_time": source.get("expireTime"),
        "create_time": source.get("creationTimestamp"),
        "collected_at": now.isoformat(), "validity": "UNKNOWN",
        "source": source, "attributes": attribute_rows(source),
    }
    if source.get("expireTime"):
        expiry = datetime.fromisoformat(source["expireTime"].replace("Z", "+00:00"))
        data["days_remaining"] = (expiry - now).days
        data["validity"] = "EXPIRED" if expiry <= now else "NOT_EXPIRED"
    return data


class ComputeSSLCertificateManager(GoogleCloudManager):
    connector_name = "ComputeSSLCertificateConnector"
    cloud_service_types = CLOUD_SERVICE_TYPES

    def collect_cloud_service(self, params):
        connector = self.locator.get_connector(self.connector_name, **params)
        resources, errors = [], []
        now = datetime.now(timezone.utc)
        # Failure propagates to the base manager as a type-level error.
        for certificate in connector.list_certificates():
            try:
                data = normalize_compute_certificate(certificate, connector.project_id, now)
                resources.append(ComputeSSLCertificateResponse({
                    "resource": ComputeSSLCertificateResource({
                        "name": certificate["name"], "account": connector.project_id,
                        "region_code": data["location"], "data": data,
                        "tags": data["source"].get("labels", {}),
                        "reference": {
                            "resource_id": "//compute.googleapis.com/" + data["name"],
                            "external_link": data["source"].get("selfLink"),
                        },
                    }),
                }))
            except Exception as exc:
                errors.append(self.generate_resource_error_response(
                    exc, "Certificates", "ComputeSSLCertificate", certificate.get("selfLink", certificate.get("name", "")),
                ))
        return resources, errors
