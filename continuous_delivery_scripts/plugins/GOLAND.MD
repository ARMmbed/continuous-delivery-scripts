# Golang plugin

This plugin is used for golang projects when `PROGRAMMING_LANGUAGE` is set to `golang`.

In order to work, `go > 1.18` is required.

## Release
The plugin leverages [goreleaser](https://goreleaser.com/) to package and release projects.
Therefore, a `.goreleaser.yml` file must be present in the go source directory i.e. where the mod file lies.

## Documentation
The plugin uses [doc2go](https://abhinav.github.io/doc2go) to generate the code reference documentation.

Set `MODULE_TO_DOCUMENT` to the Go module or package you want documented.
CDS uses `go.mod` and `go.work` to find the module and select the working
directory and package pattern for [doc2go](https://abhinav.github.io/doc2go).
`SOURCE_DIR` locates the project's Go source; it does not choose the
documentation target. For example:

```toml
[ProjectConfig]
PROJECT_ROOT = "."
SOURCE_DIR = "generator"
PROGRAMMING_LANGUAGE = "Golang"
MODULE_TO_DOCUMENT = "generator"
DOCUMENTATION_DEFAULT_OUTPUT_PATH = "local_docs"
DOCUMENTATION_GUIDES_DIR = "guides"
```

`MODULE_TO_DOCUMENT = "generator"` documents that module and its packages;
`"cli"` selects the CLI module instead, even when `SOURCE_DIR` is `generator`.
For duplicate module names, use a project-relative path such as `"tools/cli"`.
To document all modules in the project workspace, use `"."`. A full module
import path also selects all its packages. To target a package directory, use
its name or project-relative path, such as `"config"` or `"generator/config"`;
a package import path or an explicit Go package pattern also works.

Run `cd-generate-docs` to build the API pages alongside optional task guides;
see [the documentation guide](../../guides/generating-code-documentation.md).

## Source licence headers

Run `cd-license-files` to add or update copyright and SPDX headers in `.go`
files. The Go plugin writes the header with `//` comments and converts
existing block licence headers at the top of the file. This keeps the header
above `//go:build`: [`gofmt` moves build constraints](https://go.dev/src/go/printer/gobuild.go#L13)
above a preceding `/* ... */` comment, but leaves them below line comments.
See the [Go build constraints documentation](https://pkg.go.dev/cmd/go#hdr-Build_constraints)
for the directive's placement rules.

Through `generate_source_licence_header_special_settings()`, the plugin reuses
the output format from the built-in
[`licenseheaders` `proto` profile](https://github.com/johann-petrak/licenseheaders/blob/master/licenseheaders.py).
See the [licence-header guide](../../guides/licence-header-management.md) for
project configuration and CI usage.

## SPDX and third-party IP reporting

The Go plugin uses [go-licenses v2](https://github.com/google/go-licenses) to
discover the licences of packages imported by Go modules. It checks for a
usable `go-licenses` binary on `PATH` before installing
`github.com/google/go-licenses/v2@latest` with `go install`. The Go toolchain
must be available; an installed binary can also be located under `GOBIN` or
the first `GOPATH` entry's `bin` directory.

For licence and SPDX analysis, the plugin also runs `go mod download all` for
each detected Go module by default so callers do not need a separate dependency
prefetch step. If your environment already downloads dependencies and you want
to skip that work, use `--skip-dependency-download` on
`cd-check-licence-compliance` or `cd-generate-spdx`, or set
`SKIP_DEPENDENCY_DOWNLOAD_FOR_LICENSING = true` in configuration.

Set `PROGRAMMING_LANGUAGE = "golang"`, `PROJECT_NAME`, `PROJECT_ROOT` and
`SOURCE_DIR` in `[ProjectConfig]`. Put a `go.mod` under the source or project
root; `go.work` modules and nested Go modules are also considered. Supply
`FILE_LICENCE_IDENTIFIER` for the project licence and set `PROJECT_UUID`
and `[spdx]` namespace fields as explained in the
[SPDX configuration guide](../../DEVELOPMENT.md#spdx-document-identity).

With the project available, run:

```bash
mkdir -p licensing
cd-generate-spdx --output-dir licensing
```

For each module, the plugin runs `go-licenses report ./...` with a template
to collect dependency package names, versions, licence URLs and SPDX licence
names. The [go-licenses custom-template documentation](https://github.com/google/go-licenses/blob/master/README.md#reports-with-custom-templates)
defines the `Name`, `Version`, `LicenseURL` and `LicenseName` fields used by the
plugin; the default CSV report has no `Version` field. The metadata then enters
the **shared** SPDX writer, HTML/CSV/text/JSON
third-party IP report and accepted-licence policy used by other plugins.
To include the shared licence summary in release documentation, set
`GENERATE_LICENSING_SUMMARY_ON_RELEASE = true` in `[ProjectConfig]` (the default
is `false`).
The Go tool's own `check` policy is not used; configure
`ACCEPTED_THIRD_PARTY_LICENCES` and documented exceptions in
`PACKAGES_WITH_CHECKED_LICENCE` in `pyproject.toml` instead. Unknown licences
remain unknown so that the shared audit can flag them. The report reflects
dependencies built for the current Go environment and excludes test-only
imports unless the Go tool is invoked separately with `--include_tests`.
