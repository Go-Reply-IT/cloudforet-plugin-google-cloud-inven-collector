from spaceone.inventory.libs.connector import GoogleCloudConnector

__all__ = ["CertificateManagerConnector"]


class IncompleteCertificateCollectionError(RuntimeError):
    """A certificate response cannot be treated as a complete inventory."""

    def __init__(self, unreachable):
        self.unreachable = tuple(unreachable)
        super().__init__(
            "Certificate Manager locations unreachable: " + ", ".join(unreachable)
        )


class CertificateManagerConnector(GoogleCloudConnector):
    google_client_service = "certificatemanager"
    version = "v1"

    def list_certificate_locations(self):
        """Discover supported locations, always including the global scope."""
        service = self.client.projects().locations()
        request = service.list(name=f"projects/{self.project_id}")
        locations = ["global"]
        while request is not None:
            response = request.execute()
            for location in response.get("locations", []):
                location_id = location["locationId"]
                if location_id not in locations:
                    locations.append(location_id)
            request = service.list_next(
                previous_request=request, previous_response=response
            )
        return locations

    def list_certificates(self, location="global"):
        """Return every page for one location; propagate errors and partial results.

        Incomplete responses raise rather than masquerading as an empty or
        successful inventory. The manager must report this as a collection error.
        """
        service = self.client.projects().locations().certificates()
        request = service.list(
            parent=f"projects/{self.project_id}/locations/{location}"
        )
        certificates = []
        while request is not None:
            response = request.execute()
            if response.get("unreachable"):
                raise IncompleteCertificateCollectionError(response["unreachable"])
            certificates.extend(response.get("certificates", []))
            request = service.list_next(
                previous_request=request, previous_response=response
            )
        return certificates
