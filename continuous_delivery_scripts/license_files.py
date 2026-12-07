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
import re
import subprocess
import sys
import tempfile
from datetime import datetime
from continuous_delivery_scripts.utils.configuration import configuration, ConfigurationVariable
from continuous_delivery_scripts.utils.logging import set_log_level, log_exception
from continuous_delivery_scripts.utils.python.python_helpers import flatten_dictionary
from continuous_delivery_scripts.language_specifics import get_language_specifics
from pathlib import Path

logger = logging.getLogger(__name__)

FILES_TO_IGNORE = ["*.yml", "*.yaml", "SKILL.md", "**/SKILL.md"]
ADDITIONAL_EXTENSIONS = ["python=.toml"]

# Go's printer moves build constraints above block comments, but leaves them
# below line-comment headers: https://go.dev/src/go/printer/gobuild.go#L13
GO_HEADER_SETTINGS = {
    "go": {
        "extensions": [".go"],
        "keepFirst": None,
        "blockCommentStartPattern": r"^\s*/\*",
        "blockCommentEndPattern": r"\*/\s*$",
        "lineCommentStartPattern": r"^\s*//(?!\s*(?:go:|\+build\b|Code generated\b))",
        "lineCommentEndPattern": None,
        "headerStartLine": None,
        "headerEndLine": None,
        "headerLinePrefix": "// ",
        "headerLineSuffix": None,
    }
}

GO_HEADER_WITHOUT_SEPARATOR = re.compile(
    rb"^(?P<header>(?:[ \t]*\r?\n)*// Copyright[^\r\n]*\r?\n"
    rb"// SPDX-License-Identifier:[^\r\n]*(?P<newline>\r?\n))(?=[ \t]*\S)"
)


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
    if not get_language_specifics().can_add_licence_headers():
        return
    template_string = get_language_specifics().generate_source_licence_header_template()
    with tempfile.TemporaryDirectory() as directory:
        template_file_path = Path(directory) / "licence.tmpl"
        template_file_path.write_text(template_string, encoding="utf8")
        copyright_config = get_tool_config(template_file_path, src)
        non_go_config = {
            **copyright_config,
            "additional-extensions": ADDITIONAL_EXTENSIONS,
            "exclude": [*FILES_TO_IGNORE, "*.go"],
        }
        _call_licensehearders(non_go_config, verbose_count)

        # --settings replaces the built-in settings, so apply it only to Go.
        settings_path = Path(directory) / "go-settings.json"
        settings_path.write_text(json.dumps(GO_HEADER_SETTINGS), encoding="utf8")
        go_config = dict(copyright_config, settings=settings_path)
        _call_licensehearders(go_config, verbose_count)

    # Separate the header from build tags and package documentation. The
    # settings cannot add a blank line only when one is missing.
    for source in src.rglob("*.go"):
        if source.suffix == ".go" and source.is_file():
            contents = source.read_bytes()
            separated, substitutions = GO_HEADER_WITHOUT_SEPARATOR.subn(rb"\g<header>\g<newline>", contents, count=1)
            if substitutions:
                source.write_bytes(separated)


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
