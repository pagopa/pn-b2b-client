# Xray preview

From `tools/generators/xray`:

```bash
python3 -m pip install -r requirements.txt
python3 preview.py tests/fixtures/manual.gherkin
```

For a human-readable comparison of the three screenshot examples, from the
repository root run:

```bash
python3 tools/generators/xray/preview.py tools/generators/xray/tests/fixtures/manual.gherkin \
  --format review \
  --reference tools/generators/xray/tests/fixtures/jira_screenshot_reference.json
```

The report prints the original Gherkin beside the proposed Xray Action, Data,
and Expected Result fields. `MATCH` means exact equality with the manually
transcribed reference JSON; a difference exits with status 1. Screenshot text
with obscured accents was interpreted, and issue titles and keys were not
visible. Review the transcription against Jira before treating it as approved.
An example of the rendered report is versioned at
[`docs/pst/xray-conversion-review.md`](../../../docs/pst/xray-conversion-review.md).

The single-file command reads exactly one `.feature` file and prints JSON. It creates no Jira items. Only scenarios carrying the exact `@manual` tag and at least one `@work-item:QA-<number>` tag are selected. The work-item tag may be on the scenario or feature, as in the PST generator; a feature-level `@manual` tag does not select every scenario. Tags such as `@manual-archiving-eservice` do not match. Automatic and manual scenarios may coexist in the same feature. A selected scenario must have an ID in square brackets in its title, as required by the PST generator. Duplicate IDs within the same QA Epic and feature are rejected. For each QA Epic represented by selected scenarios, the single-file preview prints a Test Set named after the feature and one Test per matching scenario. A scenario tagged with multiple QA Epics appears in each corresponding group. `qa_epic` is grouping metadata for the preview. Each Test has Test Type `Manual`, a summary prefixed by its scenario ID, and its original `gherkin` text for review.

To collect all selected scenarios for an active release QA Epic, from the repository root run:

```bash
python3 tools/generators/xray/preview.py --release-repo . --qa-epic QA-123 \
  --source-repo qe_suit=/Users/francesco.sinopoli/Projects/qe_suit --format review
```

Omit `--qa-epic` to preview every active QA Epic. The command reads the in-progress release YAML and the configured source branches using the PST collector's version and conflict rules. It reads the exact selected Git commit for each feature, combines manual scenarios across files and repositories into one preview Set per Epic, and prints repository, path and commit for each Test. The release preview uses a provisional `Test manuali QA-123` title. It performs no Jira lookup or write. A duplicate scenario ID with divergent content stops collection.

Before collecting, the release preview validates every feature containing `@manual` in the selected branch heads. It stops on missing IDs or QA Epic tags, unsupported manual Gherkin, and steps that cannot be mapped without losing information. The review format shows source Gherkin beside each proposed Xray field; it is intended for human validation before Jira integration.

After this workflow change is merged into `develop`, `Generate PST` will also run the Xray preview on Draft PR pushes. It will write `xray_QA-123.md` to the existing `pst-output` branch and upload it with the PST artifact. The report lists the triggering PR commit and the exact Git commit used for each Test. A run for an older branch head fails and writes an error report instead of presenting stale conversion as current. The `qe_suit` dispatch passes its PR branch and commit to the same workflow. No Jira API is called.

The single-file preview still shows a feature-titled Test Set as a temporary representation. The agreed synchronization model is **one Jira Test Set per QA Epic**, found by Jira project, issue type `Test Set`, and label `QA-<number>`. All selected scenarios from every relevant feature in that Epic will share the Set. The Jira lookup is not implemented yet. A replacement run must collect the complete Epic before removing its previously generated Tests.

For this first version, manual cases must be plain `Scenario` blocks directly under the `Feature`. Put their setup in `Given` steps inside each scenario. A feature containing a manual scenario cannot have a `Background`; `Scenario Outline`, `Examples`, and manual scenarios inside `Rule` are rejected with an error. Automatic scenarios may still use those Gherkin constructs in features without manual cases. The parser does not silently omit unsupported manual content.

A `Given/When/Then` sequence becomes an Xray-style step like the existing Jira example: `When` is Action, preceding `Given` clauses are Data, and `Then` clauses are Expected Result. A following `And` extends the current field; another `When` begins another step. Tables and DocStrings are retained in Data. This mapping is a draft for team review, not an Xray API payload.

This is a preview, not yet a Jira/Xray API payload. Before integration, confirm whether the Jira instance uses Xray Cloud or Server/Data Center, the target project and required fields, and where to retain the source Gherkin on the Test.

## Generate Xray

Generate PST calls the Xray workflow for PR changes and closures. To sync one Epic from the
GitHub UI, open **Actions → Generate Xray → Run workflow**, select `develop`
and enter the QE Epic key, for example `QA-123`.

The generator reads each in-progress release manifest. If the Epic's branch
has an open PR targeting `develop`, it reads that branch and prefixes the Test
Set and Test summaries with `[DRAFT]`. Once the PR closes, the next run reads
`develop` and removes the prefix from the same issues. Each successful run logs
the source branch and commit. Releases in `execution` are frozen.

The Test Set is found by Jira project, issue type and Epic label. Generated
Tests are matched by Epic label and a label derived from the stable scenario ID.
Removed scenarios are detached from the generated Test Set. Their Jira issues
and history are retained, and manually added Test Set members are preserved.

Configure `XRAY_CLIENT_ID` and `XRAY_CLIENT_SECRET`, the existing
`JIRA_CLOUD_ID` variable and `JIRA_API_TOKEN` secret, and `QE_SUIT_TOKEN` with
read access to the contents and pull requests of `pagopa/qe_suit`. The Jira
identity needs permission to find and edit QA issues.
