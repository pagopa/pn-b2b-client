# epic_generator

La GitHub Action manuale **Generate Epic** legge il manifest di una release da
`develop` e prepara una QE Epic per ogni work item che non ne ha ancora una.
Collega le Epic ai work item di prodotto, crea gli eventuali branch QA e propone le chiavi
e i branch nel manifest tramite una PR da revisionare.

## Uso

Da GitHub: **Actions → Generate Epic → Run workflow → develop**. Compilare:

| Campo | Esempio | Significato |
| --- | --- | --- |
| `product` | `interop` | Sottocartella di `releases/` |
| `release` | `2.26.0` | Nome del file senza `.yaml` |
| `branch_for_epic` | `QA-123` | Facoltativo. Predispone solo i branch di questa Epic esistente, senza operazioni Jira. |
| `apply` | Disattivato | Mostra l'anteprima senza creare nulla |

Con `apply` attivato la Action esegue le modifiche in Jira e GitHub. Cerca il
manifest in `releases/<product>/<release>.yaml` (accetta anche `.yml`) e si
ferma se non lo trova. Due prodotti possono avere release con lo stesso nome.

## Manifest e validazione

Il manifest deve avere `release.status: in-progress`, una versione e almeno un
work item. Ogni work item deve avere `id` come chiave Jira e `sequence` come
intero positivo stabile. La coppia `(id, sequence)` deve essere unica nella
release. Per un repository usare `repo: pn-b2b-client` o `repo: qe_suit`.
Per una sola QE Epic su entrambi usare esclusivamente `repos: [pn-b2b-client, qe_suit]`. Il campo `branch` deve essere presente con `repo` o `repos`.
Mantenere sempre `qa_epic`, anche vuoto. La coppia `(id, qa_epic)` valorizzata deve essere unica.
La validazione precede le chiamate Jira.

Per una [verifica senza branch](../../../releases/README.md#verifica-senza-branch)
omettere tutte e tre le chiavi Git e indicare strategie e priorità. La scelta vale per qualsiasi strategia.
La PR di aggiornamento del manifest resta prevista anche quando si compila solo `qa_epic`.

### Descrizione Jira per le attività di sola regressione

Modificare [nrt-only.md](templates/nrt-only.md) per aggiornare il testo delle prossime QE Epic.
Il generatore usa il template solo quando mancano `repo`, `repos` e `branch` e tutte le strategie
rientrano fra `NRT TA STANDARD`, `NRT TM STANDARD`, `NRT TA AD-HOC` e `NRT TM AD-HOC`.
Basta una strategia diversa o un repository dichiarato per mantenere la creazione ordinaria.

| Segnaposto | Origine |
| --- | --- |
| `{{product}}` | Prodotto Jira ricavato dalla cartella della release |
| `{{release}}` | Versione del manifest |
| `{{work_item}}` | Chiave Jira del work item di prodotto |
| `{{work_item_title}}` | Titolo dal manifest oppure summary Jira in fase di creazione |
| `{{strategies}}` | Strategie in ordine di manifest |
| `{{resources}}` | Nomi delle risorse pianificate oppure “Da assegnare”. L'assegnatario Jira resta invariato. |

Il template supporta un sottoinsieme di Markdown. Scrivere un paragrafo per riga, usare
`#` fino a `######` per i titoli, `**testo**` per il grassetto e `- ` per le voci di elenco.
La riga `- {{strategies}}` genera una voce per strategia. La sintassi `- [ ]` produce
una casella testuale ☐ che il QE può modificare nel testo della descrizione.

La preview mostra il documento ADF in `calls[0].body.fields.description`. Se manca il titolo,
compare un segnaposto che il generatore sostituisce con il summary Jira prima della creazione.
Un template necessario ma assente, vuoto o con segnaposto sconosciuti blocca il lotto prima delle scritture.
Il generatore conserva la descrizione delle Epic già presenti, anche quando le recupera tramite label.

### Esecuzione ordinaria

| Manifest | Comportamento con `apply` |
| --- | --- |
| `qa_epic` vuoto, nessuna chiave Git | Crea o recupera la QE Epic con link e commento. Compila solo `qa_epic`. |
| `qa_epic` e `branch` vuoti, repository indicati | Crea o recupera la QE Epic, crea o riusa i branch e compila i due campi. |
| `qa_epic` vuoto e `branch` valorizzato | Errore di validazione. |
| `qa_epic` valorizzato | Salta l'attività, anche se `branch` è vuoto. |

### Aggiungere i branch a una QE Epic esistente

1. Mantenere `id`, `sequence` e `qa_epic`. Aggiungere `repo` o `repos` e la riga `branch:` vuota nel manifest su `develop`.
2. Avviare Generate Epic con `branch_for_epic` impostato alla chiave esistente. Controllare l'anteprima.
3. Con `apply` la Action crea o riusa `feature/<chiave>` nei repository indicati e propone una PR separata per il solo campo `branch`.

La chiave deve identificare una sola riga nella release. La modalità mirata non interroga Jira,
non elabora altre Epic e non sovrascrive un branch personalizzato. Se il nome convenzionale è
già compilato il rilancio non modifica nulla. Per la normale generazione lasciare `branch_for_epic` vuoto.

## Funzionamento

Per ciascuna `qa_epic` vuota l'anteprima mostra le richieste Jira previste:
creazione di una `QE Epic` nel progetto QA, collegamento `tests` al work item
di prodotto e commento con la versione della release. Non interroga Jira e
non può quindi conoscere in anticipo la chiave della nuova Epic. Nei payload
di link e commento appare un valore temporaneo come
`<QA_EPIC_KEY_FROM_CREATE_2>`: indica la chiave che Jira restituirà creando
l'Epic per il secondo work item. Se Jira restituisce `QA-19724`, il generatore
usa `QA-19724` per il link e il commento e lo scrive in `qa_epic`.
Il titolo della QE Epic usa `title` del manifest, se presente. Altrimenti usa
il summary della card indicata da `id`, letto da Jira in modalità `apply`;
l'anteprima mostra un segnaposto quando il summary va ancora recuperato.
Il campo Jira Product (`customfield_10648`) vale `INTEROP` per i manifest in
`releases/interop/` e `SEND` per quelli in `releases/send/`.
`size`, se presente, indica giorni uomo come numero non negativo (per esempio
`size: 2.5`). Un valore positivo viene inviato a Jira come `timetracking.originalEstimate: 2.5d`; per zero il campo non viene inviato a Jira. Zero indica nessun effort aggiuntivo attribuito al work item, ad esempio per NRT condivisa.
`fixVersions` usa la versione con nome identico a `release.version` nel progetto
Jira QA. In modalità `apply`, il generatore ne cerca l'ID prima di creare le
Epic e si ferma se la versione non esiste; non crea versioni Jira.
L'issue riceve le label `<version>` e `release-<version>-<id>-<sequence>`;
la seconda è usata dalla modalità `apply` per cercare Epic già create. La
ricerca confronta anche il campo Product, così release di prodotti diversi
con la stessa versione, issue e sequence non riusano la stessa QE Epic. Se ne
trova una sola per il prodotto, verifica progetto, tipo, label e direzione del link `tests`,
completa link e commento se mancanti e usa la chiave nella stessa PR. In caso
di più risultati o dati incoerenti, si ferma. Il workflow serializza gli avvii
sullo stesso manifest.

## Automazione su `pn-b2b-client`

La Action usa il secret `JIRA_API_TOKEN` e la variabile `JIRA_CLOUD_ID` per
accedere a Jira. Prima di creare le Epic, verifica che la relazione `tests` /
`is tested by` sia disponibile, che la Fix Version esista nel progetto QA e
che tutti i work item siano visibili all'utenza tecnica. Per vedere l'anteprima
anche da terminale, dalla radice del repository:

```bash
python3 -m pip install PyYAML==6.0.3
python3 tools/generators/epic/epic_generator.py releases/interop/2.26.0.yaml
```

Il payload usa Jira REST API v3. Le nuove issue usano il tipo `QE Epic` (ID `17878`) nel progetto QA.
Il recupero di una issue già creata accetta anche il tipo storico `QA Epic`
(ID `11446`). Il nome interno della relazione viene letto dall'istanza Jira.
Con il comando locale `--apply` si aggiornano Jira e il campo `qa_epic` del
file locale; branch e PR vengono creati soltanto dalla Action. Le chiavi
create o recuperate compaiono nei log. La Action
apre o aggiorna una singola PR per manifest usando il token GitHub del workflow;
il repository deve consentire a GitHub Actions di creare pull request. La
Action crea o riusa `feature/<QA-Epic-Key>` in ogni repository indicato, partendo dal relativo
`develop`. Compila `branch` una sola volta dopo il successo su tutti i repository.
Se il secondo setup fallisce, il primo branch resta disponibile per il rilancio.
Per `pn-b2b-client` usa `GITHUB_TOKEN`; per `qe_suit` occorre configurare
`QE_SUIT_TOKEN` come secret con permesso Contents: write su `pagopa/qe_suit`.
I manifest storici con `branch` ma senza repository devono essere aggiornati prima di usarli
con questo generatore. La ricerca Jira può non vedere immediatamente una issue
appena creata: dopo un errore, verificare i log e Jira prima del rilancio.

## Flusso ordinario

```mermaid
flowchart TD
    A["Avvio manuale con prodotto e release"] --> R{"Manifest presente nel prodotto?"}
    R -- "No" --> Z["Errore: nessuna creazione"]
    R -- "Sì" --> B{"Manifest valido?"}
    B -- "No" --> Z["Errore: nessuna creazione"]
    B -- "Sì" --> C{"apply attivo?"}
    C -- "No" --> D["Stampa i payload Jira"]
    C -- "Sì" --> E["Verifica Jira e accesso ai repository"]
    E --> F{"qa_epic compilata?"}
    F -- "Sì" --> G["Salta il work item"]
    F -- "No" --> H{"Epic trovata tramite label?"}
    H -- "No" --> I["Crea Epic, link e commento"]
    H -- "Una coerente" --> J["Recupera Epic e completa link o commento"]
    H -- "Ambigua o incoerente" --> K["Errore: verifica manuale"]
    I --> L["Compila qa_epic nello YAML"]
    J --> L
    L --> P{"Repository indicati?"}
    P -- "Sì" --> M["Crea o riusa i branch QA"]
    P -- "No" --> N
    M --> N["Apre o aggiorna la PR verso develop"]
```

Il controllo si ripete per ogni work item. La PR non è draft e richiede la
revisione del Principal Lead. Nel flusso ordinario, se tutte le `qa_epic` sono già compilate, non
vengono creati branch né aperte PR. Dopo un'interruzione, una Epic già creata
può essere recuperata tramite la label e inserita nella PR al rilancio; un
risultato ambiguo richiede invece una verifica manuale.
