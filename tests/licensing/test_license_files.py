#
# Copyright (C) 2020-2026 Arm Limited or its affiliates and Contributors. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
#
import os
import stat
import unittest
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree

from datetime import datetime

from continuous_delivery_scripts.license_files import (
    _to_copyright_date_string,
    add_licence_header,
    get_tool_config,
)
from continuous_delivery_scripts.plugins.golang import Go
from continuous_delivery_scripts.utils.filesystem_helpers import TemporaryDirectory
from continuous_delivery_scripts.utils.configuration import configuration, ConfigurationVariable


class TestLicenceHeader(unittest.TestCase):
    def test_markdown_header_insertion_skips_directories(self):
        with TemporaryDirectory() as directory:
            markdown_directory = directory / "directory.md"
            markdown_directory.mkdir()
            source = markdown_directory / "README.md"
            source.write_text("# Heading\n", encoding="utf8")

            add_licence_header(0, directory)

            self.assertTrue(markdown_directory.is_dir())
            self.assertTrue(source.read_text(encoding="utf8").endswith("-->\n\n# Heading\n"))

    def test_markdown_header_insertion_skips_unwritable_files(self):
        with TemporaryDirectory() as directory:
            source = directory / "README.md"
            content = b"<!-- Copyright -->\n# Heading\n"
            source.write_bytes(content)

            permissions = stat.S_IMODE(source.stat().st_mode)
            source.chmod(permissions & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))
            try:
                if os.access(source, os.W_OK):
                    self.skipTest("Current user can write to read-only files")
                add_licence_header(0, directory)
            finally:
                source.chmod(permissions)

            self.assertEqual(content, source.read_bytes())

    def test_markdown_copyright_spacing_after_header_insertion(self):
        notice = b"<!--\nCopyright (C) 2020 Arm Limited\nSPDX-License-Identifier: Apache-2.0\n-->\n"
        for newline in (b"\n", b"\r\n"):
            for header in (b"", notice):
                with self.subTest(newline=newline, header=header), TemporaryDirectory() as directory:
                    source = directory / "README.md"
                    body = b"# Heading\n\nText with trailing spaces.  \n<!-- Copyright in body -->\nUnchanged."
                    source.write_bytes((header + body).replace(b"\n", newline))

                    add_licence_header(0, directory)
                    content = source.read_bytes()
                    header, closing, remainder = content.partition(b"-->")
                    self.assertIn(b"Copyright (C)", header)
                    self.assertIn(b"SPDX-License-Identifier: Apache-2.0", header)
                    self.assertEqual(b"-->", closing)
                    # licenseheaders rewrites files using the platform's line endings.
                    self.assertEqual((b"\n\n" + body).replace(b"\n", os.linesep.encode()), remainder)

    def test_html_licence_headers_keep_the_existing_spacing(self):
        with TemporaryDirectory() as directory:
            source = directory / "example.html"
            source.write_text("<p>Not Markdown</p>\n", encoding="utf8")

            add_licence_header(0, directory)

            self.assertTrue(source.read_text(encoding="utf8").endswith("-->\n<p>Not Markdown</p>\n"))

    def test_xml_licence_headers_preserve_well_formed_xml(self):
        declaration = '<?xml version="1.0"?>\n'
        malformed_header = "<!--\n-- Copyright (C) 2020 Example\n-- SPDX-License-Identifier: Apache-2.0\n-->\n"

        for header in ("", malformed_header):
            with self.subTest(header=header), TemporaryDirectory() as directory:
                source = directory / "example.xml"
                source.write_text(declaration + header + "<root><item>Example</item></root>\n", encoding="utf8")

                add_licence_header(0, directory)
                content = source.read_text(encoding="utf8")
                self.assertTrue(content.startswith(declaration + "<!--\n"))
                self.assertEqual(1, content.count("SPDX-License-Identifier: Apache-2.0"))
                self.assertEqual("Example", ElementTree.fromstring(content).findtext("item"))

                add_licence_header(0, directory)
                self.assertEqual(content, source.read_text(encoding="utf8"))

    def test_skill_markdown_files_are_excluded_from_licence_header_insertion(self):
        with TemporaryDirectory() as directory:
            skill_file = directory / "nested" / "SKILL.md"
            skill_file.parent.mkdir()
            contents = "---\nname: Example skill\n---\n\nBody\n"
            skill_file.write_text(contents, encoding="utf8")

            add_licence_header(0, directory)

            self.assertEqual(contents, skill_file.read_text(encoding="utf8"))

    def test_other_markdown_files_still_receive_licence_headers(self):
        with TemporaryDirectory() as directory:
            markdown_file = directory / "guide.md"
            markdown_file.write_text("# Guide\n", encoding="utf8")

            add_licence_header(0, directory)

            contents = markdown_file.read_text(encoding="utf8")
            self.assertIn("SPDX-License-Identifier: Apache-2.0", contents)
            self.assertNotEqual("# Guide\n", contents)

    def test_skill_markdown_filename_is_present_in_licenseheaders_excludes(self):
        config = get_tool_config(Path("template.tmpl"), Path("src"))

        self.assertIn("SKILL.md", config["exclude"])
        self.assertIn("**/SKILL.md", config["exclude"])

    def test_go_licence_headers_use_line_comments_and_preserve_build_constraints(self):
        existing_block_header = "/*\n * Copyright (C) 2020 Example\n * SPDX-License-Identifier: Apache-2.0\n */\n\n"
        existing_line_header = "// Copyright (C) 2020 Example\n// SPDX-License-Identifier: Apache-2.0\n"
        build_constraints = "//go:build integration\n// +build integration\n\n"
        package = "// Package example demonstrates header insertion.\npackage example\n"
        cases = (
            ("new.go", "", package, "\n" + package),
            ("tagged.go", "", build_constraints + package, build_constraints + package),
            ("old.go", existing_block_header, build_constraints + package, "\n" + build_constraints + package),
            ("line.go", existing_line_header, build_constraints + package, build_constraints + package),
        )

        with TemporaryDirectory() as directory, patch(
            "continuous_delivery_scripts.license_files.get_language_specifics", return_value=Go()
        ):
            for filename, header, body, _ in cases:
                (directory / filename).write_text(header + body, encoding="utf8")

            add_licence_header(0, directory)

            for filename, _, _, expected_body in cases:
                with self.subTest(filename=filename):
                    contents = (directory / filename).read_text(encoding="utf8")
                    copyright_line, spdx_line, body = contents.split("\n", 2)
                    self.assertTrue(copyright_line.startswith("// Copyright (C) "))
                    self.assertEqual("// SPDX-License-Identifier: Apache-2.0", spdx_line)
                    self.assertEqual(expected_body, body)

            first_pass = {file: file.read_bytes() for file in directory.glob("*.go")}
            add_licence_header(0, directory)
            self.assertEqual(first_pass, {file: file.read_bytes() for file in directory.glob("*.go")})

    def test_c_licence_headers_still_use_block_comments(self):
        with TemporaryDirectory() as directory, patch(
            "continuous_delivery_scripts.license_files.get_language_specifics", return_value=Go()
        ):
            source = directory / "example.c"
            source.write_text("int example;\n", encoding="utf8")

            add_licence_header(0, directory)

            self.assertTrue(source.read_text(encoding="utf8").startswith("/*\n * Copyright (C) "))

    def test_skill_markdown_with_copyright_is_excluded_from_licence_header_insertion(self):
        with TemporaryDirectory() as directory:
            source = directory / "SKILL.md"
            contents = b"<!-- Copyright -->\n# Heading\n"
            source.write_bytes(contents)

            add_licence_header(0, directory)

            self.assertEqual(contents, source.read_bytes())

    def test_proprietary_header_uses_spdx_licence_reference(self):
        get_value = configuration.get_value
        with TemporaryDirectory() as directory, patch.object(
            configuration,
            "get_value",
            side_effect=lambda key: (
                "proprietary" if key == ConfigurationVariable.FILE_LICENCE_IDENTIFIER else get_value(key)
            ),
        ):
            source = directory / "example.java"
            source.write_text("class Example {}\n", encoding="utf8")
            add_licence_header(0, directory)
            header = source.read_text(encoding="utf8")

        self.assertIn("SPDX-License-Identifier: LicenseRef-Proprietary", header)
        self.assertNotIn("SPDX-License-Identifier: proprietary", header)

    def test_copyright_dates(self):
        self.assertEqual("2020", _to_copyright_date_string(2020, 2020))
        self.assertEqual("2020-2021", _to_copyright_date_string(2020, 2021))
        this_year = datetime.now().year
        self.assertEqual(str(this_year), _to_copyright_date_string(this_year, this_year))

    def test_add_licence_header(self):
        with TemporaryDirectory() as testDir:
            test_filepath = testDir.joinpath("test.java")
            test_filepath.touch()
            file_content = []
            with open(test_filepath, "r", encoding="utf-8") as test_file:
                file_content = test_file.readlines()
            self.assertTrue(len(file_content) == 0)
            add_licence_header(3, test_filepath.parent)
            with open(test_filepath, "r", encoding="utf-8") as test_file:
                file_content = test_file.readlines()
                print(file_content)
            self.assertFalse(len(file_content) == 0)
