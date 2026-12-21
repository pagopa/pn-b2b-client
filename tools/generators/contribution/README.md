# Generate Contribution Report

Il workflow `.github/workflows/dev-activity-report.yml` riepiloga l’attività
GitHub per persona su `pagopa/pn-b2b-client` e `pagopa/qe_suit`. Copre anche
le attività esterne alle release. Non valuta la produttività individuale.

## Esecuzione

La schedulazione resta alle 18 UTC, incluse le giornate festive. Il report
fotografa il giorno italiano fino alla run. I contributi successivi si possono
recuperare rilanciando il report per quella data. Da **Run workflow** indicare
facoltativamente `report_date` (AAAA-MM-GG). Il riepilogo è visibile nella run.
Solo la schedulazione e le run manuali con `send_slack` inviano su Slack.
Nel canale compaiono solo il titolo e i totali giornalieri. Gli avvisi e i
dettagli per persona compaiono in una risposta al messaggio principale.
Se il report è lungo, le risposte successive rimangono nello stesso thread.

In locale servono Python 3.13, Git, gh autenticato con accesso a entrambi
i repository e due checkout completi con i riferimenti di origin aggiornati.

```bash
python3 -m pip install -r tools/generators/contribution/requirements.txt
python3 tools/generators/contribution/report.py --qe-suit ../qe_suit --date 2026-12-17
python3 -m unittest discover -s tools/generators/contribution
```

La generazione locale scrive su stdout. Il workflow usa il token di GitHub
Actions sul primo repository e `QE_SUIT_TOKEN` sul secondo. Servono lettura
dei contenuti e delle pull request. Un errore GitHub interrompe la generazione
prima della pubblicazione. Jira usa `JIRA_CLOUD_ID` e `JIRA_API_TOKEN`.
Lo step di invio usa `SLACK_BOT_TOKEN` e `SLACK_CHANNEL_ID`.

## Criteri di lettura

- I commit sono attribuiti all’autore GitHub, usando la data del committer
  in Europe/Rome. Ogni SHA vale una volta per repository tra i branch
  remoti disponibili. Merge commit esclusi. Le righe ignorano i binari.
  I commit senza account associato sono segnalati separatamente.
- Le PR aperte e integrate nel giorno sono attribuite all’autore della PR.
  Ogni reviewer conta una volta per PR nel giorno di invio della review.
  Sono incluse le review con commenti e quelle su PR ancora aperte.
  Le auto-review, i bot riconosciuti, `pn-pagopa-github-bot` e il login
  già escluso `francescosinopoli` non entrano nei totali.
- Il report cerca chiavi Jira nel titolo del commit o nel branch e titolo
  della PR. Per commit senza chiave considera il branch quando è univoco
  e il commit non è già su develop. Le corrispondenze usano il repository
  indicato in `repo` o `repos`. Una corrispondenza con branch, QE Epic o ID
  prodotto in un manifest planned, in-progress o execution vale **In Release**.
  Se ci sono più corrispondenze, il contributo è contato una sola volta.
- Senza corrispondenze, almeno una chiave confermata da Jira vale
  **Out of Release**. Le chiavi non confermate sono segnalate come
  **Jira non verificabile**. Senza riferimenti riconoscibili appare **Untracked**.
- Una run storica usa manifest e branch disponibili al momento della lettura.
  I commit non più raggiungibili dai branch remoti non sono ricostruibili.
  Le attività esclusivamente manuali o svolte fuori GitHub restano invisibili.
