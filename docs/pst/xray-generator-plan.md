# Piano Xray generator

Stato: punti 1–6 implementati localmente; il punto 6 richiede il merge in `develop` e una prova su Draft PR. La pubblicazione su Jira non è stata avviata.

1. **Mettere al sicuro il lavoro locale.** Tornare su `feature/xray_generator` e versionare generatore, esempi e report di confronto.
2. **Fissare il contratto dei `.feature` (completato).** Richiedere ID `[ID]`, `@manual` e `@work-item:QA-<numero>` per gli scenari manuali. Nella prima versione sono ammessi solo `Scenario` semplici direttamente sotto `Feature`; `Background`, `Scenario Outline`/`Examples` e `Rule` manuali producono un errore.
3. **Definire l'identità del Test Set (decisione presa, ricerca Jira da implementare).** Per ogni progetto Jira e QA Epic cercare una work item di tipo Xray Test Set con label `QA-<numero>`: zero risultati → creare, uno → riusare, più di uno → errore da risolvere. Scenari di feature diverse della stessa QA Epic confluiscono nello stesso Test Set; il titolo della feature non è l'identità del Set.
4. **Completare la raccolta delle fonti (completato).** Leggere le feature della release applicando le regole PST per branch, tag, versioni e conflitti; aggregare gli scenari manuali di file e repository diversi per QA Epic.
5. **Rendere verificabile la conversione (completato).** Produrre Gherkin e campi Xray affiancati, con la fonte esatta; bloccare ID mancanti o duplicati, scenari manuali non indicizzati dal PST e conversioni che perdono dati.
6. **Aggiungere il controllo alla Draft PR (implementato localmente).** A ogni push, aggiornare PST e report Xray riferiti al commit della PR, disponibili per la review. Verificare il run reale dopo il merge del workflow in `develop`.
7. **Risolvere la fonte PST dopo il merge.** Garantire che gli scenari restino disponibili se il feature branch viene eliminato.
8. **Implementare il client Jira/Xray.** Verificare installazione, autenticazione, progetto e campi richiesti; partire con lettura e simulazione, poi una creazione controllata.
9. **Sincronizzare al merge.** Usare il commit integrato per trovare o creare il Test Set della QA Epic tramite la label, creare Test Manuali da tutte le feature pertinenti con `[ID]` nel titolo e label di proprietà/ID, verificarli e collegarli al Set.
10. **Gestire sostituzione e retry.** Poiché il Set può contenere Test di più feature, verificare il nuovo insieme completo della QA Epic prima di cancellare solo le precedenti card Xray Test generate; riprendere in sicurezza dopo un'interruzione.
11. **Provare il ciclo completo.** Draft PR, push, PST e report, Approve, merge, creazione Xray; poi seconda PR con modifica, mantenendo la chiave del Test Set.
