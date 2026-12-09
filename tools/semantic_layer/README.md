# Inventario di copertura del layer semantico

Installa le dipendenze ed esegui il comando dalla radice del repository.

```bash
python3 -m pip install -r tools/semantic_layer/requirements.txt
python3 tools/semantic_layer/layer.py extract --config path/to/service.yaml
```

I percorsi nel manifest sono relativi a `service.yaml`.

```yaml
service: catalogo-demo
sources:
  - id: public-api
    kind: openapi
    revision: v1.0
    path: sources/openapi.yaml
  - id: user-guide
    kind: documentation
    path: sources/portal
  - id: implementation
    kind: github
    revision: "<commit>"
    path: sources/code
output:
  coverage: output/coverage.json
```

Prepara gli snapshot locali prima dell'estrazione. Per il portale, ogni file
documentale rappresenta una pagina. Per la codebase, indica la directory che
delimita i file da esaminare. Il riferimento alla revisione viene registrato
dal manifest. Per OpenAPI 3 usa una specifica con i riferimenti ai Path Item
già risolti. Se uno snapshot manca, la fonte compare come `blocked`.

L'estrazione registra le unità in ordine stabile, con stato iniziale
`pending`. L'analisi delle unità e la costruzione del TriG sono passi
successivi. Questo comando opera esclusivamente sui file locali.

## Registra un risultato di analisi

Per provare il flusso, crea un file `result.json` e copia in
`unit_id` l'identificativo esatto dell'unità dal registro.

```json
{
  "unit_id": "public-api:operation:/paths/~1services~1{serviceId}~1publish/post",
  "outcome": "modeled",
  "evidence": ["/paths/~1services~1{serviceId}~1publish/post/responses/204"],
  "model_refs": ["CAT-DEC-001"],
  "open_questions": []
}
```

```bash
python3 tools/semantic_layer/layer.py record-result --coverage path/to/coverage.json --result result.json
```

`modeled` richiede riferimenti alle evidenze e al modello.
`open_question` richiede riferimenti alle evidenze e almeno una domanda.
`no_relevant_information` registra una fonte esaminata senza riferimenti
al modello o domande aperte. I riferimenti sono stringhe fornite dal
risultato. In questa fase la validazione ne verifica la forma e la presenza
quando richiesta.

Il comando accetta risultati per unità `pending`. Ripetere lo stesso
risultato è possibile. Un risultato diverso per un'unità già esaminata viene
respinto. Il file `coverage.json.lock` coordina le scritture locali.
