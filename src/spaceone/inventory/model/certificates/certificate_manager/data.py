from schematics import Model
from schematics.types import BaseType, DictType, ListType, StringType, IntType, ModelType


class Attribute(Model):
    path = StringType()
    value = StringType()


class Certificate(Model):
    name = StringType(required=True)
    project = StringType()
    location = StringType()
    management_type = StringType()
    provisioning_state = StringType(serialize_when_none=False)
    expire_time = StringType(serialize_when_none=False)
    create_time = StringType(serialize_when_none=False)
    update_time = StringType(serialize_when_none=False)
    domains = ListType(StringType())
    validity = StringType()
    days_remaining = IntType(serialize_when_none=False)
    collected_at = StringType()
    source = DictType(BaseType())
    attributes = ListType(ModelType(Attribute))
