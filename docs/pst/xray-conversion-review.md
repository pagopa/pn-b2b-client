# Xray conversion review

Test Sets: 1 · Tests: 3 · Steps: 3

Reference: Manual transcription of visible screenshot fields; Jira issue titles and keys were not visible. Accents obscured by screenshot encoding were interpreted.

Test count: MATCH

## Test Set: Verifica manuale di comunicazioni e notifiche (QA-123)

### Test 1: [MANUAL_COMM_1] Verificare il template mail della comunicazione bonaria

Source Gherkin:

```gherkin
  Scenario: [MANUAL_COMM_1] Verificare il template mail della comunicazione bonaria
    Given Persona fisica
    And Email censita in piattaforma come recapito di cortesia
    When Inviare una comunicazione bonaria ad un destinatario con SercQ attivo
    Then Il template mail prodotto è coerente a quanto disegnato su figma
```

#### Xray step 1

**Action**

```text
Inviare una comunicazione bonaria ad un destinatario con SercQ attivo
```

Screenshot transcription: MATCH
**Data**

```text
Persona fisica
Email censita in piattaforma come recapito di cortesia
```

Screenshot transcription: MATCH

**Expected Result**

```text
Il template mail prodotto è coerente a quanto disegnato su figma
```

Screenshot transcription: MATCH

### Test 2: [MANUAL_ANALOG_1] Verificare l'invio della notifica analogica monodestinatario

Source Gherkin:

```gherkin
  Scenario: [MANUAL_ANALOG_1] Verificare l'invio della notifica analogica monodestinatario
    Given Persona giuridica che non abbia un indirizzo PEC di piattaforma settato.
    And Persona giuridica che non abbia il servizio SERCQ attivo
    And Persona giuridica che non abbia un indirizzo registrato su national registry
    And 'Test_case_date' >= FeatureUnreachableRefinementPostAARStartDate
    When Inviare notifica analogica monodestinatario AR per PG utilizzando la seguente sequence "XXXXXXX"
    Then La notifica è stata correttamente inviata
```

#### Xray step 1

**Action**

```text
Inviare notifica analogica monodestinatario AR per PG utilizzando la seguente sequence "XXXXXXX"
```

Screenshot transcription: MATCH

**Data**

```text
Persona giuridica che non abbia un indirizzo PEC di piattaforma settato.
Persona giuridica che non abbia il servizio SERCQ attivo
Persona giuridica che non abbia un indirizzo registrato su national registry
'Test_case_date' >= FeatureUnreachableRefinementPostAARStartDate
```

Screenshot transcription: MATCH

**Expected Result**

```text
La notifica è stata correttamente inviata
```

Screenshot transcription: MATCH

### Test 3: [MANUAL_ANALOG_2] Verificare la ricezione del feedback analogico M04

Source Gherkin:

```gherkin
  Scenario: [MANUAL_ANALOG_2] Verificare la ricezione del feedback analogico M04
    When Verificare la ricezione dell'elemento SEND_ANALOG_FEEDBACK.deliveryFailureCause.M04
    Then L'elemento SEND_ANALOG_FEEDBACK.deliveryFailureCause.M04 è stato correttamente ricevuto
```

#### Xray step 1

**Action**

```text
Verificare la ricezione dell'elemento SEND_ANALOG_FEEDBACK.deliveryFailureCause.M04
```

Screenshot transcription: MATCH

**Data**

```text

```

Screenshot transcription: MATCH

**Expected Result**

```text
L'elemento SEND_ANALOG_FEEDBACK.deliveryFailureCause.M04 è stato correttamente ricevuto
```

Screenshot transcription: MATCH
