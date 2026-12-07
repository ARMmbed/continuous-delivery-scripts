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
a dictionary keyed by profile name, with only the settings that should
change. See the upstream [`licenseheaders` settings reference](https://github.com/johann-petrak/licenseheaders/blob/master/default-type-settings.json)
for profile names and fields, including comment prefixes and the patterns
used to recognise existing headers. `cd-license-files` merges the overrides
into the built-in profiles. The default hook returns an empty dictionary,
so the tool uses its defaults.

A plugin can also define different header text by overriding
`generate_source_licence_header_template()`. The default template contains
a copyright notice and an SPDX licence identifier. A custom template can
use variables such as `${owner}` and `${years}`; see the upstream
[`licenseheaders` template documentation](https://github.com/johann-petrak/licenseheaders#template-names-and-files).
The template supplies the text, and the profile formats it as comments.
Selecting the plugin with `PROGRAMMING_LANGUAGE` applies its template and
settings automatically.

## Output

Source-file copyright and SPDX notices are applied or refreshed in the Git
checkout. For dependency licence reporting instead, see
[the TPIP guide](third-party-ip-reporting.md).

## GitHub Actions example

After checkout and installation:

```yaml
- run: cd-license-files
- run: git diff --check
```

Related command: [`cd-generate-spdx`](generating-an-spdx-sbom.md).
