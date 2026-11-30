from spaceone.inventory.libs.connector import GoogleCloudConnector

__all__ = ["ComputeSSLCertificateConnector"]


class ComputeSSLCertificateConnector(GoogleCloudConnector):
    google_client_service = "compute"
    version = "v1"

    def list_certificates(self):
        """List global and regional SSL certificates, rejecting partial inventory."""
        service = self.client.sslCertificates()
        request = service.aggregatedList(project=self.project_id)
        certificates = []
        while request is not None:
            response = request.execute()
            if response.get("unreachables"):
                raise RuntimeError("Unreachable SSL certificate scopes: " +
                                   ", ".join(response["unreachables"]))
            self._check_warning(response.get("warning", {}))
            for scoped in response.get("items", {}).values():
                self._check_warning(scoped.get("warning", {}))
                certificates.extend(scoped.get("sslCertificates", []))
            request = service.aggregatedList_next(
                previous_request=request, previous_response=response
            )
        return certificates

    @staticmethod
    def _check_warning(warning):
        code = warning.get("code")
        if code and code != "NO_RESULTS_ON_PAGE":
            raise RuntimeError("Incomplete SSL certificate discovery: " + code)
