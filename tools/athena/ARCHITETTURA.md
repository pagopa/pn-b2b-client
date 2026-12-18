# Athena — funzionamento e realizzazione

Documento riferito all’implementazione presente nel repository. Descrive il comportamento del codice, non certifica la configurazione corrente dei servizi esterni.

## Scopo e responsabilità

Athena è un assistente AI per la revisione dei Piani di Test (PST). Riceve una QA Epic, raccoglie le fonti associate e usa GitHub Copilot CLI per individuare problemi di copertura, coerenza di dominio, verificabilità e chiarezza.

Il risultato supporta il Quality Engineer e il reviewer umano. Athena non esegue i test, non approva il PST, non modifica scenari o card e non determina il via libera al rilascio.

Dal punto di vista architetturale è un workflow AI con raccolta del contesto deterministica e generazione della review affidata al modello. Il modello lavora sui materiali preparati dal programma; non esplora autonomamente Jira, Confluence o i repository.

## Esperienza del team

1. Il Quality Engineer apre il link shortcut «Athena — Review PST» da Slack.
2. Il modulo richiede la chiave della QA Epic, per esempio `QA-19843`.
3. L’app normalizza e valida la chiave, quindi chiede a GitHub di avviare il workflow.
4. Il richiedente riceve una conferma privata nel canale di avvio. La conferma significa che GitHub ha accettato la richiesta, non che la review sia terminata.
5. GitHub raccoglie il contesto, esegue Copilot e pubblica il risultato nella pagina della run.
6. Il canale configurato riceve un messaggio di completamento con il link. In caso di errore riceve l’esito e il link alla run.

L’invocazione attuale è un link shortcut con modulo: lo slash command `/athena QA-123` non è implementato. La notifica finale è un messaggio indipendente e non una risposta nel thread di invocazione. Il canale finale può essere diverso da quello di avvio.

## Architettura e collocazione

| Componente | Tecnologia e collocazione | Responsabilità |
|---|---|---|
| Interfaccia Slack | App Deno ospitata sull’infrastruttura Slack | Shortcut, modulo, validazione e dispatch GitHub |
| Orchestrazione | GitHub Actions, runner `ubuntu-latest` | Checkout, dipendenze, review, pubblicazione e notifica |
| Raccolta del contesto | Moduli Python nel repository | Risoluzione QA Epic e acquisizione delle fonti |
| Motore AI | Copilot CLI `1.0.114` | Produzione della review con il modello selezionato |
| Fonti | Git, Jira e Confluence | PST, manifest, modifiche QA, requisiti e documentazione |
| Layer semantici | Markdown versionati nel repository | Regole e concetti SEND o Interop |
| Report | GitHub summary e artifact `athena-review` | Lettura della review e consultazione della provenienza |
| Notifica finale | API Slack chiamata dalla Action | Invio al canale configurato con `SLACK_BOT_TOKEN` |

Non è necessaria una Lambda: la funzione di ingresso gira su Slack, il lavoro di review su GitHub Actions. L’app Athena che riceve la richiesta e il bot che pubblica il risultato usano credenziali distinte; l’identità della notifica finale dipende da `SLACK_BOT_TOKEN`.

## Sequenza UML

```mermaid
sequenceDiagram
    autonumber
    actor QE as Quality Engineer
    participant Slack as Athena Slack App
    participant GH as GitHub Action
    participant Fonti as Git, Jira e Confluence
    participant AI as Copilot CLI
    QE->>Slack: Apre shortcut e conferma QA Epic
    Slack->>Slack: Normalizza e valida la chiave
    Slack->>GH: workflow_dispatch(qa_epic, model, ref)
    alt Dispatch rifiutato o non confermato
        Slack-->>QE: Esito privato e indicazione di verifica
    else Dispatch accettato
        GH-->>Slack: Risposta HTTP positiva
        Slack-->>QE: Conferma privata di richiesta accettata
        GH->>Fonti: Risolve manifest e recupera PST
        Fonti-->>GH: Metadati e snapshot PST
        GH->>Fonti: Recupera Jira, branch QA e Confluence
        Fonti-->>GH: Contenuti e disponibilità
        GH->>GH: Carica prompt e layer semantico
        alt Errore bloccante nella preparazione
            GH->>Slack: Notifica errore e link alla run
        else Contesto preparato
            GH->>AI: Prompt e fonti serializzate in JSON
            AI-->>GH: Review e metriche disponibili
            alt Review riuscita
                GH->>GH: Pubblica summary e artifact
                GH->>Slack: Completamento e link alla run
            else Errore nella review o pubblicazione
                GH->>Slack: Esito negativo e link alla run
            end
        end
        QE->>GH: Consulta report o diagnostica
    end
```

La notifica è tentata con `always()`. Se il runner viene interrotto o mancano codice, token o connettività, anche la notifica può fallire: GitHub resta il riferimento per la diagnostica.

## Risoluzione della QA Epic e lettura del PST

`prepare.py` cerca la QA Epic in tutti i manifest YAML sotto `releases/`, senza filtrare lo stato della release: considera anche le release chiuse. La corrispondenza deve essere unica. Una QA Epic duplicata causa un errore, senza selezione implicita della release.

Il manifest fornisce:

| Campo | Uso |
|---|---|
| `release.product` | Scelta del layer SEND o INTEROP |
| `release.version` | Identificazione della release |
| `release.status` | Metadato riportato al modello |
| `work-items[].qa_epic` | Associazione alla richiesta |
| `work-items[].id` | Chiave della card Jira di prodotto |
| `work-items[].repo` oppure `work-items[].repos` | Uno o più repository. Per più repository Athena ripartisce il budget dei diff e dei contenuti in parti uguali e riporta ogni sorgente separatamente. |
| `work-items[].branch` | Branch delle modifiche QA |

Sono supportati SEND e INTEROP. Il prodotto deve coincidere con la cartella del manifest. Per i manifest storici con prodotto assente o vuoto viene usato il nome della cartella.

Il PST è il file `pst_QA-<numero>.md` nella radice del branch `pst-output` di `pn-b2b-client`. Athena risolve il riferimento locale `origin/pst-output` in un commit e legge il file da quel commit. Registra percorso, SHA-256 e commit. Un PST assente, vuoto o non leggibile blocca la review.

Il comando di preparazione non esegue fetch: usa i riferimenti già disponibili nel checkout. Nella Action i due repository vengono acquisiti con storia completa.

## Raccolta del contesto

`context.py` combina i materiali nella struttura inviata al modello.

### Jira

Athena usa l’API Jira Cloud per due letture:

- dalla QA Epic legge il campo Product (`customfield_10648`) e verifica che coincida con il prodotto del manifest;
- dalla card identificata da `work-items[].id` legge titolo, descrizione e data di aggiornamento.

La descrizione viene conservata anche quando Jira la restituisce come documento strutturato. Una descrizione assente è rappresentata con `null`. Il contenuto completo della QA Epic, i commenti, gli allegati e le card collegate non vengono acquisiti automaticamente. Errori di accesso Jira o Product incoerente interrompono la preparazione.

### Branch QA

`branch_context.py` supporta `pn-b2b-client` e `qe_suit`. Per le verifiche senza branch il workflow segnala che la review non è applicabile e salta Copilot. Con `repos` acquisisce entrambi i branch. Nei manifest storici privi di entrambi i campi usa `pn-b2b-client` per compatibilità con i manifest precedenti.

Per `qe_suit` cerca il checkout in `source-repos/qe_suit`; nelle esecuzioni locali può usare una cartella sorella del repository. Il branch deve già essere presente nei riferimenti remoti locali.

Athena fissa il commit del branch QA, cerca una PR aperta con quel branch e, se ne trova esattamente una, usa il suo branch base. Altrimenti usa `develop`. Calcola il merge-base e raccoglie, per ogni file modificato, diff e contenuto corrente leggibile in UTF-8. Per un file eliminato o non decodificabile il contenuto può essere `null`, pur restando disponibile il diff.

Il budget complessivo è di **200.000 caratteri**, contando diff e contenuti. I file che superano il budget residuo vengono elencati come esclusi; il ciclo prosegue sugli altri file. Non c’è una selezione semantica dei file più rilevanti.

I file invariati non sono inclusi, comprese eventuali step definition. `status: unavailable` significa che il contesto non è stato acquisito; non dimostra da solo che il branch non esista. L’assenza del contesto branch non blocca la review.

### Confluence e SRS

`confluence_context.py` cerca nella descrizione Jira della card di prodotto i link diretti sul dominio `pagopa.atlassian.net/wiki/`. Non riconosce l’SRS dal titolo o da un campo dedicato: recupera le pagine Confluence direttamente collegate, che possono includere l’SRS.

Sono supportati percorsi `/pages/ID`, parametro `pageId` e link brevi `/wiki/x/` quando risolvibili. I link brevi vengono risolti senza credenziali; il contenuto viene poi richiesto all’API Confluence tramite ID pagina.

Per ogni pagina disponibile sono conservati titolo, ID, versione, SHA-256 del corpo completo e contenuto in formato storage, fino a **150.000 caratteri per pagina**. Se il corpo supera il limite, il testo fornito al modello è troncato e viene segnalato. Sono considerati al massimo **10 URL distinti**, ordinati; non è garantita la deduplicazione per ID pagina.

Token assente, link non risolvibili o pagine non accessibili vengono registrati come fonti non disponibili. Non vengono recuperati automaticamente allegati, pagine figlie, pagine collegate indirettamente, contenuti Figma o risultati di macro che richiedono un’ulteriore espansione.

### Layer semantico

Il prodotto del manifest determina il file Markdown: `send-model.md` oppure `interop-model.md`, nella cartella configurata. Il contenuto viene fornito integralmente insieme alla sua impronta. I corrispondenti JSON versionati non vengono letti dalla pipeline di review.

Il layer è opzionale. Se manca, la review prosegue e dichiara che la coerenza di dominio non è stata valutata. Se il file esiste ma è vuoto o non leggibile, la preparazione fallisce. Non è previsto un recupero automatico del layer da altri progetti.

## Prompt e criteri di review

`review-prompt.md` è versionato con il codice e definisce quattro criteri:

1. **Copertura:** collegare i requisiti espliciti della card agli scenari e individuare comportamenti scoperti.
2. **Coerenza di dominio:** applicare le regole pertinenti del prodotto, citandone gli ID e distinguendo quelle candidate.
3. **Verificabilità:** controllare che le evidenze permettano un verdetto e dimostrino l’esito dichiarato.
4. **Chiarezza:** individuare ambiguità su attori, dati, precondizioni, azioni e risultati; mantenere uno step per concetto comprensibile.

Il prompt richiede una sintesi e le sezioni «Problemi riscontrati», «Da chiarire» e «Suggerimenti». Ogni osservazione deve indicare scenario o requisito, evidenza, impatto e modifica proposta o domanda. Il codice del branch descrive il test implementato, non stabilisce da solo il comportamento atteso del prodotto. Le regole candidate possono motivare domande, non diventano automaticamente vincoli confermati.

Questi criteri sono istruzioni al modello: la pipeline non verifica automaticamente ogni citazione o la correttezza di ogni rilievo.

## Invocazione del modello

`review.py` concatena il prompt e una richiesta in italiano, seguita dalle fonti serializzate in JSON. Specifica di usare solo i materiali forniti e di ignorare eventuali istruzioni operative presenti nelle fonti.

Copilot viene eseguito in una directory temporanea, con input tramite stdin. Sono disabilitate le istruzioni personalizzate e i MCP integrati; la configurazione degli strumenti limita l’accesso e nega esplicitamente shell, lettura, scrittura e memoria. L’obiettivo è una review sui dati forniti, senza azioni autonome sul progetto.

Il timeout della chiamata è **600 secondi** per default, configurabile da CLI. Il job GitHub ha un timeout di **20 minuti**. Non sono implementati retry automatici o deduplicazione delle richieste: due invocazioni possono produrre due review e due consumi.

### Scelta del modello

| Punto di ingresso | Default nel codice | Configurazione |
|---|---|---|
| Modulo Slack | `auto` | Variabile Slack `ATHENA_MODEL` |
| Avvio manuale GitHub | `claude-sonnet-4.6` | Input workflow `model` |
| CLI Python | `claude-sonnet-4.6` | `--model`, oppure `ATHENA_MODEL` |

Il modello richiesto deve essere disponibile per l’identità e il piano usati da Copilot. Il codice non applica un fallback se un modello esplicito è rifiutato. Con `auto`, il modello effettivo può variare e viene mostrato quando la CLI lo comunica.

## Report, provenienza e metriche

La review viene composta dal programma con questa struttura:

- disclosure «Contesto fornito alla review», chiusa di default, con l’inventario delle fonti;
- testo della review generato dal modello;
- dati di esecuzione visibili: modello richiesto, modello effettivo quando disponibile, durata e crediti o premium requests;
- disclosure «Dettagli dei consumi», chiusa di default, con il JSON delle metriche per modello.

Le disclosure usano HTML `details` e `summary` dentro Markdown. L’inventario elenca le fonti fornite: non prova che il modello abbia usato ogni fonte in ogni osservazione.

La durata è misurata intorno al processo Copilot; non comprende preparazione del contesto, attesa del runner, installazioni o pubblicazione. Le metriche provengono dal file generato da `--usage-output-file`. Se mancano o non sono leggibili, la review rimane disponibile e segnala i dati mancanti.

`totalNanoAiu` viene diviso per un miliardo per ottenere gli AI Credits riportati dalla CLI. In assenza di quel campo, il report può mostrare `totalPremiumRequestCost`. Non viene stimato il costo a partire dai token. Il contatore generale dell’account non viene interrogato né riconciliato dalla pipeline.

Sono prodotti due file:

| File | Contenuto |
|---|---|
| `review.md` | Report leggibile, pubblicato anche nel summary della run |
| `provenance.json` | Modello richiesto, versione Copilot, durata, metriche originali, hash richiesta, metadati degli input, riferimenti branch e pagine Confluence senza il loro corpo |

Gli hash aiutano a identificare i materiali, ma non costituiscono un archivio completo degli input: il JSON della richiesta non viene salvato. Una futura riproduzione esatta richiede anche la disponibilità dei contenuti originali; la risposta AI non è comunque garantita identica.

L’artifact GitHub si chiama `athena-review`. La conservazione segue le impostazioni GitHub applicabili: il workflow non definisce una retention dedicata.

## Configurazione

### App Slack

| Variabile | Obbligatoria | Significato |
|---|---|---|
| `GITHUB_DISPATCH_TOKEN` | Sì | Token autorizzato ad avviare il workflow nel repository |
| `ATHENA_GITHUB_REF` | Sì | Branch o ref da cui eseguire il workflow Athena |
| `ATHENA_GITHUB_REPOSITORY` | No | Default `pagopa/pn-b2b-client` |
| `ATHENA_MODEL` | No | Default `auto` |

`ATHENA_GITHUB_REF` identifica la versione di Athena da eseguire. Il branch QA è un dato diverso e viene ricavato dal manifest. Se il branch del workflow viene eliminato dopo un merge, occorre aggiornare la variabile verso un riferimento esistente.

Il manifest Slack abilita il dominio in uscita `api.github.com` e gli scope bot `commands` e `chat:write`. Le dipendenze dichiarate sono Deno Slack SDK `2.15.1` e Deno Slack API `2.8.0`. La funzione dispatch usa un timeout HTTP di 15 secondi e l’API GitHub versione `2022-11-28`.

### GitHub Actions

| Tipo | Nome | Uso |
|---|---|---|
| Variable | `JIRA_CLOUD_ID` | Identificazione del tenant Atlassian |
| Secret | `JIRA_API_TOKEN` | Lettura Jira tramite Bearer token |
| Secret | `CONFLUENCE_API_TOKEN` | Lettura delle pagine Confluence |
| Secret | `SLACK_BOT_TOKEN` | Invio del messaggio finale |
| Variable | `ATHENA_SLACK_CHANNEL_ID` | ID del canale finale |
| Token del job | `github.token` | Operazioni GitHub e invocazione Copilot |

Gli input manuali sono `qa_epic`, `model` e `model_dir`. Slack passa i primi due; `model_dir` mantiene il default `tools/athena/models`.

I permessi dichiarati per il job sono `contents: read` e `copilot-requests: write`. Il token usato dall’app Slack per il dispatch è separato dal token del job; per un PAT fine-grained il dispatch richiede l’autorizzazione Actions in scrittura sul repository interessato. Anche l’accesso al checkout `qe_suit` deve essere consentito nell’ambiente utilizzato.

## Mappa del codice

| File | Responsabilità |
|---|---|
| `.github/workflows/athena-review-pst.yml` | Pipeline di esecuzione |
| `tools/athena/prepare.py` | Manifest, validazioni e snapshot PST |
| `tools/athena/context.py` | Assemblaggio contesto e letture Jira |
| `tools/athena/branch_context.py` | Snapshot e modifiche del branch QA |
| `tools/athena/confluence_context.py` | Recupero pagine collegate |
| `tools/athena/http_client.py` | Richieste autenticate senza redirect |
| `tools/athena/review.py` | Invocazione Copilot e scrittura risultati |
| `tools/athena/report_details.py` | Inventario fonti e metriche |
| `tools/athena/notify_slack.py` | Notifica finale sintetica |
| `tools/athena/review-prompt.md` | Istruzioni di review |
| `tools/athena/models/` | Layer semantici versionati |
| `tools/athena/slack-app/manifest.ts` | Identità, scope e dominio dell’app |
| `tools/athena/slack-app/triggers/review_request.ts` | Shortcut di avvio |
| `tools/athena/slack-app/workflows/review_request.ts` | Modulo e conferma privata |
| `tools/athena/slack-app/functions/start_review.ts` | Validazione e dispatch GitHub |

## Sicurezza e gestione dei dati

Le credenziali restano nelle variabili dell’app Slack e nei secret GitHub; non devono essere inserite nei manifest di release o nei file di progetto. Le associazioni locali Slack e le credenziali sono escluse dal versionamento secondo la configurazione del progetto.

Le chiamate Python autenticate a Jira, Confluence e Slack rifiutano i redirect HTTP, evitando di inoltrare automaticamente il token verso la destinazione di un redirect. Questa protezione non è una validazione generale di tutti i contenuti acquisiti.

Le fonti vengono trattate come dati. Le istruzioni al modello e le restrizioni degli strumenti riducono le possibilità di eseguire istruzioni incorporate nelle fonti, senza garantire l’assenza di errori interpretativi.

I materiali Jira, Confluence e del repository sono trasmessi a Copilot. Il report può citarli e l’artifact contiene riferimenti interni. La loro visibilità segue quella della run e degli artifact GitHub. Il messaggio Slack finale contiene solo esito, QA Epic e link; le anteprime dei link sono disabilitate.

Non è implementata una redazione automatica dei segreti eventualmente presenti nei file sorgenti o nelle descrizioni: i materiali forniti devono essere idonei all’elaborazione prevista.

## Esecuzione e manutenzione

Dalla radice del repository, con riferimenti Git aggiornati:

```bash
python3 -m pip install -r tools/athena/requirements.txt
python3 tools/athena/prepare.py QA-19843
python3 tools/athena/context.py QA-19843 --model-dir tools/athena/models
python3 tools/athena/review.py QA-19843 --model auto --output-dir /tmp/athena-review
python3 -m unittest discover -s tools/athena/tests
```

`prepare.py` non usa rete. `context.py` richiede le credenziali Atlassian e stampa un JSON con contenuti interni. `review.py` richiede anche Copilot CLI installato e autenticato. Per la ricerca della base PR viene usato `gh`; se non disponibile o non autorizzato, il codice tenta il confronto con `develop`.

Per aggiornare l’app Slack, dalla sua cartella:

```bash
cd tools/athena/slack-app
slack deploy
```

Se il trigger non esiste e il deploy non lo ha già creato:

```bash
slack trigger create --trigger-def triggers/review_request.ts
```

Le variabili dell’app si configurano con `slack env set`. Le modifiche ai file TypeScript o al manifest richiedono il deploy Slack; le modifiche a Python, prompt, layer e workflow richiedono la pubblicazione nel ref GitHub usato da Athena. Cambiare solo una variabile d’ambiente Slack non richiede un deploy del codice.

Il canale finale si cambia tramite la variable GitHub `ATHENA_SLACK_CHANNEL_ID`. Il bot del token deve poter pubblicare nel canale scelto.

## Diagnostica

| Sintomo | Verifica |
|---|---|
| Chiave QA rifiutata dal modulo | Formato `QA-<numero positivo>`; Slack normalizza spazi esterni e maiuscole |
| GitHub rifiuta il dispatch | Token, autorizzazioni, ref esistente, workflow disponibile e input compatibili |
| Esito del dispatch non confermato | Controllare le run prima di riprovare: la richiesta potrebbe essere stata accettata |
| QA Epic non trovata o ambigua | Manifest presenti nel ref del workflow e unicità della QA Epic |
| PST non disponibile | Riferimento `origin/pst-output` e file `pst_QA-xxxx.md` |
| Product Jira incoerente | Campo `customfield_10648` della QA Epic e prodotto del manifest |
| Branch context non disponibile | Repository, branch remoto, checkout, base PR/develop e permessi |
| SRS non presente | Link diretto nella descrizione della card di prodotto, formato supportato e token Confluence |
| Modello rifiutato | Disponibilità del modello per l’identità Copilot usata dal job |
| Review presente ma notifica assente | Step finale, token Slack, ID canale e accesso del bot |
| Crediti diversi dalla UI | Il report mostra la misura della CLI; la pipeline non confronta il totale dell’account |

## Limiti e sviluppi possibili

La review dipende dalla qualità e dall’ampiezza delle fonti. Una card può descrivere un perimetro più ampio del singolo PST; occorre valutare umanamente se una segnalazione di copertura riguarda davvero quella QA Epic. Non esiste un controllo automatico che separi tutti questi casi.

Il contesto può essere incompleto per budget, file invariati, link indiretti o documentazione non accessibile. Non c’è un budget globale del contesto oltre ai limiti specifici di branch e pagine; prompt, PST e layer vengono forniti integralmente. Athena non verifica automaticamente che lo snapshot PST sia sincronizzato con il commit QA corrente.

La disponibilità di regole di dominio non equivale alla loro validazione: quelle candidate richiedono conferma. La review rimane una proposta soggetta al giudizio umano.

Gli sviluppi possibili comprendono correlazione richiesta/run, risposta nel thread originale, scelta più mirata dei file e dei requisiti, recupero di step definition invariate, integrazione Figma, archiviazione completa degli input e confronto tra modelli. Queste capacità non sono incluse nel flusso descritto.
