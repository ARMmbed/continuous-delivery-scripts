# Apply copyright and source licence headers

## Problem and when to use it

Use `cd-license-files` to add or update licence and copyright notices on
project source files according to the configured organisation and language
plugin. Run it when creating files or before release so source notices remain
consistent. It is distinct from auditing the licences of *dependencies*.

## Inputs and example

Set `PROGRAMMING_LANGUAGE`, `ORGANISATION`, `COPYRIGHT_START_DATE` and the
licence identifier in `pyproject.toml`. The plugin must support source header
generation:

```bash
cd-license-files
```

Review the resulting source-file changes before committing. The command
skips a project whose language plugin does not support licence headers. See
the [plugin guides](https://github.com/ARMmbed/continuous-delivery-scripts/tree/main/continuous_delivery_scripts/plugins)
for language-specific templates and support.

## Plugin-specific settings

A language plugin can override fields in a built-in `licenseheaders` profile
by implementing `generate_source_licence_header_special_settings()`. Return
a dictionary keyed by profile name (for example, `go`), with only the
settings that should change. `cd-license-files` merges those overrides into
the built-in profiles. The default hook returns an empty dictionary and
uses the tool's defaults. Selecting the plugin with `PROGRAMMING_LANGUAGE`
applies its overrides automatically.

## Output

Source-file copyright and SPDX notices are applied or refreshed in the Git
checkout. For dependency licence reporting instead, see
[the TPIP guide](third-party-ip-reporting.md).

In projects configured with the `golang` plugin, `.go` files use `//` for
their licence headers.
[`gofmt`'s build-constraint placement](https://go.dev/src/go/printer/gobuild.go#L13)
moves a `//go:build` directive above a preceding `/* ... */` comment. Line
comments let the licence remain first and the build directive remain valid
and formatted. See the [Go build constraints documentation](https://pkg.go.dev/cmd/go#hdr-Build_constraints)
for the directive's placement rules. Through the settings hook, the Go plugin
reuses the output format of the built-in
[`licenseheaders` `proto` profile](https://github.com/johann-petrak/licenseheaders/blob/master/licenseheaders.py)
while still recognising existing top-of-file block licence headers so they
can be replaced.

## GitHub Actions example

After checkout and installation:

```yaml
- run: cd-license-files
- run: git diff --check
```

Related command: [`cd-generate-spdx`](generating-an-spdx-sbom.md).
