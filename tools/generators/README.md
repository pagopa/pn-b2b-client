# Generatori del flusso di lavoro QA

Questa cartella raccoglie gli strumenti che producono documenti e altri artefatti
durante il flusso di lavoro. Ogni generatore ha una directory autonoma con codice,
configurazione, dipendenze, test e istruzioni di esecuzione.

| Generatore | Quando utilizzarlo | Input | Output |
| --- | --- | --- | --- |
| [Epic](epic/README.md) | Preparazione manuale del lavoro QA per una release | Manifest in `releases/` | QA Epic Jira, branch QA e PR di aggiornamento del manifest |
| [PST](pst/README.md) | Preparazione e aggiornamento dei casi di test delle release in corso | `releases/`, branch Git e scenari Gherkin | `pst_<qa_epic>.md` nel branch `pst-output` |
| [SDP](sdp/README.md) | Pubblicazione del piano di delivery QA di una release | Manifest conforme al template in `releases/` | Pagina Confluence; anteprima Markdown con `--dry-run` |
| [Checklist](checklist/README.md) | Verifica del perimetro per Quality Gate | Manifest in `releases/` | [Pagina Confluence tramite Generate Checklist](../../.github/workflows/checklist-generator.yml) |
| [Contribution Report](contribution/README.md) | Riepilogo giornaliero per persona | Cronologia Git, PR e review dei due repository, manifest attivi e Jira | Riepilogo GitHub Actions e messaggio Slack tramite [Generate Contribution Report](../../.github/workflows/dev-activity-report.yml) |

I percorsi di input e output della tabella sono relativi alla radice del repository.

## Aggiungere un generatore

Creare una cartella accanto a `pst/` con un nome che descriva l'artefatto prodotto.
Includere un README con scopo, prerequisiti, comandi, input, output e comportamento
in caso di errore, insieme alle dipendenze e ai test necessari. Aggiornare la tabella.

- Mantenere nella directory del generatore la configurazione di trasformazione.
  Le informazioni sulle release e sul lavoro restano in `releases/`.
- Salvare gli artefatti prodotti nella directory di output documentata, separata
  dal codice. Usare `tests/fixtures/` per gli esempi necessari ai test.
- Esporre un comando eseguibile sia in locale sia in CI. Il workflow in
  `.github/workflows/` prepara l'ambiente, richiama il comando e gestisce i risultati.
- Dichiarare e installare le dipendenze per singolo generatore. Non è richiesto
  che tutti i generatori utilizzino lo stesso linguaggio.
- Estrarre moduli condivisi quando almeno due generatori ne hanno necessità concreta.

La [mappa del processo](../README.md) include anche gli strumenti ospitati in
altri repository e le parti ancora da realizzare. Il PST è eseguibile in locale
o tramite [`Generate PST`](../../.github/workflows/generate-pst.yml): i risultati
sono conservati nel branch `pst-output` e scaricabili come artifact. La Action
manuale [Generate Epic](../../.github/workflows/epic-generator.yml) prepara
le QA Epic e propone una PR per aggiornare il manifest.
