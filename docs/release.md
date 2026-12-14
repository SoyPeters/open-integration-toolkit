# Publishing a package

The release workflow is deliberately manual. It builds and tests the package again before uploading distributions. A pull request that touches release configuration runs only the build job. No publication is triggered by a push or pull request.

## One-time setup by the maintainer

1. Create and verify a personal PyPI account and enable two-factor authentication.
2. In GitHub repository settings, create the environment named **pypi**. Restrict deployment to the main branch and configure required reviewer approval if practical.
3. On PyPI, go to account settings > Publishing and add a pending trusted publisher for this new package. Use:
   - PyPI project name: open-integration-toolkit
   - Owner: SoyPeters
   - Repository name: open-integration-toolkit
   - Workflow name: release.yml
   - Environment name: pypi
4. Confirm that the package name is available. A pending publisher does not reserve the name until the first successful publication.

No PyPI password or API token belongs in the repository or chat.

## Releasing

Review the code, version, changelog, and successful checks on main. In GitHub Actions, select Publish package, choose Run workflow on main, and enter the exact version from pyproject.toml. Approve the environment deployment if required. Do not rerun a successful publication of the same version: published PyPI versions cannot be overwritten. If the run fails, inspect logs and confirm whether either distribution was uploaded before retrying.

After success, verify the package page and install it in a fresh virtual environment. Create a GitHub release with matching version notes and link to the published package. Only then update documentation to claim PyPI availability.

Official setup: https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/
