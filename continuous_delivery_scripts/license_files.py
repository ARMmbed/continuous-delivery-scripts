#
# Copyright (C) 2020-2026 Arm Limited or its affiliates and Contributors. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
#
"""Apply copyright and licensing to all source files present in a project.

This is to comply with OpenChain certification;
https://github.com/OpenChain-Project/Curriculum/blob/master/guides/reusing_software.md#2-include-a-copyright-notice-and-license-in-each-file
"""

import argparse
import json
import logging
import os
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Dict

from licenseheaders import TYPE_SETTINGS

from continuous_delivery_scripts.utils.configuration import configuration, ConfigurationVariable
from continuous_delivery_scripts.utils.logging import set_log_level, log_exception
from continuous_delivery_scripts.utils.python.python_helpers import flatten_dictionary
from continuous_delivery_scripts.language_specifics import get_language_specifics

logger = logging.getLogger(__name__)

FILES_TO_IGNORE = ["*.yml", "*.yaml", "SKILL.md", "**/SKILL.md"]
ADDITIONAL_EXTENSIONS = ["python=.toml"]


def insert_licence_header(verbose_count: int) -> None:
    """Inserts a copyright notice at the top of every source file of the current project.

    Wrapper over the [licenseheaders tool](https://github.com/johann-petrak/licenseheaders).
    """
    # copyright (https://github.com/knipknap/copyright) was first considered but
    # comprises quite a few bugs and does not seem active anymore.
    add_licence_header(verbose_count, Path(configuration.get_value(ConfigurationVariable.PROJECT_ROOT)))


def add_licence_header(verbose_count: int, src: Path) -> None:
    """Puts a copyright notice at the top of every source file.

    Wrapper over the [licenseheaders tool](https://github.com/johann-petrak/licenseheaders).
    """
    # copyright (https://github.com/knipknap/copyright) was first considered but
    # comprises quite a few bugs and does not seem active anymore.
    language = get_language_specifics()
    if not language.can_add_licence_headers():
        return
    template_string = language.generate_source_licence_header_template()
    special_settings = language.generate_source_licence_header_special_settings()
    with tempfile.TemporaryDirectory() as directory:
        template_file_path = Path(directory) / "licence.tmpl"
        template_file_path.write_text(template_string, encoding="utf8")
        copyright_config = get_tool_config(template_file_path, src)
        if special_settings:
            settings_path = Path(directory) / "licenseheaders.json"
            _write_licenseheaders_settings(settings_path, special_settings)
            copyright_config["settings"] = settings_path
        _call_licensehearders(copyright_config, verbose_count)
    _normalise_markdown_copyright_spacing(src)


def _normalise_markdown_copyright_spacing(src: Path) -> None:
    """Separates a leading Markdown copyright comment from the document body."""
    for path in src.rglob("*.md"):
        if not path.is_file() or not os.access(path, os.W_OK):
            continue
        content = path.read_bytes()
        header, closing, body = content.partition(b"-->")
        if not header.startswith(b"<!--") or b"copyright" not in header.lower() or not closing:
            continue
        newline = b"\r\n" if body.startswith(b"\r\n") else b"\n"
        if not body.startswith(newline) or body == newline or body.startswith(newline * 2):
            continue
        path.write_bytes(header + closing + newline + body)


def _write_licenseheaders_settings(path: Path, overrides: Dict[str, dict]) -> None:
    """Write the built-in licenseheaders profiles with the project's overrides."""
    # --settings replaces the full profile table, including compiled patterns.
    settings = {
        language: {key: getattr(value, "pattern", value) for key, value in profile.items()}
        for language, profile in TYPE_SETTINGS.items()
    }
    for file_type, overrides_for_type in overrides.items():
        settings[file_type].update(overrides_for_type)
    path.write_text(json.dumps(settings), encoding="utf8")


def _call_licensehearders(config: dict, verbose_count: int) -> None:
    """Runs licenseheaders tool."""
    args = ["licenseheaders"]
    args_dict = {f"--{k}": v for (k, v) in config.items()}
    args.extend(flatten_dictionary(args_dict))
    if verbose_count > 0:
        args.append(f"-{''.join(['v'] * verbose_count)}")
    subprocess.check_call([str(arg) for arg in args])


def _determines_copyright_dates() -> str:
    """Determines the years the copyright is in use for."""
    this_year = datetime.now().year
    copyright_start_date = configuration.get_value(ConfigurationVariable.COPYRIGHT_START_DATE)
    return _to_copyright_date_string(copyright_start_date, this_year)


def _to_copyright_date_string(start: int, current: int) -> str:
    return f"{current}" if current == start else f"{start}-{current}"


def get_tool_config(template_file: Path, src: Path) -> dict:
    """Gets the configuration for licenseheaders."""
    copyright_dates = _determines_copyright_dates()
    return {
        "owner": configuration.get_value(ConfigurationVariable.ORGANISATION),
        "dir": src,
        "projname": configuration.get_value(ConfigurationVariable.PROJECT_NAME),
        "tmpl": str(template_file),
        "years": copyright_dates,
        "additional-extensions": ADDITIONAL_EXTENSIONS,
        "exclude": FILES_TO_IGNORE,
    }


def main() -> int:
    """Creates a CLI."""
    parser = argparse.ArgumentParser(description="Adds licence header to every source file of a project.")
    parser.add_argument("-v", "--verbose", action="count", default=0, help="Verbosity, by default errors are reported.")
    args = parser.parse_args()
    set_log_level(args.verbose)
    try:
        insert_licence_header(args.verbose)
    except Exception as e:
        log_exception(logger, e)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
