FROM spaceone/plugin-google-cloud-inven-collector:1.4.14

USER root

# Local source imports socks, which is absent from the upstream runtime image.
RUN python3 -m pip install --no-cache-dir --no-deps PySocks==1.7.1

COPY src /tmp/custom-src

RUN cd /tmp/custom-src && \
    python3 -m pip install \
        --no-deps \
        --no-build-isolation \
        --no-cache-dir \
        --force-reinstall \
        . && \
    rm -rf /tmp/custom-src

# Fail the build if an import error prevents gRPC Collector registration.
RUN python3 -c "from spaceone.inventory.api.plugin.collector import Collector; assert callable(Collector.init)"
