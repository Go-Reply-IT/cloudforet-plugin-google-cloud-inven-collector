FROM spaceone/plugin-google-cloud-inven-collector:1.4.14

USER root

COPY src /tmp/custom-src

RUN cd /tmp/custom-src && \
    python3 -m pip install \
        --no-deps \
        --no-build-isolation \
        --no-cache-dir \
        --force-reinstall \
        . && \
    rm -rf /tmp/custom-src