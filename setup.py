#
# Copyright (C) 2020-2026 Arm Limited or its affiliates and Contributors. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
#
"""Package definition for PyPI."""

import os

from setuptools import find_packages, setup

PROJECT_SLUG = "continuous-delivery-scripts"
SOURCE_DIR = "continuous_delivery_scripts"
__version__ = None

repository_dir = os.path.dirname(__file__)

# Read package version, this will set the variable `__version__` to the current version.
with open(os.path.join(repository_dir, SOURCE_DIR, "_version.py"), encoding="utf8") as fh:
    exec(fh.read())

# Use readme needed as long description in PyPI
with open(os.path.join(repository_dir, "README.md"), encoding="utf8") as fh:
    long_description = fh.read()

setup(
    author="Arm",
    author_email="adrien.cabarbaye@arm.com",
    classifiers=[
        "Intended Audience :: Developers",
        "Programming Language :: Python",
        "Programming Language :: Python :: 3 :: Only",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "Programming Language :: Python :: 3.14",
        "Topic :: Software Development :: Build Tools",
        "Topic :: Software Development :: Documentation",
        "Topic :: Software Development :: Version Control :: Git",
    ],
    description="Git-based CI/CD tools for releases, changelogs, SPDX SBOMs and licence reporting",
    entry_points={
        "console_scripts": [
            f"cd-assert-news={SOURCE_DIR}.assert_news:main",
            f"cd-generate-news={SOURCE_DIR}.generate_news:main",
            f"cd-determine-version={SOURCE_DIR}.get_version:main",
            f"cd-create-news-file={SOURCE_DIR}.create_news_file:main",
            f"cd-generate-docs={SOURCE_DIR}.generate_docs:main",
            f"cd-tag-and-release={SOURCE_DIR}.tag_and_release:main",
            f"cd-get-config={SOURCE_DIR}.get_config:main",
            f"cd-check-project-config={SOURCE_DIR}.check_project_config:main",
            f"cd-license-files={SOURCE_DIR}.license_files:main",
            f"cd-sync-project-licence={SOURCE_DIR}.sync_project_licence:main",
            f"cd-describe-licence-obligations={SOURCE_DIR}.describe_licence_obligations:main",
            f"cd-generate-spdx={SOURCE_DIR}.report_third_party_ip:main",
            f"cd-check-licence-compliance={SOURCE_DIR}.check_licence_compliance:main",
            f"cd-detect-secrets={SOURCE_DIR}.detect_secrets:main",
            f"cd-record-secrets={SOURCE_DIR}.update_secrets_registry:main",
        ]
    },
    keywords=[
        "ci-cd",
        "release-automation",
        "semantic-versioning",
        "changelog",
        "spdx",
        "sbom",
        "openchain",
        "third-party-ip",
        "tpip",
        "licence-compliance",
        "copyright",
        "python",
        "git",
    ],
    include_package_data=True,
    install_requires=[
        "setuptools",
        "gitpython",
        "towncrier==26.9.0",
        "pyautoversion~=1.2.0",
        # FIXME change when https://github.com/pdoc3/pdoc/issues/299 is fixed
        "pdoc3==0.11.6",
        "toml",
        "semver~=2.13.0",
        "python-dotenv",
        "twine",
        "boto3",
        "detect-secrets[gibberish]==1.5.0",
        "packaging",
        "licenseheaders>=0.8.7,<0.8.9",
        "spdx-tools==0.8.5",
        "license-expression",
        "wcmatch",
        "jellyfish",
        "jinja2>=3,<4",
        "Markdown>=3.7,<4",
        "dataclasses; python_version<'3.7'",
    ],
    license="Apache-2.0",
    long_description_content_type="text/markdown",
    long_description=long_description,
    name=PROJECT_SLUG,
    packages=find_packages(include=[SOURCE_DIR, f"{SOURCE_DIR}.*"]),
    package_data={
        SOURCE_DIR: ["templates/*.jinja2"],
        f"{SOURCE_DIR}.spdx_report": ["templates/*.jinja2", "data/*.toml"],
    },
    python_requires=">=3.10,<4",
    url=f"https://github.com/ARMmbed/{PROJECT_SLUG}",
    project_urls={
        "Documentation": "https://armmbed.github.io/continuous-delivery-scripts/",
        "Source": f"https://github.com/ARMmbed/{PROJECT_SLUG}",
        "Changelog": f"https://github.com/ARMmbed/{PROJECT_SLUG}/blob/main/CHANGELOG.md",
        "Issues": f"https://github.com/ARMmbed/{PROJECT_SLUG}/issues",
    },
    version=__version__,
)
