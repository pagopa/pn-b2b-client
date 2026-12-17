# epic_generator

La GitHub Action manuale **Generate Epic** legge il manifest di una release da
`develop` e prepara una QE Epic per ogni work item che non ne ha ancora una.
Collega le Epic ai work item di prodotto, crea i branch QA e propone le chiavi
e i branch nel manifest tramite una PR da revisionare.

## Uso

Da GitHub: **Actions → Generate Epic → Run workflow → develop**. Compilare:

| Campo | Esempio | Significato |
| --- | --- | --- |
| `product` | `interop` | Sottocartella di `releases/` |
| `release` | `2.26.0` | Nome del file senza `.yaml` |
| `apply` | Disattivato | Mostra l'anteprima senza creare nulla |

Con `apply` attivato la Action esegue le modifiche in Jira e GitHub. Cerca il
manifest in `releases/<product>/<release>.yaml` (accetta anche `.yml`) e si
ferma se non lo trova. Due prodotti possono avere release con lo stesso nome.

## Manifest e validazione

Il manifest deve avere `release.status: in-progress`, una versione e almeno un
work item. Ogni work item deve avere `id` come chiave Jira e `sequence` come
intero positivo stabile. La coppia `(id, sequence)` deve essere unica nella
release. Per un repository usare `repo: pn-b2b-client` o `repo: qe_suit`.
Per una sola QE Epic su entrambi usare esclusivamente `repos: [pn-b2b-client, qe_suit]`. Le righe
`qa_epic:` e `branch:` devono sempre essere presenti, anche quando sono vuote
prima della generazione. Questa regola si applica ai manifest usati con
`epic_generator` per le nuove release; i manifest già avviati restano intatti.
La validazione avviene prima di qualsiasi chiamata Jira. Una `qa_epic` già
valorizzata viene saltata. La coppia `(id, qa_epic)` valorizzata deve essere
unica nel file. Il campo `branch` non serve alla creazione della QE Epic.

## Se `qa_epic` è già valorizzato

**Il generatore salta l'intero work item, incluso il setup del branch QA.**
Questo permette di mantenere nel manifest Epic già associate e di elaborare
soltanto i work item con `qa_epic` vuoto.

| Situazione nel manifest | Comportamento |
| --- | --- |
| `qa_epic` valorizzato e `branch` valorizzato | Salta il work item e lascia invariati entrambi i campi |
| `qa_epic` valorizzato e `branch` vuoto | Salta il work item: non crea né compila il branch |
| `qa_epic` vuoto e `branch` vuoto | In modalità `apply`, crea o recupera la QE Epic; la Action crea o riusa il branch e propone l'aggiornamento del manifest in PR |
| `qa_epic` vuoto e `branch` valorizzato | Errore di validazione: il branch deve restare vuoto finché non viene assegnata la QE Epic |

Per una `qa_epic` già valorizzata:

- Non crea una nuova Epic e non aggiorna quella indicata: niente modifiche a
  label, Fix Version, stima, link o commenti.
- Controlla il formato della chiave (per esempio `QA-19720`) e l'unicità della
  coppia `(id, qa_epic)` nel manifest, ma **non verifica che l'Epic esista su Jira**.
  Restano applicabili anche le altre regole di validazione del manifest.
- Non verifica né ripristina il branch QA. Se `branch` è vuoto, occorre
  predisporre il branch e compilare il campo manualmente.

**Se tutte le `qa_epic` sono già valorizzate, la Action non crea branch né apre PR.**

Il recupero di un'Epic tramite label, descritto sotto, riguarda invece i work
item con `qa_epic` ancora vuoto: non viene eseguito per le chiavi già inserite
nel manifest.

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
I manifest storici senza `repo` né `repos` devono essere aggiornati prima di usarli
con questo generatore. La ricerca Jira può non vedere immediatamente una issue
appena creata: dopo un errore, verificare i log e Jira prima del rilancio.

## Flowchart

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
    L --> M["Crea o riusa branch QA; compila branch"]
    M --> N["Apre o aggiorna la PR verso develop"]
```

Il controllo si ripete per ogni work item. La PR non è draft e richiede la
revisione del Principal Lead. Se tutte le `qa_epic` sono già compilate, non
vengono creati branch né aperte PR. Dopo un'interruzione, una Epic già creata
può essere recuperata tramite la label e inserita nella PR al rilancio; un
risultato ambiguo richiede invece una verifica manuale.
