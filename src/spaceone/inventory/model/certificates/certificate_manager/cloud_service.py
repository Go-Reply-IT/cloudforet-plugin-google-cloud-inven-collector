from schematics.types import DictType, StringType, ModelType, PolyModelType
from spaceone.inventory.libs.schema.cloud_service import CloudServiceResource, CloudServiceResponse, CloudServiceMeta
from spaceone.inventory.libs.schema.metadata.dynamic_layout import ItemDynamicLayout, TableDynamicLayout
from spaceone.inventory.libs.schema.metadata.dynamic_field import TextDyField, DateTimeDyField
from spaceone.inventory.model.certificates.certificate_manager.data import Certificate
from spaceone.inventory.model.certificates.certificate_manager.cloud_service_type import FIELDS

metadata = CloudServiceMeta.set_layouts([
    ItemDynamicLayout.set_fields("Certificate details", fields=[
        TextDyField.data_source("Resource name", "data.name"),
        *[TextDyField.data_source(label, "data." + key) for label, key in FIELDS],
        *[DateTimeDyField.data_source(label, "data." + key) for label, key in [
            ("Expiration", "expire_time"), ("Created", "create_time"),
            ("Updated", "update_time"), ("Collected", "collected_at")]],
    ]),
    TableDynamicLayout.set_fields("All API attributes", root_path="data.attributes", fields=[
        TextDyField.data_source("Attribute path", "path"),
        TextDyField.data_source("Value", "value"),
    ]),
])


class CertificateResource(CloudServiceResource):
    cloud_service_group = StringType(default="Certificates")
    cloud_service_type = StringType(default="CertificateManagerCertificate")
    tags = DictType(StringType, serialize_when_none=False)
    data = ModelType(Certificate)
    _metadata = ModelType(CloudServiceMeta, default=metadata, serialized_name="metadata")


class CertificateResponse(CloudServiceResponse):
    resource = PolyModelType(CertificateResource)
