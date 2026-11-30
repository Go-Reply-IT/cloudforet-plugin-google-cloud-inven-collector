from datetime import datetime, timezone
import json

from spaceone.inventory.libs.manager import GoogleCloudManager
from spaceone.inventory.model.certificates.certificate_manager.cloud_service_type import CLOUD_SERVICE_TYPES
from spaceone.inventory.model.certificates.certificate_manager.cloud_service import CertificateResource, CertificateResponse


def sanitize(value):
    if isinstance(value, dict):
        return {key: sanitize(item) for key, item in value.items()
                if key.replace("_", "").lower() not in ("privatekey", "pemprivatekey")}
    if isinstance(value, list):
        return [sanitize(item) for item in value]
    return value


def attribute_rows(value, path=""):
    if isinstance(value, dict) and value:
        return [row for key, item in value.items()
                for row in attribute_rows(item, f"{path}.{key}" if path else key)]
    if isinstance(value, list) and value:
        return [row for index, item in enumerate(value)
                for row in attribute_rows(item, f"{path}[{index}]")]
    return [{"path": path, "value": value if isinstance(value, str) else json.dumps(value)}]


def normalize_certificate(certificate, project, now):
    source = sanitize(certificate)
    name = source["name"]
    data = {
        "name": name, "project": project, "location": name.split("/locations/")[1].split("/")[0],
        "management_type": "GOOGLE_MANAGED" if "managed" in source else "SELF_MANAGED",
        "provisioning_state": source.get("managed", {}).get("state"),
        "domains": source.get("sanDnsnames") or source.get("managed", {}).get("domains", []),
        "expire_time": source.get("expireTime"), "create_time": source.get("createTime"),
        "update_time": source.get("updateTime"), "collected_at": now.isoformat(),
        "validity": "UNKNOWN", "source": source, "attributes": attribute_rows(source),
    }
    if source.get("expireTime"):
        expiry = datetime.fromisoformat(source["expireTime"].replace("Z", "+00:00"))
        data["days_remaining"] = (expiry - now).days
        # Without notBefore/X.509 parsing, this describes expiration only.
        data["validity"] = "EXPIRED" if expiry <= now else "NOT_EXPIRED"
    return data


class CertificateManagerManager(GoogleCloudManager):
    connector_name = "CertificateManagerConnector"
    cloud_service_types = CLOUD_SERVICE_TYPES

    def collect_cloud_service(self, params):
        connector = self.locator.get_connector(self.connector_name, **params)
        resources, errors = [], []
        now = datetime.now(timezone.utc)
        # Let location discovery failures reach the base manager's error response.
        for location in connector.list_certificate_locations():
            try:
                certificates = connector.list_certificates(location)
            except Exception as exc:
                errors.append(self.generate_resource_error_response(
                    exc, "Certificates", "CertificateManagerCertificate",
                    f"projects/{connector.project_id}/locations/{location}",
                ))
                continue
            for certificate in certificates:
                try:
                    data = normalize_certificate(certificate, connector.project_id, now)
                    resources.append(CertificateResponse({"resource": CertificateResource({
                        "name": data["name"].rsplit("/", 1)[-1],
                        "account": connector.project_id, "region_code": location,
                        "tags": data["source"].get("labels", {}), "data": data,
                        "reference": {"resource_id": "//certificatemanager.googleapis.com/" + data["name"]},
                    })}))
                except Exception as exc:
                    errors.append(self.generate_resource_error_response(
                        exc, "Certificates", "CertificateManagerCertificate", certificate.get("name", ""),
                    ))
        return resources, errors
