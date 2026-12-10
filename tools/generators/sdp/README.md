# sdp_generator

Genera il **Service Delivery Plan** dal manifest della release e lo pubblica
su Confluence. **La pubblicazione è il comportamento predefinito**, senza
`--apply`. Usare `--dry-run` per un'anteprima Markdown offline senza scritture.

## Esecuzione locale

Dalla radice del repository, con Python 3.10 o superiore:

```bash
python3 -m pip install -r tools/generators/sdp/requirements.txt
python3 tools/generators/sdp/sdp_generator.py releases/template.yaml --dry-run

# Pubblicazione di una release reale
python3 tools/generators/sdp/sdp_generator.py releases/send/2.26.0.yaml
```

Per una release reale sostituire il percorso con
`releases/<prodotto>/<versione>.yaml`. Usare il nuovo
[template](../../../releases/template.yaml) e le relative
[istruzioni](../../../releases/README.md): i manifest storici potrebbero non
contenere i dati richiesti e non vengono migrati automaticamente.

L'anteprima accetta tutti gli stati: `draft`, `planned`, `in-progress`,
`execution`, `closed`. Anche in `draft`, questa prima versione richiede i campi
obbligatori del nuovo schema per produrre una tabella completa.
Per pubblicare impostare le variabili di ambiente `JIRA_CLOUD_ID` e
`CONFLUENCE_API_TOKEN` e `JIRA_API_TOKEN`. Non inserire credenziali nel manifest.
Il comando non modifica manifest, Jira o branch.

## Documento prodotto

- Prodotto, versione, trimestre, stato e descrizione della release.
- Calendario degli ambienti indicati in `delivery`.
- Una riga per attività QA, identificata da `id` e `sequence`: work item, QA Epic,
  strategie, effort in giorni uomo, risorse e ruoli, priorità e PST.
- Sezione separata per note, rischi e dipendenze.
- Riepilogo delle attività e delle stime, data di aggiornamento e manifest sorgente.
- Tabella separata delle esclusioni, con work item e motivazione.

L'output usa l'ordine del manifest. `sequence` resta nel manifest per identificare
le attività, ma non viene mostrato come colonna nell'SDP. Repository e branch servono ai generatori
e non sono colonne della tabella SDP. Il manifest mantiene l'effort numerico; la colonna effort mostra solo la taglia
(es. `S`), senza il valore numerico. Il riepilogo continua a sommare le stime del manifest. Le soglie sono XSS = 0, XS fino a 1, S fino a 3, M fino a 5,
L fino a 7, XL fino a 10, XXL oltre 10. Ogni fascia esclude il limite superiore
della precedente. Lo zero è ammesso e indica nessun effort aggiuntivo attribuito al work item; il campo vuoto è Da stimare.

Effort, ruoli e strategie usano badge XHTML con palette condivisa con la legenda,
in H6 compatto. Nelle legende uno spazio tipografico (EM SPACE) separa i badge, fuori dallo sfondo colorato. TA è blu, TM verde; le strategie seguono i colori della legenda.
OUT OF QA SCOPE resta una voce esplicativa: le esclusioni si compilano in
`out_of_scope`, non in `strategies`. Il riquadro della legenda descrive il
perimetro dell'effort. La resa degli stili inline va verificata su Confluence,
che può normalizzarli durante la pubblicazione.

L'anteprima `--dry-run` è offline: non legge Jira e non verifica i PST.
In pubblicazione, `JIRA_API_TOKEN` e `JIRA_CLOUD_ID` consentono di recuperare
il summary di prodotto quando `title` è vuoto e lo stato delle QA Epic.
Il manifest non viene modificato. Errori di lettura interrompono la pubblicazione.

Il titolo non viene ripetuto nel corpo della pagina. Le chiavi delle coppie
chiave: valore sono in grassetto e i separatori usano il trattino semplice.
La colonna Work item Prodotto identifica la card di prodotto; la colonna
Effort ha una larghezza richiesta di 90 px.
Le celle delle tabelle, incluse le intestazioni, usano H6; titoli e paragrafi
della pagina mantengono la formattazione normale. Le colonne Attività e Stato QA
sono omesse: i link Jira sono Smart Link inline, risolti da Confluence secondo
i permessi del lettore. In anteprima Markdown restano link normali.

La tabella contiene link alle issue Jira e ai PST verificati nel repository
`pagopa/pn-b2b-client`, branch `pst-output`, file `pst_<QA-Epic>.md`.
Il workflow usa `GITHUB_TOKEN` in sola lettura; un file non trovato è indicato
come non disponibile. Altri errori GitHub interrompono la pubblicazione.
Note, rischi e dipendenze sono riportati in H6 sotto la tabella, solo quando compilati.
Il link **Dettagli** accanto al work item porta al blocco della relativa attività nella stessa pagina.

Il riepilogo conta le attività del manifest (non le Epic distinte): categorie
Jira `new`, `indeterminate`, `done` corrispondono a Da avviare, In corso,
Completate. Le attività senza Epic sono Da avviare; categorie mancanti o
sconosciute sono Stato non disponibile. Lo stato della singola Epic è mostrato dallo Smart Link inline di Confluence.
L'effort somma solo le stime presenti e indica quante attività sono da stimare;
non include esecuzione e analisi esiti e non misura il successo dei test.
La pagina riporta data e ora Europe/Rome e il link al manifest (commit della
run GitHub, oppure branch develop per esecuzioni locali).

## Validazione ed errori

Prima di generare il documento vengono verificati campi obbligatori, stati,
strategie, priorità, ruoli, date, stime positive, coppie `(id, sequence)` e
`(id, qa_epic)` univoche, esclusioni univoche e separate dal perimetro QA.
Sono rifiutati anche chiavi YAML duplicate e `status` nei work item: lo stato
QA dovrà provenire dalla QA Epic. Le liste facoltative, se presenti, devono
essere liste; `dependencies` ammette anche il valore vuoto/null. Sono accettate release con sole
esclusioni (`work-items: []`).

Gli errori vanno su stderr con exit code 1, senza SDP parziali su stdout.
In anteprima il documento va su stdout; in pubblicazione viene stampato
l'esito con l'ID pagina. Il generatore non salva file locali. I testi vengono
escapati in Markdown per l'anteprima e XHTML per Confluence.

## Pubblicazione Confluence

Le regole seguenti sono riportate in [config.yaml](config.yaml).
La CLI legge la configurazione per pubblicare. Il workflow include una pianificazione
giornaliera alle 17:00 `Europe/Rome`, oltre all’avvio manuale.

| Aspetto | Regola |
| --- | --- |
| Cartella padre | `3459022926` (`parent_type: folder`, `parent_id` in configurazione) |
| Granularità | Una pagina per prodotto e versione della release |
| Titolo | `{version} {product} - Service Delivery Plan`, applicato anche agli aggiornamenti |
| Identificazione | Titolo esatto nello spazio QA |
| Prima esecuzione | Creazione della pagina se manca |
| Esecuzioni successive | Aggiornamento della stessa pagina, senza duplicati |
| Contenuto generato | Sostituito a ogni aggiornamento; usare aggiornamenti versionati per conservare la cronologia |
| Pianificazione | Ogni giorno alle 17:00, fuso `Europe/Rome`, rispettando ora solare e legale |
| Stati pubblicabili | `planned`, `in-progress`, `execution` |
| Release escluse | `draft` (anteprima disponibile) |
| Release `closed` | Una pubblicazione finale riuscita, poi esclusione dagli aggiornamenti automatici |

I manifest legacy chiusi, privi sia di `product` sia di `quarter`, sono esclusi
prima della validazione e della pubblicazione, anche se selezionati manualmente.
Possono così essere conservati come prove storiche senza migrazione al nuovo formato.

La ricerca usa il filtro API per titolo esatto nello spazio della cartella QA,
senza scaricare i contenuti di tutte le pagine. Il titolo identifica l'SDP:
non modificarlo manualmente. Se manca viene creata una pagina, se esiste viene
aggiornata. Un titolo rinominato non viene riconosciuto. Il vecchio marcatore
d'identità non serve più e viene eliminato al successivo aggiornamento.
La pubblicazione si ferma in caso di risultati duplicati, pagina archiviata o
spostata fuori dal contenitore previsto. Il contenuto manuale viene sostituito.

Per una release `closed`, il controllo della pubblicazione finale avviene
prima di interrogare Jira e GitHub. Se già pubblicata, non vengono letti titoli,
stati o PST. Sono riconosciuti anche i marcatori di chiusura del formato precedente.

Il marcatore di chiusura viene scritto insieme al contenuto: una scrittura
fallita non registra il successo. Se una release torna attiva e viene
pubblicata, il marcatore viene rimosso; una successiva chiusura produce
un nuovo aggiornamento finale. Una release chiusa mai pubblicata crea
direttamente la pagina finale.

In caso di timeout durante la scrittura, verificare la pagina prima di
riprovare: il server potrebbe aver completato l'operazione. Gli errori e
i conflitti di versione non vengono ritentati automaticamente.

## Workflow giornaliero e manuale

Il trigger `schedule` in `.github/workflows/sdp-generator.yml` usa `0 17 * * *`
con timezone `Europe/Rome`, gestendo automaticamente ora solare e legale.
Si attiva quando il workflow è sul branch predefinito e usa i manifest di quel branch.
GitHub può ritardare l’avvio rispetto all’orario previsto.
La sezione `schedule` di `config.yaml` è descrittiva: per cambiare l’orario
va aggiornato anche il trigger del workflow.

La run giornaliera elabora i file `.yaml` in `releases/send/` e `releases/interop/`,
escludendo il template e le release `draft`. Pubblica gli stati `planned`,
`in-progress`, `execution` e la chiusura finale delle release `closed`;
quelle già finalizzate vengono saltate prima delle letture Jira/GitHub.
Un errore su un manifest non blocca gli altri, ma rende fallita la run complessiva.


Da **Actions → Generate SDP → Run workflow**, selezionare il branch e `scope`:

- `single`: specificare prodotto (`send` o `interop`) e nome del manifest senza
  `.yaml`; entrambi sono necessari in questa modalità.
- `all-active`: elabora le stesse release della schedulazione, incluse le
  chiusure finali previste. Prodotto e nome del manifest vengono ignorati.

Lasciare `dry_run` disattivato per pubblicare, attivarlo per l'anteprima.
Il workflow usa `vars.JIRA_CLOUD_ID`, `secrets.CONFLUENCE_API_TOKEN`,
`secrets.JIRA_API_TOKEN` e il token GitHub in sola lettura.
Deve essere presente sul branch predefinito per essere avviabile dall'UI.

Le esecuzioni del workflow sono serializzate anche tra branch diversi.
Non avviare pubblicazioni concorrenti dalla CLI e da GitHub: Confluence
non offre una creazione atomica per identità SDP.

## Verifica

```bash
python3 -m unittest discover -s tools/generators/sdp/tests -v
```

## Accesso Confluence

Il token dedicato richiede `read:folder:confluence` per la cartella padre,
`read:page:confluence` e `write:page:confluence` per le pagine.
L’utenza deve avere accesso al contenitore configurato.
Il controllo diagnostico resta disponibile in locale, senza scritture:

```bash
python3 tools/generators/sdp/check_confluence.py
```

Usa `JIRA_CLOUD_ID` e `CONFLUENCE_API_TOKEN`; il token Jira non è un fallback.
Il workflow diagnostico separato è stato rimosso.
