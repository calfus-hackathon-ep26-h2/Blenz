# MinIO server + the mc client in one image (the server healthcheck and bucket init both use mc).
ARG MINIO_IMAGE=cgr.dev/chainguard/minio:latest
ARG MC_IMAGE=cgr.dev/chainguard/minio-client:latest

FROM ${MC_IMAGE} AS mc

FROM ${MINIO_IMAGE}
COPY --from=mc /usr/bin/mc /usr/bin/mc
