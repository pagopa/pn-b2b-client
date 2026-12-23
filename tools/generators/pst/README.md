# Gherkin-to-PST Generator

Genera un PST Markdown per ciascuna QA Epic delle release in corso, raccogliendo
gli scenari Gherkin dai branch della release. Può inoltre elaborare un singolo
feature file in Markdown.

## Uso

Prerequisiti: Python 3.12 o successivo e Git con la storia completa dei branch
da consultare. Le dipendenze Python sono fissate in `requirements.txt`.
Dalla radice di `pn-b2b-client`:

```bash
cd tools/generators/pst
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Generare tutti i PST delle release attive, restando nella stessa directory:

```bash
.venv/bin/python -m pst_generator.cli generate-all --repo ../../.. --config config.yaml
```

Il percorso `../../..` indica la radice di `pn-b2b-client`: i documenti vengono
scritti nella sua cartella `pst/`. Le release vengono lette dal checkout corrente;
per utilizzare le definizioni di `develop`, eseguire il comando in un checkout
di quel branch. Il generatore non cambia branch e non esegue fetch.

Per generare un documento di esempio senza leggere le release:

```bash
.venv/bin/python -m pst_generator.cli tests/fixtures/example.feature --config config.yaml --output /tmp/pst-example.md
```

La configurazione definisce il pattern dell'ID, le traduzioni dei termini e la
presentazione del documento. L'ID viene letto dal titolo dello scenario, ad esempio
`[TIMELINE_REWORK_2]`. Ogni caso contiene precondizioni, dati rilevanti, operazione,
risultato atteso e tracciabilità.

Le descrizioni degli scenari possono contenere commenti intermedi prima del
primo passo. Il generatore ignora quei commenti solo nella copia in memoria
passata al parser, conservando descrizione e numeri di riga. I feature sorgenti,
le DocString e le tabelle restano intatti; testo libero dopo l'inizio dei passi
continua a essere segnalato come errore di sintassi.

I tre dizionari di `config.yaml` sono: `business_terms` per i nomi dei campi e le
intestazioni di `Examples`, `value_terms` per i valori delle tabelle e i valori
esatti tra virgolette nel testo, `status_terms` per i codici HTTP. Le sostituzioni
dei valori tra virgolette modificano solo il PST generato, non il feature sorgente.
`output.exclude_fields` elenca le chiavi esatte delle tabelle da omettere nel
Markdown (per esempio `details`); i passi Gherkin restano visibili e chiavi diverse
come `details_deliveryDetailCode` non vengono escluse.
`field_value_phrases` può sostituire una coppia campo-valore con una frase: la
regola per il campo ha precedenza su `"*"`, che vale per ogni campo. `{field}`
inserisce l'etichetta definita in `business_terms`; il confronto dei valori è esatto.
`step_phrases` riscrive il testo di un passo nel Markdown usando i segnaposto
tra graffe. Una regola può lasciare il suffisso `con <campo> <valore>`: il nome
del campo viene tradotto tramite `business_terms` quando è configurato.

## Test

Sempre da `tools/generators/pst/`:

```bash
.venv/bin/python -m unittest discover -s tests -v
```

I test di raccolta creano repository Git temporanei per verificare branch,
merge e conflitti. Non modificano i branch o i PST del repository di lavoro.

## Automazione su `pn-b2b-client`

Il workflow [`Generate PST`](../../../.github/workflows/generate-pst.yml) esegue
il generatore su richiesta (`workflow_dispatch`) da `develop` e quando una PR
interna verso `develop` viene aperta, riaperta, aggiornata con un push o integrata.
Sono incluse le PR Draft; le PR da fork non avviano il job di scrittura.
Le Action usate dal workflow sono fissate a commit specifici.
Il workflow e il codice devono prima essere integrati in quel branch.

Da GitHub: **Actions → Generate PST → Run workflow → develop**.
L'esecuzione recupera la storia completa di tutti i branch, installa le dipendenze,
esegue i test e genera i Markdown delle QA Epic attive.

I documenti Markdown sono versionati nel branch permanente `pst-output`, con un commit
solo quando PST o stato cambiano. I Markdown sono consultabili direttamente su
GitHub, per esempio `https://github.com/pagopa/pn-b2b-client/blob/pst-output/pst_QA-123.md`.
Sono anche scaricabili come artifact `pst-<run_id>-<run_attempt>`, conservato per
30 giorni. Il riepilogo distingue Epic generate, invariate ed errori.

La Action produce solo Markdown e rimuove gli HTML precedenti dal branch
`pst-output`. Legge il branch `pst-output` in una directory temporanea, confronta gli
input con `.state/QA-123.json` e riusa i file integri delle Epic invariate. Se il
branch non esiste, lo crea al primo aggiornamento. Non crea PR e non pubblica su
GitHub Pages. In caso di conflitto conserva il PST precedente dell'Epic interessata,
aggiorna le altre Epic e pubblica un warning. La CLI locale mantiene il codice di
uscita non nullo per i conflitti. La Action distingue gli errori di contenuto dai
guasti tecnici, che interrompono la pubblicazione.
Gli scenari automatici dentro `Rule` ereditano i tag e i passi di preparazione
della Feature e della Rule. Il PST presenta prima gli scenari autonomi, poi una sezione numerata per ogni
regola, in ordine di prima occorrenza nel PST. Il titolo della regola compare una
sola volta. Ogni scenario mantiene ID, tabella e tracciabilità. La numerazione
è locale al documento e non sostituisce gli ID dei casi di test.

### Tracciabilità degli scenari nelle PR

Per ciascuna PR aperta sulle sorgenti primarie la Action confronta i file Gherkin
con la base comune con `develop`. Controlla solo gli scenari nuovi o modificati,
compresi gli Outline e i casi con `@ignore`. Un semplice spostamento o un nuovo
titolo della Rule non rende nuovo uno scenario. Contano anche tag ereditati e Background.
Il branch individua dove segnalare l'anomalia, senza assegnare automaticamente lo scenario.

- Un caso automatico senza `@work-item:QA-<numero>` produce un avviso e non impedisce la generazione dei casi validi.
- Un tag malformato o un caso manuale senza tag produce una criticità. Per i casi manuali interessati la sincronizzazione dell'Epic viene sospesa.
- Il Daily Recap legge il campo `trace` di `generation-issues.json`, riporta fino a otto casi per Epic e rimanda alla run per l'elenco completo. Il controllo si riferisce alle PR aperte.

### Prestazioni

Generazione PST, validazione e sincronizzazione Xray hanno cache in memoria
indipendenti. Ogni fase riusa YAML, indici e letture Git per repository e revisione.
I controlli delle revisioni tra fasi e le letture degli stati Jira restano indipendenti.
La riga `Prestazioni` riporta durata, revisioni, comandi Git di raccolta, riusi
e parsing. Il conteggio Git esclude checkout, risoluzione delle PR e pubblicazione.

### Regole di individuazione

- Le release sono definite nei file YAML contenuti nelle sottocartelle di `releases/`, una per prodotto.
- Sono considerate solo le release con `status: in-progress`.
- Le QA Epic valide sono i valori `qa_epic` presenti nei relativi `work-items`, nel formato `QA-<numero>`.
- Le [verifiche senza branch](../../../releases/README.md#verifica-senza-branch) non ereditano le sorgenti delle altre attività e non generano un PST, neppure con un override locale.
- Per ogni altra QA Epic si raccolgono i `branch` espliciti dei work-item; se non ne esistono si usa `feature/<qa_epic>`.
- Con `repos: [pn-b2b-client, qe_suit]` entrambi i repository sono fonti primarie per lo stesso PST. Il nome del branch è comune. La scelta tra PR aperta e `develop` avviene separatamente per ogni repository.
- Un work-item con una sola sorgente può indicare `repo: qe_suit` accanto a `branch`. Nei manifest storici, se `repo` manca o vale `pn-b2b-client`, il branch appartiene a `pn-b2b-client`. Sono accettati solo questi due nomi; altri valori producono un errore. Per `qe_suit`, il generatore cerca il checkout in `source-repos/qe_suit/` dentro `pn-b2b-client`, poi in una directory sorella. `--source-repo qe_suit=percorso` consente di indicare un altro percorso locale.
- Tutti i branch così individuati nella stessa release sono fonti comuni per tutte le sue QA Epic, anche quando un tag si trova nel branch associato a un'altra QA Epic. Le release distinte mantengono fonti separate; una QA Epic presente in più release ne unisce le fonti.
- Gli scenari sono contenuti esclusivamente in file `.feature`.
- Un tag `@work-item:<qa_epic>` identifica l'associazione tra scenario e QA Epic.
- **Subtask Jira:** usa nel tag la chiave della QE Epic principale, riportata in
  `qa_epic` nel manifest. Gli scenari delle subtask confluiscono nel PST della
  QE Epic quando sono disponibili sui branch sorgente configurati. Un tag con
  la sola chiave della subtask non associa lo scenario al PST della QE Epic.
- Uno scenario associato a più QA Epic viene incluso nel PST di ciascuna QA Epic.

### Esecuzione

Il comando disponibile per generare tutti i PST delle release attive è:

```bash
.venv/bin/python -m pst_generator.cli generate-all --repo ../../.. --config config.yaml
```

Aggiungere `--output-dir <directory>` per scegliere una cartella diversa da
`<repo>/pst`. `generate --qa-epic QA-123` usa la stessa
raccolta per una sola QA Epic; `--branch` forza una singola fonte per il debug.

Dalla root di `pn-b2b-client`, per generare la QA Epic `QA-17458` da un checkout
completo di `qe_suit`:

```bash
PYTHONPATH=tools/generators/pst python3 -m pst_generator.cli generate \
  --repo . --qa-epic QA-17458 \
  --source-repo qe_suit=/percorso/al/checkout/qe_suit \
  --config tools/generators/pst/config.yaml
```

Per elaborare tutte le QA Epic delle release attive, usare `generate-all` senza
`--qa-epic`:

```bash
PYTHONPATH=tools/generators/pst python3 -m pst_generator.cli generate-all \
  --repo . --source-repo qe_suit=/percorso/al/checkout/qe_suit \
  --config tools/generators/pst/config.yaml
```

Il comando controlla tutte le QA Epic attive e riscrive un Markdown solo se il
contenuto generato è cambiato.

La Action fa il checkout completo di `qe_suit` in `source-repos/qe_suit/`, quindi
non passa `--source-repo`: la chiave `repo` nello YAML sceglie la codebase.
`pagopa/qe_suit` è pubblico e non richiede un secret dedicato.

La Action legge le release dallo snapshot di `develop` dell'esecuzione. Il generatore
legge i riferimenti Git già disponibili, prima locali e poi `origin/`, e non esegue
fetch: il checkout della Action recupera la storia completa (`fetch-depth: 0`).
I clone shallow vengono rifiutati.

### Duplicati e conflitti

Gli scenari sono identificati dal loro ID. Copie con lo stesso contenuto Gherkin vengono deduplicate, ignorando posizione delle righe e metadati del parser. Il confronto comprende anche tag, Background, DocString e tutti i blocchi Examples.

Per versioni diverse si risale ai commit che hanno introdotto il contenuto dello scenario. Una versione viene scelta solo quando le altre la precedono nella storia Git. Commit su altri file e merge che trasportano copie invariate non cambiano questa precedenza; le date non decidono il vincitore.

Modifiche indipendenti producono un conflitto con QA Epic, ID, branch, commit e percorso. Il PST interessato rimane intatto; `generate-all` continua con gli altri PST e termina con codice 1. Il riepilogo viene scritto anche in `GITHUB_STEP_SUMMARY`, quando disponibile. Una storia non interpretabile produce un errore. I branch mancanti sono indicati come warning e non impediscono di usare le altre fonti disponibili.

Il Markdown riporta le fonti della versione selezionata. La raccolta considera gli scenari presenti: l'assenza di uno scenario in un branch non viene interpretata come richiesta di cancellarlo dalle altre fonti.

### Persone e fonti del PST

| Campo | Come viene compilato |
| --- | --- |
| Responsabile | Nomi in `resources[].name` dei work item associati alla QA Epic nelle release `in-progress`. Se mancano, compare “Da definire”. |
| Contributor | Autori Git delle versioni degli scenari inclusi nel PST, senza duplicati. La ricerca segue lo stesso ID nello stesso percorso e si ferma quando lo scenario non è più presente nella storia precedente. |
| Reviewer | Persone che hanno approvato le PR dei branch della QA Epic verso `develop`. Viene usato il nome del profilo GitHub, se disponibile, altrimenti il login. |

Con `--resolve-pr-sources` il generatore cerca per ogni branch la PR aperta o,
in sua assenza, la PR integrata più recente. Una richiesta di modifiche o una
revoca annulla l’approvazione precedente dello stesso utente. Un commento
lascia invariata la decisione. Senza approvazioni compare “In attesa di approvazione”.
Senza consultare GitHub compare “Non disponibile”.

Il workflow legge le approvazioni a ogni esecuzione, anche se il contenuto
Gherkin è invariato. La sola review non avvia il workflow. Per aggiornare il PST
prima del merge si può eseguire manualmente **Generate PST**.

In **Fonti** ogni percorso apre il file su GitHub al commit usato per il PST.
Per aprirlo in una nuova scheda usare ⌘ + clic su macOS o Ctrl + clic su Windows e Linux.

### Autori dell'ultima modifica

Nei PST generati dalle release, ogni scenario riporta **Autori dell’ultima modifica**
in Markdown. Sono i nomi registrati nel campo autore dei commit che hanno
introdotto la versione selezionata dello scenario. Non vengono riportati indirizzi
email. Per questi autori il generatore usa solo Git.

L'attribuzione usa il confronto del contenuto Gherkin: comprende anche la rimozione
di passi, mentre modifiche ad altri scenari nello stesso file, commit estranei e
merge che conservano il contenuto non cambiano gli autori. Il committer non
sostituisce l'autore. Copie identiche provenienti da modifiche indipendenti possono
riportare più nomi, senza duplicati; non si elencano tutti i contributori storici.

La ricerca segue la storia del percorso del file: una copia o rinomina in un nuovo
percorso può essere attribuita al commit che l'ha introdotta lì. Non viene ricostruita
la continuità tra percorsi rinominati. L'elaborazione di un singolo `.feature`
senza raccolta dal repository non dispone di questa attribuzione.

Il grafo e i metadati degli autori sono caricati insieme; versioni dei file e
risultati storici sono riutilizzati tra gli scenari della stessa QA Epic e dello
stesso repository.
Per i casi senza conflitti, ricavare gli autori richiede comunque una ricerca
storica aggiuntiva: il costo dipende dalla storia dei file coinvolti.

### Raccolta trasversale per scenario

PST, validazione e sincronizzazione Xray applicano le stesse regole.
Il workflow salva su `pst-output` i PST, lo stato e la diagnostica per il Daily Recap.
`generation-issues.json` è sostituito dopo una validazione completa. I blocchi Jira
in `xray-blocks.json` vengono aggiornati solo per le Epic sincronizzate in automatico.
Dopo la validazione, lo step **Report Scenario Quality Issues** e il Job Summary
raggruppano errori e avvisi per Epic, con work item e assegnatari del manifest,
fonti, scenari e indicazioni per la correzione. Il totale dei tag da correggere
conta una sola volta le segnalazioni di un branch condiviso da più Epic.
Il report legge i risultati locali e non modifica la selezione delle Epic per Xray.
Nel workflow con risoluzione delle PR, una sorgente può essere primaria per
un'epica e secondaria per un'altra. Se più work item indicano branch diversi
per la stessa epica, tutte le sue sorgenti esplicite sono primarie.

- Per ogni epica, acquisire tutti gli scenari associati alla sua sorgente
  primaria (branch indicato nel manifest con PR aperta, altrimenti `develop`).
- Per ciascun altro branch della release, confrontare i singoli scenari con
  quelli del commit comune al branch e a `develop` (`git merge-base`) nello
  stesso repository. Includere solo gli scenari aggiunti o modificati per
  l'epica, anche quando il file contiene altri scenari invariati.
- Escludere le copie ereditate e invariate prima di validare gli ID.
  La ricerca degli autori nella storia Git deve tollerare gli ID mancanti
  nelle versioni precedenti di uno scenario corretto.
- Applicare lo [Stop the Line](../../README.md#stop-the-line) se uno scenario
  selezionato non è conforme o se due modifiche concorrenti divergono.

**Caso di regressione QA-17502.** La PR #1427 corregge tre ID mancanti.
La PR #1409 di QA-20019 eredita le tre copie senza ID. Il risultato atteso
include i tre scenari corretti una sola volta. Se QA-20019 aggiunge nello
stesso file un quarto scenario valido per QA-17502, anche questo deve
comparire nel risultato. Se il nuovo scenario è privo di ID, la pipeline
deve bloccarsi.

### Approccio di ricerca e aggregazione

Il generatore costruisce indici per ogni coppia QA Epic/repository. Branch
ripetuti per una QA Epic vengono deduplicati prima della raccolta.

1. **Costruzione delle fonti.** Dai work-item delle release attive si ricavano le
   QA Epic e i branch secondo le regole di individuazione. I branch ripetuti
   vengono deduplicati. Ogni QA Epic conserva l'elenco delle fonti delle proprie
   release.
2. **Risoluzione dei branch.** Ogni branch viene risolto a un commit, cercando
   prima il riferimento locale e poi quello di `origin`. Quel commit resta la
   fonte per tutta l'esecuzione, anche se il riferimento cambia successivamente.
3. **Indice per snapshot e base di confronto.** Per ogni commit distinto, `git grep` individua
   i file `.feature` contenenti `@work-item:`. I file vengono letti in blocco e
   analizzati per costruire un indice `QA Epic → scenari e percorsi`. I tag sono
   confrontati per intero: `QA-123` non corrisponde a `QA-1234`. Branch diversi
   sullo stesso commit condividono l'indice solo a parità di base di confronto.
   Per le sorgenti secondarie, il generatore apre solo i file modificati e
   confronta i singoli scenari con quelli nello stesso percorso alla base.
4. **Riuso dei contenuti.** I file sono identificati dal loro oggetto Git (blob).
   Se un contenuto compare in più branch, percorsi o commit, il parsing Gherkin
   viene eseguito una sola volta. Anche le firme usate per confrontare gli scenari
   sono calcolate e conservate in memoria.
5. **Aggregazione per QA Epic.** Si consultano gli indici dei soli branch ammessi
   per quella QA Epic e si raggruppano gli scenari per ID. Copie identiche vengono
   deduplicate. Le regole della sezione precedente risolvono le versioni diverse
   o segnalano il conflitto.
6. **Generazione del PST.** Dopo aver risolto tutti gli scenari della QA Epic, si
   producono il documento e la provenienza delle versioni selezionate. In caso di
   conflitto non si scrive il PST interessato; si prosegue con le altre QA Epic.

Per esempio, una release può associare `QA-123` a `feature/anna` e `QA-456` a
`feature/luca`. Uno scenario con
tag `@work-item:QA-123` contribuisce al PST di `QA-123` se `feature/luca`
lo aggiunge o lo modifica. La raccolta di `QA-456` resta indipendente.

### Ricostruzione della storia ed efficienza

La storia viene consultata per risolvere versioni diverse dello stesso ID tra
branch e per attribuire gli autori dell'ultima modifica. Due definizioni diverse
dello stesso ID già presenti nello stesso
branch costituiscono un'ambiguità e vengono segnalate direttamente.

Per i confronti storici, `git log` recupera in blocco il grafo dei commit, i nomi
degli autori e tutti i genitori dei merge. `git cat-file --batch-check` identifica le versioni
dei file e `git cat-file --batch` ne legge i contenuti distinti. Le richieste sono
raggruppate in blocchi; non viene avviato un processo Git per ogni commit.

La risalita delle versioni e i controlli di precedenza usano il grafo in memoria.
Un commit che modifica altro o un merge che conserva lo scenario invariato non
diventa una nuova origine dello scenario. Le parti del grafo già caricate e i
risultati dei confronti vengono riutilizzati durante la raccolta della stessa
QA Epic.

Le cache durano la raccolta di una QA Epic per repository e il checkout completo
rimane necessario.
Il numero di scansioni dipende dagli snapshot di branch distinti, mentre il
parsing dipende dai contenuti distinti effettivamente analizzati. La ricostruzione
storica richiede comunque lavoro e memoria proporzionati alla storia e ai file
coinvolti: l'ottimizzazione riduce i processi Git e le letture ripetute, senza
eliminare la necessità di esaminare i legami tra i commit.

I test verificano i risultati sui merge e sui conflitti, il riuso degli indici
tra branch della stessa QA Epic e il contenimento delle chiamate Git con storie lunghe.

### Output

Per ogni QA Epic viene generato o aggiornato il file:

```text
pst/pst_QA-<numero>.md
```

La cartella `pst/` viene creata se non esiste, salvo uso di `--output-dir`.
Gli eventuali file `pst_*.html` preesistenti nella cartella di output vengono rimossi.
In locale i documenti vengono scritti solo se il contenuto cambia, ma senza
`--use-state` vengono comunque ricostruiti e lo storico delle versioni viene
aggiornato. La Action usa `--use-state` e legge
lo stato persistente nel branch `pst-output`.

## Stato persistente

Il branch `pst-output` contiene `pst_QA-123.md` e
`.state/QA-123.json` nella propria radice. Per ogni Epic il manifest registra
l'impronta degli input e le impronte dei file prodotti. Sono considerati i
commit e snapshot dei file `.feature` sui branch sorgente, i work-item associati,
configurazione, formati, codice del generatore e dipendenze. Anche un commit su
file estranei agli scenari invalida il confronto: la storia Git può influenzare
autori e risoluzione dei conflitti.

Prima di riusare il PST, il generatore verifica anche l’impronta del documento,
che comprende i responsabili e i reviewer. Una modifica ai nominativi aggiorna
il PST anche a parità di scenari. Se cambiano i commit, il generatore confronta
contenuti, autori, repository, branch e percorsi degli scenari con lo stato
salvato. Un commit estraneo agli scenari conserva il PST, la data e i link
originali. Un file di output alterato viene rigenerato.

Le generazioni precedenti all'introduzione dello stato degli scenari vengono
aggiornate una volta per registrarlo. Se mancano branch, il PST viene generato
dagli scenari trovati nelle fonti disponibili e la sezione **Warning** elenca
repository e branch mancanti: il documento potrebbe essere incompleto. Il
riepilogo della Action riporta gli stessi avvisi. Quando le fonti mancanti
cambiano o tornano disponibili, il PST viene aggiornato anche se gli scenari
restano invariati. Se nessuna fonte è disponibile o non vi si trovano scenari
per l'Epic, il PST precedente viene conservato; se non esiste, non viene creato.

```mermaid
flowchart TD
    A["QA Epic della release"] --> B["Calcola l'impronta degli input"]
    B --> C{"Fonti disponibili?"}
    C -- "No" --> D["Conserva il PST e segnala"]
    C -- "Sì" --> E{"Impronta uguale e file integri?"}
    E -- "Sì" --> F["PST invariato"]
    E -- "No" --> G["Raccoglie gli scenari della QA Epic"]
    G --> H{"Scenari e dati del PST invariati?"}
    H -- "Sì" --> I["Conserva il PST e aggiorna l'impronta"]
    H -- "No" --> J["Rigenera il PST con eventuali warning"]
```
I PST e la diagnostica di validazione vengono aggiornati con un commit quando cambiano.
Una seconda scrittura è prevista solo se cambia lo stato dei blocchi Jira.
Per le anomalie invariate il Recap conserva il link alla prima run che le ha segnalate.
I conflitti lasciano intatti i PST validi precedenti e non bloccano le altre Epic.
Le Epic non più attive non vengono ancora eliminate automaticamente dal branch.

## Collegamenti Jira e versioni del PST

La testata riporta prodotto, versione e stato delle release attive che includono
la QA Epic e la Fix Version, se valorizzata nel manifest. Se l'Epic appartiene
a più release, ciascuna compare su una riga distinta. Per i manifest precedenti
senza prodotto o versione si usano la cartella prodotto e il nome del file.
Le modifiche a questi dati aggiornano il PST anche con scenari invariati.

Durante una rigenerazione, la Action usa `JIRA_CLOUD_ID` e `JIRA_API_TOKEN`, già
usati da `epic_generator`, per leggere gli stati Jira della QA Epic e dei suoi
work-item. L'URL per i collegamenti viene ricavato da Jira; la variabile
facoltativa `JIRA_BASE_URL` può indicarlo esplicitamente. Se Jira non è
disponibile, la generazione prosegue, mostra lo stato come non disponibile e
segnala il problema nel riepilogo. Jira non avvia il workflow e i suoi stati
non partecipano al confronto degli input: restano quelli letti all'ultima
rigenerazione del documento.

La data del PST e la riga nello «Storico versioni» cambiano solo quando il
documento viene rigenerato. Lo storico è collassato nel Markdown e viene
conservato nello stato della QA Epic su `pst-output`. Per i PST preesistenti,
la prima rigenerazione con questo formato avvia lo storico dalla versione 1.
