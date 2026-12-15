# Generate Checklist

Una pagina Confluence per release e una tabella per ambiente di validazione.

## GitHub Actions

Avviare **Generate Checklist** manualmente. Usare `single`, `interop` e `2.26.0`
per la prima prova. Con `all-active` vengono selezionati entrambi i prodotti.
Il workflow elabora solo le release `in-progress`. In `execution` il perimetro è congelato.

Con `dry_run` attivo (predefinito) il job legge Jira e Confluence e stampa le
modifiche previste. Disattivarlo per creare o aggiornare la pagina.
Il workflow riutilizza la variabile `JIRA_CLOUD_ID` e i secret `JIRA_API_TOKEN`
e `CONFLUENCE_API_TOKEN` del workflow SDP. Non sono previste esecuzioni automatiche.

| Prodotto | ID cartella | Esempio di titolo |
| --- | --- | --- |
| INTEROP | 1595572264 | 2.26.0 INTEROP - QA Checklist |
| SEND | 1391984859 | ga26q4.b SEND - QA Checklist |

### Aggiornamenti

- Le righe nuove partono da ⏳. Il generatore aggiorna soltanto il contenuto della
  cella Work item e strategia. Conserva le altre cinque celle e le note di rilascio.
- Una riga fuori perimetro mantiene i dati con il badge REMOVED e lo sfondo grigio.
  Se rientra, recupera la stessa riga. Verificare che gli esiti precedenti siano ancora validi.
- Se cambia il gruppo di una NRT, la riga condivisa elenca i work item correnti.
  Il job segnala di rivalutare le evidenze. Se il gruppo si svuota, la riga diventa REMOVED.
- Evitare di rinominare la pagina, rimuovere le ancore, cambiare le intestazioni o
  spostare la pagina. La riconciliazione usa il titolo, la cartella e le ancore.
  La protezione è applicativa e non impedisce modifiche manuali in Confluence.
- Una struttura non riconosciuta o un conflitto di versione interrompe la scrittura.
  Verificare la pagina e ripetere il dry run prima di rilanciare il job.

## Anteprima PDF locale

Genera un PDF locale per la revisione del perimetro di validazione di una release.
Di default lavora offline. Non pubblica su Confluence. I link Jira aprono i work item di Prodotto.
Il PDF è un'anteprima statica. Ogni esecuzione sostituisce il PDF di destinazione.

## Esecuzione dalla radice del repository

Usare Python 3.10 o successivo, preferibilmente in un ambiente virtuale.

```sh
python3 -m pip install -r tools/generators/checklist/requirements.txt
python3 tools/generators/checklist/checklist_generator.py releases/interop/2.26.0.yaml
python3 -m unittest discover -s tools/generators/checklist/tests
```

Il PDF viene scritto in `target/checklist/INTEROP-2.26.0-QA-Checklist.pdf`.
Per cambiare percorso usare `--output percorso/file.pdf`.

## Regole

L'anteprima accetta qualsiasi stato della release. Ogni chiave tra `dev` e `prod`
nell'ordine di `release.delivery` genera una sezione completa anche se la data è vuota.
La data indica l’inizio della sessione di validazione in quell’ambiente. Se manca,
la checklist mostra «da definire».
Per ogni ambiente il generatore raggruppa separatamente NRT TA STANDARD e NRT TM STANDARD
e crea una riga per ogni altra coppia distinta di ID Prodotto e strategia.
L'identificativo tecnico dipende dall'ambiente e dalla strategia, con l'ID Prodotto
per le righe dedicate. Le date e la composizione dei gruppi non modificano la chiave.

Il QE potrà motivare una verifica non ripetuta nelle note. Il PDF lascia vuoti i campi
da compilare e mostra tutte le verifiche come da effettuare.
Se mancano gli estremi di delivery, gli ambienti intermedi, i work item o le strategie,
il comando termina con errore prima di generare il PDF.

## Titoli dei work item

Il generatore usa prima il campo `title` del manifest. Per completare i titoli
vuoti, aggiungere una sola delle seguenti opzioni al comando di generazione.

- `--titles target/checklist/interop-2.26.0-titles.yaml` legge una mappa YAML locale
  con una voce per riga, ad esempio `PIN-11135: Adeguamenti DPIA`.
- `--jira` legge il campo `summary` una volta per chiave mancante tramite Jira Cloud.
  Richiede le variabili d'ambiente `JIRA_API_TOKEN` e `JIRA_CLOUD_ID` usate dall'SDP.
  Un errore di accesso interrompe la generazione.

Senza opzioni il comando resta offline. Le chiavi senza titolo sono elencate
in console e mostrate nel PDF con la dicitura “Titolo non disponibile”.
