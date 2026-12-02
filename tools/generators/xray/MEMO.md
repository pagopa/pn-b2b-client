# Xray generator - promemoria e sospensione

## Prova locale riuscita

Il 2 dicembre 2026 la prova locale su Xray Cloud, progetto Jira QA, ha convertito gli scenari `@manual` di `tests/fixtures/manual.feature` e creato tre Test manuali: **QA-19911, QA-19912, QA-19913**. Il Test Set è stato creato successivamente associando i tre Test esistenti, con Product **SEND**. L'utente ha confermato il buon esito e potrà eliminare gli oggetti creati. La chiave del Test Set non è stata riportata nella conversazione.

La prima richiesta del Test Set è fallita perché Product era obbligatorio; nessun Test è stato ricreato nel successivo tentativo. `publish_local.py` è uno strumento sperimentale, non una sincronizzazione di produzione. Non rilanciarlo senza verificare eventuali oggetti già creati: potrebbe generare duplicati o lasciare risultati parziali. La fixture `manual.feature` è locale e non tracciata; quella versionata per le anteprime è `tests/fixtures/manual.gherkin`.

## Evolutive da affrontare alla ripresa

- Valorizzare **Product** anche per ogni Test, oltre che per il Test Set, con il prodotto corretto della release. La prova iniziale ha creato i Test prima di introdurre il campo nella richiesta sperimentale: la valorizzazione reale sui Test non è ancora verificata.
- Impostare per tutti gli oggetti creati il **parent** sulla QA Epic indicata dal tag `@work-item:QA-...`. Verificare i vincoli Jira per Test e Test Set e il comportamento per uno scenario con più tag QA Epic.
- Creare i **linked work item** verso il work item di Prodotto con la relazione `tests`. Definire e verificare la direzione del link e come ricavare il work item di Prodotto dalla release. Non assumere collegamenti già presenti nella prova.
- Riprendere e concordare le indicazioni di traduzione dei predicati Gherkin nei campi Xray **Data, Action e Expected Result**, includendo casi composti, tabelle e DocString. Le indicazioni dettagliate non sono ancora state fornite e non vanno considerate approvate implicitamente.
- Definire la sincronizzazione e l'identificazione stabile dei Test esistenti, inclusi retry, duplicati e creazioni parziali, prima dell'uso su release reali.

## Regole già fissate e comportamento corrente

- Ogni scenario `@manual` deve avere obbligatoriamente un ID nel titolo tra parentesi quadre. Se manca, la conversione si ferma segnalando lo scenario.
- La selezione corrente richiede anche almeno un tag `@work-item:QA-...`; il tag di esempio `QA-123` della fixture non è un'epica reale da collegare.
- La conversione attuale usa Given iniziali per Data, When per Action e Then per Expected Result; And e But estendono la fase corrente. È una base da riesaminare, non una regola definitiva.
- Il modello previsto è un Test Set per QA Epic. La prova locale usa una fixture e non implementa ancora ricerca e sincronizzazione completa per release.

Branch sospeso dopo la prova: nessuna ulteriore creazione su Jira prevista fino alla ripresa delle evolutive.
