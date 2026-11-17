# Piano Xray generator

Stato: piano concordato; punto 1 completato localmente. L'implementazione successiva e la pubblicazione su Jira richiedono un goal successivo.

1. **Mettere al sicuro il lavoro locale.** Tornare su `feature/xray_generator` e versionare generatore, esempi e report di confronto.
2. **Fissare il contratto dei `.feature`.** Richiedere ID `[ID]`, `@manual` e `@work-item:QA-<numero>` per gli scenari manuali; definire `Background` e `Scenario Outline`/`Examples`.
3. **Definire l'identità del Test Set.** Usare repository, percorso della feature e QA Epic come identità; mostrare come titolo la descrizione della feature.
4. **Completare la raccolta delle fonti.** Leggere le feature della release applicando le regole PST per branch, tag, versioni e conflitti.
5. **Rendere verificabile la conversione.** Produrre Gherkin e campi Xray affiancati; bloccare ID mancanti o duplicati e conversioni che perdono dati.
6. **Aggiungere il controllo alla Draft PR.** A ogni push, aggiornare PST e report Xray riferiti al commit della PR, disponibili per la review.
7. **Risolvere la fonte PST dopo il merge.** Garantire che gli scenari restino disponibili se il feature branch viene eliminato.
8. **Implementare il client Jira/Xray.** Verificare installazione, autenticazione, progetto e campi richiesti; partire con lettura e simulazione, poi una creazione controllata.
9. **Sincronizzare al merge.** Usare il commit integrato per trovare o creare il Test Set, creare Test Manuali con `[ID]` nel titolo e label di proprietà/ID, verificarli e collegarli al Set.
10. **Gestire sostituzione e retry.** Verificare i nuovi Test prima di cancellare solo le precedenti card Xray Test generate; riprendere in sicurezza dopo un'interruzione.
11. **Provare il ciclo completo.** Draft PR, push, PST e report, Approve, merge, creazione Xray; poi seconda PR con modifica, mantenendo la chiave del Test Set.
