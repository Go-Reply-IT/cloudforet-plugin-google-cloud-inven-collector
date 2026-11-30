from schematics.types import StringType, PolyModelType
from spaceone.inventory.libs.schema.cloud_service import CloudServiceResponse
from spaceone.inventory.model.certificates.certificate_manager.cloud_service import CertificateResource


class ComputeSSLCertificateResource(CertificateResource):
    cloud_service_type = StringType(default="ComputeSSLCertificate")


class ComputeSSLCertificateResponse(CloudServiceResponse):
    resource = PolyModelType(ComputeSSLCertificateResource)
