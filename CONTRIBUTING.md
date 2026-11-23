# Contributing

## Daily development

Push to `main` as usual. Pushes to `main` do not build or publish a container image.

## Publish a release

The container image is built by GitHub Actions (`.github/workflows/docker-publish.yml`) and published to the GitHub Container Registry as `ghcr.io/kiksen/opnp4netbox`. The build starts only when a tag that begins with `v` is pushed.

1. Make sure everything is committed and pushed to `main`.
2. Create the tag on the commit that should be released:

   ```bash
   git tag v1.2.3
   ```

3. Push the tag:

   ```bash
   git push --tags
   ```

4. Watch the run in the **Actions** tab of the repository.

The tag `v1.2.3` produces the image tags `1.2.3`, `1.2` and `latest`. Use semantic versioning (`vMAJOR.MINOR.PATCH`).

### Rebuild or correct a release

A tag must not be moved after publishing. If a release is broken, fix the problem on `main` and publish a new patch version, for example `v1.2.4`. The workflow can also be started by hand from the Actions tab (`workflow_dispatch`); that run publishes the `latest` tag only.

### First release only

A new package on the GitHub Container Registry is private. After the first run, open the package settings (GitHub profile, Packages, `opnp4netbox`, Package settings) and change the visibility to **Public**. Afterwards users can pull the image without logging in.
