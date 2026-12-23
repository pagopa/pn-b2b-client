# Xray manual tests

## Preview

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

The release preview and synchronization use the same [scenario selection rules](../pst/README.md#raccolta-trasversale-per-scenario) as PST. The preview validates manual scenarios for the requested Epic on its primary sources and only additions or changes relative to the merge base with `develop` on secondary branches. It stops on missing IDs or QA Epic tags, unsupported manual Gherkin, and steps that cannot be mapped without losing information. The review format shows source Gherkin beside each proposed Xray field; it is intended for human validation before Jira integration.

**Generate PST** runs `validate_release.py` without writing conversion files.
The Job Summary lists the number of Epics examined, Epics with manual tests,
manual tests, steps and failures. Only failures include per-Epic details.
A stale triggering commit or a changed source snapshot stops synchronization.
Content errors exclude only affected Epics from the explicit list passed to sync.
A missing work-item tag on a secondary PR is reported against its primary Epic.
If ambiguous input could remove an existing Test, sync stops before modifying that Epic.
The workflow removes legacy `xray_QA-<number>.md` reports from the root of
`pst-output` and uploads only PST documents as artifacts. The local
`preview.py` commands remain available for diagnosis.

For this first version, manual cases must be plain `Scenario` blocks directly under the `Feature`. Put their setup in `Given` steps inside each scenario. A feature containing a manual scenario cannot have a `Background`; `Scenario Outline`, `Examples`, and manual scenarios inside `Rule` are rejected with an error. Automatic scenarios may still use those Gherkin constructs in features without manual cases. The parser does not silently omit unsupported manual content.

Each manual scenario remains one Test. Multiple `Given` clauses appear as bullets
in **Data**. A `When` starts a new **Action**. Following `And` or `But` clauses
form a bullet list with that action. Single clauses remain plain text.
The first `Then` supplies the **Expected Result** for that action. Each additional
`Then`, `And` or `But` in the assertion block gets a separate step with `-` in
**Action** and **Data**. Without a preceding action, the first check uses `-`
for **Action** and retains any setup. A scenario with only preconditions fails
validation. Tables and
DocStrings follow their step's conversion rules.

## Generate Xray

Once these workflows are merged into `pn-b2b-client/develop` and the credentials
below are configured, **Generate Xray** syncs manual Tests in Xray Cloud and
updates their Jira issues in project `QA`. It can be started from **Actions →
Generate Xray → Run workflow** on `develop` with one QE Epic key, for example
`QA-123`. **Generate PST** also calls it when a same-repository PR opens, reopens,
updates or merges into `develop`. The automatic
sync starts after PST generation and Xray validation succeed. It aborts before
writing if the checkout or source revisions differ from the validated snapshot.

Automatic Xray synchronization from `qe_suit` requires the companion update
to its dispatch workflow on `qe_suit/develop`. The dispatch must identify
`qe_suit` as the source and include PR closure events. The previous dispatch
invokes Generate PST without identifying its source.

Synchronization skips work items planned without a branch (all three Git fields omitted).
An explicit QA key for such an activity also skips synchronization. Existing Tests and Sets are preserved.

Synchronization processes releases in `in-progress`. Releases in `execution`
are frozen. It uses the same configured release sources as PST and selects
scenarios by Epic. A source with an open PR targeting `develop` uses the PR
branch. Otherwise it uses `develop`. When an Epic's own branch has an open PR,
or a collected Test comes from another open PR branch, the Test Set gets the
`[DRAFT]` prefix. For a work item with `repos`, the Set also stays in draft until a merged
PR for the configured branch is included in the pinned `develop` commit in **each** repository.
An absent PR or a PR closed without merging does not count as a merge.
Individual Tests get that prefix only for new or changed
manual scenarios compared with `develop` (same Epic and ID, title and converted
steps). A PR that changes B leaves A and C alone, even in the same file.
After merge, B loses the prefix once its definition is integrated.

The generator stores per-issue fingerprints of the scenario ID, title,
converted steps, Product and draft flag in the Test Set's Jira issue property
`qe-xray-sources-v1`. The Jira account must be able to read and write it.
Snapshots up to 32,768 serialized bytes use the original inline format.
Larger snapshots use bounded properties in two alternating slots. The
generator checks block capacity before modifying Tests, publishes the index
only after writing all blocks, and verifies the checksum on read. If a
block is missing or corrupt, synchronization stops for the affected Epic.
A matching fingerprint on a current member skips step and field updates,
including when someone has edited the Test directly in Jira. Changes to
Product affect all Tests for that product. Membership is reconciled separately.
For an existing set without fingerprints, the first PR sync preserves
integrated, non-draft members. A first sync on develop without a previous
snapshot reconciles existing Tests against the integrated definitions.

If an Epic has no manual tests and no existing Test Set, synchronization skips
the Test search and creates nothing. An existing Test Set is still reconciled
when the last manual test is removed.

There is at most one Test Set per Epic, identified by Jira project, issue type and
Epic label. The workflow can reuse an existing Test Set with that identity.
Generated Tests are matched by the Epic label, the generator label and a label
derived from the stable scenario ID. The workflow creates missing issues,
updates summaries and Product fields, and reconciles the steps of existing
generated Tests. It adds missing Test Set members and detaches generated Tests
that are no longer selected. Members outside the generated Test inventory stay associated.

When a generated member's scenario ID disappears from the Epic's collected
sources, the generator transitions the Jira Test to **Rejected** before
detaching it. This applies during PR synchronization too. Changing the ID or
moving the scenario to another Epic removes the old identity. Removing only
`@manual` while keeping the ID in the same Epic detaches the Test without
rejecting it. Previously detached Tests are not processed retroactively.

### QE Epic links

Each synchronization adds a missing Jira `relates to` link (type `Relates`) to the
QE Epic for the Test Set and each selected generated Test, including unchanged
issues and issues outside `To Do`. Either direction counts. This operation only
adds the link and preserves product links, steps and execution results.
The Jira account needs permission to link issues. Detached scenarios no longer
selected by the sources and frozen releases are outside this backfill.

### Jira status protection

Edit the Test definition in Gherkin. Use Xray to review, execute and record
evidence. Before changing content or membership, the generator reads
its live Jira status. Both Test and Test Set require status ID `11742`
(`To Do` in project QA). Localized names are for diagnostics only. A missing
ID blocks writes even when the name is `To Do`.
This covers steps, titles including the draft prefix, Product, membership,
fingerprints and rejection. An unknown status blocks the operation. A locked
Test Set also blocks changes to its Tests because it owns their fingerprints.

A blocked Test keeps its membership and previous fingerprint. Other eligible
Tests and Epics continue. Each block appears in the job log and GitHub Job
Summary with the Epic, Test Set, Test, scenario, operation and blocking status.
Automatic runs record known workflow blocks as warnings for Daily Recap.
Failed status lookups and other technical failures still fail the job.
Manual runs return a failure for blocked operations. Review the discrepancy
before retrying. The workflow never automatically reopens a Test.

Deletion requires transition permission and one available transition from
To Do to Rejected (destination status ID `11842`). The generator selects the
transition by destination ID and submits the transition's own ID. Both status
IDs are defined in `sync.py`. The transition and detachment are separate API calls.
If detachment fails after rejection, the next run protects the now Rejected
Test. Verify its membership and resolve the partial update before retrying.
Status checks and writes across Jira and Xray are not atomic.

Configure `XRAY_CLIENT_ID` and `XRAY_CLIENT_SECRET`, the existing
`JIRA_CLOUD_ID` variable and `JIRA_API_TOKEN` secret, and `QE_SUIT_TOKEN` with
read access to the contents and pull requests of `pagopa/qe_suit`. The Jira
identity needs permission to find and edit QA issues.
