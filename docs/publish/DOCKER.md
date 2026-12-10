**Docker Build and Release Documentation**
=====================================

## Multi-Architecture Builds
------------------------

The app Bastionary will build on multiple architectures to ensure compatibility with various run-time environments.

### Tag Scheme

| Architecture | Tag Name        | Tag Prefix |
| --- | --- | --- |
| `amd64`     | `latest-amd64`  | `docker/`     |
| `arm64`     | `latest-arm64`   | `docker/`     |
| `arm32`     | `latest-arm32`   | `docker/`     |
| `ppc64le`   | `latest-ppc64le` | `docker/`     |
| `s390x`     | `latest-s390x`   | `docker/`     |

### Cosign

The images are signed with cosign for secure image signing.

### SBOM

The build process will also generate a Software Bill of Materials (SBOM) for each architecture.

### Build Script

The build script for the project can be found in the `.github/workflows/` directory. The script uses a multi-stage build process to build the image.

### Build and Publish Process

To build and publish the images, run the following commands:

```bash
# Build the image
docker build -t ${TAG} .

# Sign the image with cosign
cosign sign -key cosign_private_key.txt -k backend.key -e sha256

# Push the image to the registry
docker push ${TAG}

### SBOM Generation

The SBOM can be generated with the following command:

```bash
# Generate the SBOM
bomtool generate -i ${TAG} -f docs/sbom.txt

### Example Use Cases

*   To build and publish an image for the `amd64` architecture, use the following command:
    ```bash
    # Build and publish the image for amd64 architecture
    docker build -t ${TAG}-amd64 .
    docker push ${TAG}-amd64
    ```
*   To generate the SBOM for the `amd64` architecture, use the following command:
    ```bash
    # Generate the SBOM for amd64 architecture
    bomtool generate -i ${TAG}-amd64 -f docs/sbom-amd64.txt
    ```

### Conclusion

The app Bastionary has a well-documented build and release process that ensures compatibility with various run-time environments. The use of multi-architecture builds, cosign, and SBOM generation ensure secure and transparent image release process.
