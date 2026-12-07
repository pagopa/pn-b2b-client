# 20261201 Report Analisi Esiti (RAE) EServiceCompactCatalogTest QA

| Campo | Valore |
| --- | --- |
| Release | [INTEROP]-2.25.0 |
| Scope | PROMO |
| Issue Jira | https://pagopa.atlassian.net/browse/QA-19891 |
| Data e ora | 2026-12-01T10:25:09Z |
| Durata | 00:06:09 |
| Numero KO | 3 |
| Run GitHub Actions | https://github.com/pagopa/interop-qa-tests/actions/runs/46625938309/attempts/1 |
| Suite | EServiceCompactCatalogTest |
| Ambiente | qa |
| Executor | Vincenzo-Massaro |
| Source branch | feature/QA-19033-catalogo-compatto |

### Guida alla compilazione dei campi

- **Result** *(obbligatorio)*: descrivere il motivo del KO e l’esito dell’analisi in modo chiaro e sintetico, senza ripercorrere i singoli passaggi dell’indagine.
- **Procedure** *(obbligatorio)*: documentare passo per passo le verifiche svolte per arrivare al risultato. Se è già stato effettuato un intervento, includere il link alla PR o al ticket relativo.
- **BUG SUITE**: indicare il ticket Jira relativo a un difetto della suite di test. Obbligatorio se non è presente un BUG PRODOTTO, salvo i casi motivati nella nota.
- **BUG PRODOTTO**: indicare il ticket Jira relativo a un difetto del prodotto. Se il problema riguarda componenti esterni (ad esempio SelfCare) e non esiste un ticket, spiegare il motivo nel campo Result. Obbligatorio se non è presente un BUG SUITE, salvo i casi motivati nella nota.

> **Nota:** in assenza di ticket specifici, l’analisi si basa esclusivamente sulle informazioni riportate in **Result** e **Procedure**.

## 0 - KO DOVUTI A BUG DI PRODOTTO NOTI

<details>
<summary>Mostra/nascondi 0 KO</summary>

Nessun fallimento.

</details>

## 0 - KO DOVUTI A BUG DI SUITE NOTI

<details>
<summary>Mostra/nascondi 0 KO</summary>

Nessun fallimento.

</details>

## 3 - KO DA ANALIZZARE

<details>
<summary>Mostra/nascondi 3 KO</summary>

### 1. [COMPACT_CATALOG_LISTING_12] Visibilità e filtro su descrittori in attesa di approvazione con delega [Examples: (senza nome) | Example #1 | line: 280] [cucumber-report-compact-catalog.json]

**RESULT**

Casistica nota: il test ha pagato un problema di concorrenza tra molteplici test in esecuzione, tale per cui la disponibilità alla delega in erogazione di uno degli enti coinvolti - precondizione necessaria al proseguimento del test - è stata rimossa mentre il test era in esecuzione, provocando a cascata il fallimento dell'azione successiva, cioè la pubblicazione dell'e-service. Il test in sé non è difettoso ed è stato rieseguito in isolamento con successo.

**PROCEDURE**

Analisi dei log: è stato verificato che la creazione di una delega in erogazione a mezzo dell'endpoint POST https://selfcare.qa.interop.pagopa.it/1.0/backend-for-frontend/producers/delegations è fallita con codice d'errore 403 "Tenant not allowed to delegation". È una casistica nota: con ogni probabilità, l'esecuzione del test si è sovrapposta a quella di un altro test che invece NON richiedeva l'abilitazione delle deleghe in erogazione per l'ente coinvolto, guastando così l'esecuzione del test in oggetto.

**LINK SUITE BUG:** https://pagopa.atlassian.net/browse/QA-19759

**ERROR LOG**

````text
it.pagopa.interop.authorization.service.utils.PollingPredicateException: Eventual consistency error: Failed to publish descriptor
	at it.pagopa.interop.authorization.service.utils.PollingService.makePolling(PollingService.java:42)
	at it.pagopa.interop.authorization.service.utils.PollingService.makePolling(PollingService.java:17)
	at it.pagopa.pn.interop.cucumber.steps.catalog.DescriptorPublicationSteps.publishDescriptor(DescriptorPublicationSteps.java:252)
	at it.pagopa.pn.interop.cucumber.steps.delegate.DelegationCommonStep.buildWFAEService(DelegationCommonStep.java:169)
	at it.pagopa.pn.interop.cucumber.steps.delegate.DelegationCommonStep.createWFAEService(DelegationCommonStep.java:97)
	at ✽."PA1" ha già creato 2 e-services con un descrittore in stato WAITING_FOR_APPROVAL usando "PA2" come delegato(classpath:it/pagopa/pn/cucumber/catalog/e-service-compact-catalog-listing.feature:272)

````


---

### 2. [COMPACT_CATALOG_LISTING_13] Filtraggio per stato ARCHIVED e verifica degli e-service restituiti [Examples: (senza nome) | Example #1 | line: 298] [cucumber-report-compact-catalog.json]

**RESULT**

Il test effettuava il controllo interpretando lo stato ARCHIVED come stato "dell'e-service", vale a dire tale per cui tutti i descrittori dell'e-service sono ARCHIVED. In realtà, a seguito di un confronto con il team DEV (rif. commenti nel ticket allegato), si è stabilito che l'API in oggetto funziona secondo il principio "se almeno uno dei suoi descrittori è nello stato specificato". Nei fatti, tutti i test continuano a funzionare, poiché quello che si interpreta come stato dell'e-service normalmente segue questo principio. Lo stato ARCHIVED fa eccezione (appunto, un e-service si intende archiviato quando TUTTI i suoi descrittori lo sono), dunque questo singolo test è stato riformulato di conseguenza (rif. PR https://github.com/pagopa/pn-b2b-client/pull/1277) ed è stato rieseguito in locale con esito positivo.

**PROCEDURE**

La casistica era già nota, in quanto segnalata durante le analisi della release 2.25 RC1 e discussa con il team DEV poco prima del rilascio della RC2.

**LINK PROD BUG:** https://pagopa.atlassian.net/browse/PIN-11730

**ERROR LOG**

````text
java.lang.AssertionError: [Il catalogo compatto deve contenere almeno un e-service] 
Expecting all elements of:
  [class CompactCatalogEService {
    id: 0ea79f28-8141-4fa9-9458-495671cb7771
    name: cleanup-eservice-0tBqIhxalP2CBhnKeRmy
    producer: class CompactOrganization {
        id: e79a24cd-8edc-441e-ae8d-e87c3aea0059
        name: Comune di Milano
        kind: null
        contactMail: null
        hasUnreadNotifications: null
    }
    personalData: false
    activeDescriptor: class CompactDescriptor {
        id: 9e8eb8be-f3ea-42eb-bb44-5b0519a5a01c
        state: ARCHIVING
        version: 2
        audience: [QA]
        templateVersionId: null
        archivableOn: 2027-01-30T00:00:00.000Z
    }
},
    class CompactCatalogEService {
    id: 09678ba0-da3f-4481-abb9-02976923e9e8
    name: cleanup-eservice-2amliu6yKiu6N8UdbVSd
    producer: class CompactOrganization {
        id: e79a24cd-8edc-441e-ae8d-e87c3aea0059
        name: Comune di Milano
        kind: null
        contactMail: null
        hasUnreadNotifications: null
    }
    personalData: false
    activeDescriptor: class CompactDescriptor {
        id: f73da235-559b-4212-8d54-4ee9189d4c4f
        state: ARCHIVING
        version: 3
        audience: [QA]
        templateVersionId: null
        archivableOn: 2027-01-30T00:00:00.000Z
    }
},
    class CompactCatalogEService {
    id: 01ee2775-0359-431c-8e44-710c7182d21a
    name: cleanup-eservice-ewQ1qJmpEadxVebKGQIT
    producer: class CompactOrganization {
        id: e79a24cd-8edc-441e-ae8d-e87c3aea0059
        name: Comune di Milano
        kind: null
        contactMail: null
        hasUnreadNotifications: null
    }
    personalData: false
    activeDescriptor: class CompactDescriptor {
        id: 1f185b24-67a2-4866-81a5-29d233f386fd
        state: ARCHIVING
        version: 4
        audience: [QA]
        templateVersionId: null
[Stacktrace troncato per motivi di lunghezza.]

````


---

### 3. [COMPACT_CATALOG_LISTING_13] Filtraggio per stato ARCHIVED e verifica degli e-service restituiti [Examples: (senza nome) | Example #2 | line: 299] [cucumber-report-compact-catalog.json]

**RESULT**

Il test effettuava il controllo interpretando lo stato ARCHIVED come stato "dell'e-service", vale a dire tale per cui tutti i descrittori dell'e-service sono ARCHIVED. In realtà, a seguito di un confronto con il team DEV (rif. commenti nel ticket allegato), si è stabilito che l'API in oggetto funziona secondo il principio "se almeno uno dei suoi descrittori è nello stato specificato". Nei fatti, tutti i test continuano a funzionare, poiché quello che si interpreta come stato dell'e-service normalmente segue questo principio. Lo stato ARCHIVED fa eccezione (appunto, un e-service si intende archiviato quando TUTTI i suoi descrittori lo sono), dunque questo singolo test è stato riformulato di conseguenza (rif. PR https://github.com/pagopa/pn-b2b-client/pull/1277) ed è stato rieseguito in locale con esito positivo.

**PROCEDURE**

La casistica era già nota, in quanto segnalata durante le analisi della release 2.25 RC1 e discussa con il team DEV poco prima del rilascio della RC2.

**LINK PROD BUG:** https://pagopa.atlassian.net/browse/PIN-11730

**ERROR LOG**

````text
java.lang.AssertionError: [Il catalogo compatto deve contenere almeno un e-service] 
Expecting all elements of:
  [class CompactCatalogEService {
    id: 0ea79f28-8141-4fa9-9458-495671cb7771
    name: cleanup-eservice-0tBqIhxalP2CBhnKeRmy
    producer: class CompactOrganization {
        id: e79a24cd-8edc-441e-ae8d-e87c3aea0059
        name: Comune di Milano
        kind: null
        contactMail: null
        hasUnreadNotifications: null
    }
    personalData: false
    activeDescriptor: class CompactDescriptor {
        id: 9e8eb8be-f3ea-42eb-bb44-5b0519a5a01c
        state: ARCHIVING
        version: 2
        audience: [QA]
        templateVersionId: null
        archivableOn: 2027-01-30T00:00:00.000Z
    }
},
    class CompactCatalogEService {
    id: 09678ba0-da3f-4481-abb9-02976923e9e8
    name: cleanup-eservice-2amliu6yKiu6N8UdbVSd
    producer: class CompactOrganization {
        id: e79a24cd-8edc-441e-ae8d-e87c3aea0059
        name: Comune di Milano
        kind: null
        contactMail: null
        hasUnreadNotifications: null
    }
    personalData: false
    activeDescriptor: class CompactDescriptor {
        id: f73da235-559b-4212-8d54-4ee9189d4c4f
        state: ARCHIVING
        version: 3
        audience: [QA]
        templateVersionId: null
        archivableOn: 2027-01-30T00:00:00.000Z
    }
},
    class CompactCatalogEService {
    id: 01ee2775-0359-431c-8e44-710c7182d21a
    name: cleanup-eservice-ewQ1qJmpEadxVebKGQIT
    producer: class CompactOrganization {
        id: e79a24cd-8edc-441e-ae8d-e87c3aea0059
        name: Comune di Milano
        kind: null
        contactMail: null
        hasUnreadNotifications: null
    }
    personalData: false
    activeDescriptor: class CompactDescriptor {
        id: 1f185b24-67a2-4866-81a5-29d233f386fd
        state: ARCHIVING
        version: 4
        audience: [QA]
        templateVersionId: null
[Stacktrace troncato per motivi di lunghezza.]

````

</details>
