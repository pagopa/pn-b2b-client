### Obiettivo

Verificare **{{work_item}}** — {{work_item_title}} per la release **{{release}}** di **{{product}}** usando i test di non regressione esistenti.

**Risorse pianificate** — {{resources}}

### Strategie di validazione

- {{strategies}}

### Attività del Quality Engineer

- Leggere il work item e individuare il comportamento atteso e le funzionalità interessate.
- Valutare se i test esistenti coprono la modifica e motivare la scelta degli scenari pertinenti.
- Verificare gli esiti delle esecuzioni e confrontarli con il comportamento atteso.
- Registrare le anomalie e collegare le relative segnalazioni.

### Criteri di completamento

- [ ] Ho analizzato il work item di prodotto.
- [ ] Ho indicato quali test coprono la modifica e perché sono sufficienti.
- [ ] Ho verificato gli esiti dei test pertinenti.
- [ ] Ho collegato le evidenze di esecuzione a questa card.
- [ ] Ho documentato le eventuali anomalie e il loro stato.
- [ ] Ho registrato in questa card l’esito della validazione.

### Se la copertura è insufficiente

Informare il Principal Lead prima di chiudere la verifica. Concordare come integrare la copertura e aggiornare la strategia e gli eventuali repository nel manifest di release.
