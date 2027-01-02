# Release Recap

Recap informativo e in sola lettura. Stampa blocchi Markdown a console,
con QA Epic, PN/PIN e persone nel titolo, confronto effort nella riga
successiva ed esito in evidenza. PR, PST e altre segnalazioni sono separati
dal confronto; i collegamenti rimangono disponibili anche nel messaggio Slack.
Le attività sono ordinate alfabeticamente per nome completo delle risorse
assegnate nel manifest, ignorando maiuscole e accenti. Le attività senza
risorse definite sono in fondo. A parità di assegnatari si ordinano per QA Epic.
Un'intestazione per assegnatario separa i gruppi di attività, anche nel thread
Slack. Le attività condivise da più persone mantengono un gruppo distinto.
Su Slack si usano blocchi nativi: intestazione grande `👤 Nome Cognome`,
divider tra persone e sezioni di testo per le attività. Il nome non viene
ripetuto nel titolo di ciascuna attività del gruppo e le segnalazioni distinguono
criticità 🔴 e warning 🟠. Il testo completo resta come fallback accessibile.
Le segnalazioni non fanno fallire il comando e non costituiscono approvazioni.

## Esecuzione locale

Dalla radice di `pn-b2b-client`, con Python 3.13, Git e le dipendenze installate:

```bash
python3 -m pip install -r tools/release_recap/requirements.txt
python3 tools/release_recap/recap.py \
  --product interop --release 2.26.0 \
  --source-repo qe_suit=../qe_suit --github
```

Omettere `--product` e `--release` per tutte le release attive. Sono considerate
`planned`, `in-progress` ed `execution`; `draft` e `closed` sono escluse.
`--github` abilita letture tramite `gh` autenticato: PR aperte dei branch QA
verso `develop` e ultime run PST/SDP su `develop`. Senza questa opzione il
comando non contatta GitHub e indica i dati come non disponibili.
Le PR aperte sono lette una volta per repository e riutilizzate per tutti
i branch della run, anche in caso di errore di rete. Sono considerate le PR
interne verso `develop`, non quelle da fork. La lettura è limitata a 1.000 PR
per repository: se il limite è raggiunto, un branch non trovato viene indicato
come dato non disponibile, senza dichiarare che la PR non esista.

I manifest sono letti dal workspace corrente. Il controllo della presenza
dei branch e dei PST usa i riferimenti Git locali. Per aggiornarli prima:

```bash
git fetch origin
git -C ../qe_suit fetch origin
```

Con `--github`, il recap legge anche l’attività dei branch nella giornata
del recap (ora italiana). Le statistiche usano gli oggetti Git locali.
Se mancano gli estremi di un push, il recap scarica il riferimento del branch in un
repository temporaneo, riutilizzato per i branch dello stesso repository
e rimosso al termine del report. Il checkout originale
rimane in sola lettura. Il calcolo usa gli SHA originali del push. Se gli oggetti
non sono raggiungibili dal riferimento scaricato, per esempio dopo un force push, il recap
riporta il push con il dettaglio dei commit non verificabile.

Se la realizzazione dei test termina oggi e Jira indica una QE Epic da avviare
o in corso, il Daily segnala in rosso l’assenza verificata di nuovi commit
pubblicati oggi, PR e PST. Il PL verifica eventuali impedimenti. Un dato
non verificabile non equivale a un’assenza. In presenza di evidenze, il recap
invita il contributor a verificare lo stato Jira. Le date di sola esecuzione
non determinano la scadenza della realizzazione dei test.

Nelle release `in-progress`, per le QE Epic in corso con realizzazione dei test
pianificata oggi, un avviso arancione ricorda di pubblicare le modifiche
entro fine giornata se, al momento del recap, non risultano nuovi commit
sui branch dedicati. Per più repository basta un contributo su uno di essi.
Un commit creato nei giorni precedenti e pubblicato oggi conta come pubblicazione.
L’avviso di scadenza distingue la data del push dalla data di creazione del commit.
La sola creazione del branch
e i merge senza altri commit non bastano. Il primo push viene confrontato
con `origin/develop`. Dati incompleti non giustificano un avviso di mancato
push. Il controllo riguarda il branch, non attribuisce il lavoro a una persona.
Per le QE Epic completate una PR ancora aperta o l'assenza di una PR
integrata sul repository identificato richiedono una verifica dell'integrazione.

### Aderenza alla pianificazione

Il Daily confronta i push pubblicati da mezzanotte al momento del recap
(ora italiana) con le attività di realizzazione dei test previste oggi per
ciascun contributor della release. Esclude le sole NRT, le esecuzioni
`Ex-`, le stime zero, le attività senza branch e i riferimenti di calendario
ambigui. Il riepilogo conta una sola volta ogni persona per release.

- 🟢 La persona ha pubblicato modifiche su tutte le QE Epic previste.
- 🟡 La persona ha pubblicato modifiche su alcune delle QE Epic previste.
- 🟠 La persona ha pubblicato modifiche solo su altre QE Epic identificate.
- 🔴 Il recap non ha rilevato push con nuovi commit, esclusi i merge.
- ⚪ Il recap non può valutare la corrispondenza per dati mancanti o ambigui.

Conta l'account che ha eseguito il push. La tabella `LOGINS` in
`contributor_activity.py` elenca gli alias verificati. Il recap usa il
repository e il branch indicati dal manifest o una singola chiave QA nel
nome del branch. Una chiave in conflitto con il manifest rende l’esito
non valutabile. Per una QE Epic multirepository basta un contributo in
uno dei due repository. Il conteggio indica push, non singoli commit.

La sezione PL distingue i push su altre attività, quelli di solo merge
e quelli con commit non verificabili. Un'attività differente può essere
pianificata su un'altra release. Il contributor verifica le priorità e
aggiorna il calendario. Il PL valuta gli effetti sugli impegni e sulle
dipendenze. I dati Git non misurano il tempo lavorato o la qualità dei test.

Il controllo riusa le pagine GitHub giornaliere (`time_period=day`) già
lette per i branch e verifica gli oggetti Git locali. Le note per persona
non aumentano il conteggio degli avvisi per attività del messaggio Slack.

I PST sono letti da uno snapshot di `origin/pst-output`, senza checkout.
Si verifica il contenuto rispetto all'hash salvato in `.state`; i warning
già presenti nel documento restano segnalati. L'assenza del PST non dimostra
l'assenza di scenari e una PR approvata non certifica l'intero piano aggregato.

Se il PST manca durante una release `in-progress`, il recap controlla anche le PR
aperte in Draft o in review sui branch dedicati. Usa il diff locale del commit
della PR rispetto a `origin/develop`, senza altre chiamate GitHub. Segnala lo slash
superfluo in `@work-item:/QA-123` e gli scenari manuali senza tag work-item
quando cambia il tag o il titolo dello scenario. Se il diff o il parsing non
sono disponibili, conserva la segnalazione generica sul PST.

`--check-inputs` aggiunge il confronto con il fingerprint del generatore,
solo per le release `in-progress`. Il confronto include la base Git dei branch
secondari. Con `--github` usa le stesse sorgenti del workflow Generate PST
(PR aperta verso `develop` oppure `origin/develop`) e verifica il commit della PR.
Offline confronta i branch configurati nei checkout locali, come il generatore
senza `--resolve-pr-sources`. Può essere costoso. Una differenza negli
input non dimostra una modifica degli scenari. In `planned` ed `execution`
l'aggiornamento automatico del PST non è previsto.

La realizzazione dei test comprende la scrittura degli scenari e l’eventuale
implementazione dei test automatici. In revisione, pronti per l’esecuzione
o in esecuzione, i test mantengono le date pianificate senza avvisi di ritardo
sulla realizzazione dei test. Lo stato corrente non prova quando è terminato il lavoro.
In revisione il recap segnala le PR ancora in Draft o con modifiche richieste.
Se Jira indica che i test sono pronti per la revisione, il recap mostra anche
le attività con la prima allocazione futura e invita le persone coinvolte a
verificare il tempo ancora previsto per la realizzazione. Il totale considera
solo le date successive a oggi nel periodo letto ed esclude le esecuzioni
`Ex-`. Ogni contributor aggiorna il proprio calendario tenendo conto delle
eventuali modifiche richieste. Il PL verifica scadenze e dipendenze.

Il report usa frasi brevi e link `Leggi PST`, `Leggi PR`, `Apri run`.
Per ogni attività mostra le risorse pianificate da `resources` (nome e ruolo
TA/TM) e l'effort previsto da `size` in gg/uomo. Non legge assegnatari o
ore lavorate da Jira e non ripartisce la stima tra più persone. Nel recap, zero indica «solo esecuzione».
Se manca la stima, il recap presume «solo esecuzione» salvo che il calendario
mostri una realizzazione dei test attribuibile agli assegnatari. In quel caso usa la
data della realizzazione dei test anche se esiste una successiva esecuzione, mostra
«stima mancante» e non calcola lo scostamento. Il dato nel manifest resta
assente e il riepilogo del PL esclude questa attività dal conteggio
«solo esecuzione». Stime non numeriche o negative
sono segnalate come non valide. La stima riguarda analisi/progettazione e
implementazione, non l'esecuzione o l'analisi degli esiti.
Per le [verifiche senza branch](../../releases/README.md#verifica-senza-branch) il Recap mantiene pianificazione e stato Jira e omette i controlli su branch, PR, commit e PST.
Con `repo`, `PR non presente` indica che non ci sono PR aperte verso `develop`.
Con `--github`, il recap cerca anche le PR integrate su `develop` per le
QE Epic completate. Se mancano sia il branch sia le PR aperte o integrate
nel repository dichiarato (o in quello predefinito quando manca `repo`),
il recap cerca lo stesso branch e le PR nell’altro repository. Il branch deve coincidere esattamente, contenere la chiave
della QE Epic e non essere associato ad altre Epic. Le PR da fork non
sono considerate. Se la verifica fallisce, il recap non deduce che il
repository sia errato.

La segnalazione compare nel dettaglio dell’attività e nelle note del
Principal Lead, con un solo warning per work item. Per le attività senza
pianificazione, già riservate al PL, compare solo nelle note. Il manifest
rimane invariato.

Con `repos`, il Recap mostra effort e PST una sola volta e verifica ogni repository
separatamente. Se trova una PR integrata verso `develop`, la segnala e omette
gli avvisi sul branch eliminato e sulla PR mancante. Se un'Epic ricorre su più attività, viene riportato
anche il work item per distinguere le stime.
I controlli ordinari riusciti non sono ripetuti su ogni riga; avvisi,
integrità non corrispondente e dati non disponibili restano visibili.

Il comando locale invia su Slack solo con `--send-slack`; non scrive su
Jira/Confluence e non modifica Git.

## Confronto con il calendario Google Sheets

SEND e INTEROP condividono una sola lettura per run del documento `SCHEDULAZIONE`, scheda
`Allocazione risorse`, con il service account in sola lettura già
usato da Gateboard. Non modifica il foglio e non legge chiavi dal Portachiavi.

```bash
python3 -m pip install -r tools/release_recap/requirements.txt
python3 tools/release_recap/recap.py \
  --product interop --release 2.26.0 --source-repo qe_suit=../qe_suit \
  --schedule-credentials "/percorso/drive-credenziale.env" --github
```

`--schedule-credentials` accetta il JSON del service account o il file
`drive-….env` di Gateboard. Non ne stampa il contenuto. In alternativa,
`--schedule` legge il secret `GOOGLE_SERVICE_ACCOUNT_JSON` dall'ambiente.
Per sostituire il documento indicare `--spreadsheet ID` insieme a `--product send`
o `--product interop`. L’opzione `--sheet` cambia il nome della scheda per tutti
i prodotti selezionati.

Il report mostra periodo effettivamente letto, effort di realizzazione dei test
pianificato sulle sole risorse assegnate nel manifest, prima/ultima data e
differenza rispetto a `size`. QA Epic e PN/PIN sono sempre mostrati insieme.
Le allocazioni delle altre persone sono elencate separatamente, con fase,
giornate e periodo, e non entrano nello scostamento o nelle date dell'attività
corrente. Non sono automaticamente considerate storico: potrebbero indicare
anche un'assegnazione da aggiornare. Senza risorse definite, o se manca la
realizzazione dei test di parte delle risorse assegnate, il confronto è indicato come
non disponibile o incompleto. Le righe
persona e le colonne data sono riconosciute dal foglio; in assenza di
intestazione persona si cercano corrispondenze esatte dei nomi normalizzati
del manifest, senza attribuzioni per somiglianza.

Il recap esclude dai dettagli e dai conteggi le attività con sole strategie
NRT, comprese quelle AD-HOC. Con calendario disponibile, per le attività
non completate si usa la prima data di realizzazione dei test sugli assegnatari o,
per «solo esecuzione», la prima data con `Ex-<Jira Key>`. Se la data è
successiva a oggi, l’attività è nascosta. Se manca, compare una sola volta
a fine release nella sezione «Principal Lead · Riepilogo release», sotto «Attività da pianificare».
Il riepilogo conta i work item del manifest, anche quando condividono la stessa
QE Epic. Il totale della release comprende i soli NRT esclusi, i futuri tra
i restanti e i work item del recap (assegnatari e attività da pianificare).
La sola esecuzione è un dato trasversale. Il riepilogo distingue stime zero
e assenti e indica quanti di questi work item sono già esclusi come solo NRT.
I riferimenti ambigui restano visibili senza attribuzione automatica.

Come in Gateboard, `PIN-…`/`PN-…` rappresentano realizzazione dei test e `EX-PIN-…`/
`EX-PN-…` esecuzione. Il calendario condiviso in `tools/qe_core/allocation_calendar.py` calcola
la capacità per persona e data. Una giornata lavorativa vale 8 ore.
Sabato, domenica e festività nazionali italiane (inclusi Pasquetta e il 4 ottobre
dal 2026) hanno capacità zero, indipendentemente dal colore della cella.
Su una riga dedicata, `ASSENTE` o `ASSENZA` azzera la disponibilità anche per
le festività opzionali. `ASSENTE(2)` la riduce a 6 ore. Le attività nei giorni
non lavorativi o di assenza totale generano un avviso e sono escluse dai totali.

La disponibilità residua viene divisa in parti uguali tra le chiavi distinte
senza quota, incluse `QA-…` e le chiavi degli altri progetti nel formato
lettere-trattino-cifre. Il testo libero accanto alle chiavi è una nota.
Da solo impegna la disponibilità residua come “Altre attività”.
Le ore libere sono assegnabili per oggi e per le date future. Diventano
inutilizzate dal giorno successivo secondo il fuso `Europe/Rome` anche
quando Google Sheets omette le celle vuote a fine riga.
Con cinque PN ciascuno riceve 0,2 gg.
Una quota esplicita dopo la chiave (es. `PN-123 (2h)`, `PN-123 25%` o
`PN-123 0,25 gg`) viene riservata prima di ripartire il residuo.
Se nella stessa cella compaiono `PIN-1 (2h)` ed `Ex-PIN-1`, il recap conta
una sola esecuzione di 2 ore, in qualsiasi ordine. Se anche `Ex-PIN-1`
specifica una quota, prevale quella di esecuzione.
Le percentuali e le frazioni di giornata restano riferite a 8 ore.
Il recap segnala le quote nulle e gli impegni superiori alla disponibilità
netta, mantenendo le ore esplicite per misurare l’eccesso.
Si sommano i contributi di persone diverse. I duplicati della
stessa persona, data, riferimento e fase sono segnalati e non ricontati.
L'esecuzione rimane fuori dal confronto con la stima di realizzazione dei test.

`--schedule-from AAAA-MM-GG` e `--schedule-to AAAA-MM-GG` limitano il periodo.
Senza limiti viene letto l'intero calendario: verificare che sia il periodo
appropriato se lo stesso riferimento Prodotto viene riutilizzato nel tempo.
Riferimenti condivisi da più attività delle release attive sono segnalati
come ambigui e non attribuiti automaticamente alla singola QA Epic.

### Avvisi per la Daily

Il riepilogo Slack distingue pianificazione e avanzamento. I conteggi
indicano segnalazioni, quindi uno stesso work item può contribuire a più voci.
Il dettaglio rimane nel thread, sotto l’assegnatario.

Dalla revisione in poi, se il calendario prevede almeno un giorno e oltre il
20% in meno della stima, il recap mostra in blu l’efficienza potenziale
al posto dello scostamento arancione. Il confronto richiede un calendario
senza filtri di data, nessuna ulteriore giornata di realizzazione prevista
e allocazioni di realizzazione attribuibili ai soli assegnatari.
La nota non entra nel conteggio degli avvisi. Il recap non misura il tempo effettivo
e non certifica la performance individuale. Gli avvisi su PR, PST e Xray restano attivi.

| Controllo | Quando scatta | Livello |
| --- | --- | --- |
| Pianificazione assente | Nessuna allocazione della fase richiesta sugli assegnatari nel periodo letto | 🟠 in `planned`, 🔴 in `in-progress` |
| Scostamento | Realizzazione dei test oltre il 20% in più della stima, oppure oltre il 20% in meno con almeno un giorno di differenza | 🟠 |
| Finestra di validazione | Ultimo giorno di realizzazione dei test successivo alla data del primo ambiente tra `dev` e `prod` in `delivery` | 🔴 |
| Termine superato | Ultimo giorno di realizzazione dei test passato e categoria Jira `new` o `indeterminate` | 🔴 |
| Evidenze mancanti | Trascorso almeno un giorno di calendario dal primo giorno di realizzazione dei test, ove siano previsti PR e PST | 🔴 se manca il PST, 🟠 se manca solo la PR |

I primi tre controlli si applicano in `planned` e `in-progress`, gli ultimi due
solo in `in-progress`. Le attività completate (categoria Jira `done`) e i
riferimenti ambigui sono esclusi. Le allocazioni di esecuzione e di persone
diverse dagli assegnatari rimangono separate dalla realizzazione dei test.
Una PR già integrata verso `develop` è considerata presente. Se mancano sia
PR sia PST, compare una sola criticità. Le letture fallite di GitHub non sono
prova di assenza. Se il calendario è disattivato o illeggibile, il messaggio
principale indica che i controlli non sono stati eseguiti.

Se il pianificato è inferiore alla stima di meno di un giorno, il recap
mostra stima e pianificazione senza riga di scostamento né relativo avviso.
La tolleranza non si applica agli sforamenti o alla pianificazione assente.
Le giornate sono mostrate con al massimo due decimali. Il confronto usa
i valori prima dell’arrotondamento per la visualizzazione. Con filtri di periodo
il recap non genera warning percentuali. Con una data finale esplicita
non segnala come critica una scadenza che potrebbe essere troncata dal filtro.
Se la realizzazione dei test copre solo parte degli assegnatari, il confronto con la stima
è incompleto e il termine non genera una criticità. Il primo ambiente di
validazione è normalmente `test` per SEND e `qa` per INTEROP. Se manca la sua
data il controllo della finestra viene omesso.

Per la Action, attivare `include_schedule` e configurare il secret
`GOOGLE_SERVICE_ACCOUNT_JSON` con il JSON del service account. Sono disponibili
anche `schedule_from` e `schedule_to`. Il nome del file locale non viene
copiato nel workflow. Un problema di lettura non blocca il resto del recap.

## Prova Slack da locale

```bash
python3 tools/release_recap/recap.py \
  --product interop --release 2.26.0 \
  --source-repo qe_suit=../qe_suit --github --send-slack
```

Legge `SLACK_BOT_TOKEN` dall'ambiente. Se non è impostato e il terminale è
interattivo, lo richiede con input nascosto. Il secret GitHub non è leggibile
automaticamente dal computer locale: serve avere il token del bot.
Non passare token negli argomenti del comando e non inserirli nel repository.

Il canale predefinito è `C0CNVGFFP8T`; `--slack-channel` consente di specificarne
un altro. Ogni esecuzione con `--send-slack` apre un nuovo thread per release:
il messaggio principale contiene release, stato, work item per categoria Jira e conteggi
per severità e area. Un'unica risposta contiene tutte le attività, i dettagli delle
altre allocazioni e il contesto/generatori. Solo se il dettaglio supera
38.000 caratteri nel formato Slack o 50 blocchi nativi, viene diviso in più risposte ai confini
dei paragrafi o delle righe, senza scartare contenuti. Una singola riga troppo
lunga viene rifiutata prima di qualsiasi invio. Le risposte non sono
ritrasmesse nel canale. I thread delle esecuzioni precedenti non vengono aggiornati.
Senza release attive non viene pubblicato alcun messaggio.

L'invio è sequenziale, con almeno 1,1 secondi di pausa tra messaggi, oltre al
tempo delle richieste. Normalmente sono due messaggi per release. Il token è lo stesso bot già usato nelle
Action; locale e workflow condividono il medesimo codice di pubblicazione.
Gli errori Slack fanno fallire l'invio; in caso di esito incerto controllare
il canale prima di riprovare, poiché non vengono effettuati retry automatici.

## Prova Slack da GitHub Actions

Il workflow **Generate Recap** è programmato ogni giorno alle **17:10 Europe/Rome**,
con gestione automatica dell'ora legale. La run schedulata elabora tutte le
release attive di entrambi i prodotti, legge il calendario e invia i thread
nel canale configurato. La schedulazione usa il branch predefinito del repository;
le modifiche devono essere integrate lì per diventare attive.
Resta disponibile l'esecuzione manuale con gli input descritti sotto. Usa il
`SLACK_BOT_TOKEN` già impiegato da Generate Contribution Report. Il bot deve poter
pubblicare nel canale indicato dalla variabile repository
`RELEASE_RECAP_SLACK_CHANNEL_ID` (attualmente il canale di prova `C0CNVGFFP8T`).
Se la variabile manca, lo step di invio termina con un errore esplicito.

1. Integrare il workflow e gli script nel branch predefinito perché sia
   disponibile da **Actions → Generate Recap → Run workflow**.
2. Selezionare il branch da eseguire, prodotto e release. `all` elabora
   tutte le release attive; con `all` lasciare vuoto il nome della release.
3. Lasciare `send_slack` disattivato per vedere solo console e riepilogo.
4. Attivare `send_slack` per pubblicare i thread nel canale configurato.

Il messaggio converte titoli, grassetti e link nel formato Slack e disabilita
le anteprime dei link. Ogni messaggio deve restare entro 39.000 caratteri:
tutti i messaggi sono verificati prima del primo invio, senza troncamenti
silenziosi. In caso di invio parziale, l'errore indica il thread e il numero
di messaggi confermati; verificare il canale prima di rilanciare per evitare
thread duplicati.
I problemi rilevati nelle release rimangono informativi; un errore tecnico
del comando o dell'invio Slack viene segnalato come fallimento della run.
Non viene eseguito alcun retry automatico dell'invio.

Il recap locale può preparare un payload senza inviarlo:

```bash
python3 tools/release_recap/slack_payload.py \
  --input /tmp/release-recap.md --output /tmp/release-recap-slack.json \
  --channel C0CNVGFFP8T
```

Orario e destinazione del futuro recap serale di produzione rimangono da definire.

## Test

```bash
python3 -m unittest discover -s tools/release_recap/tests -v
```

### Stato Jira delle QA Epic

Ogni attività riporta lo stato corrente della QA Epic sotto il titolo. Le letture
sono in sola lettura, fino a quattro in parallelo e una sola volta per chiave nel
recap. In locale si attivano con `--jira` oppure automaticamente quando sono
presenti entrambe le variabili `JIRA_CLOUD_ID` e `JIRA_API_TOKEN`, le stesse usate
dai generatori. Il token non va passato nella riga di comando o salvato nel repo.
Il workflow usa la variabile GitHub `JIRA_CLOUD_ID` e il secret `JIRA_API_TOKEN`.

Senza credenziali o in caso di errore viene mostrato “Stato Jira non disponibile”.
Le attività nella categoria Jira `done` non ricevono avvisi di pianificazione
o avanzamento. Gli altri dati rimangono visibili; il nome dello
stato da solo non determina che l'attività sia conclusa.
