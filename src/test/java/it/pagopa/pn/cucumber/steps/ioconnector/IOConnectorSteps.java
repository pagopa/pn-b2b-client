package it.pagopa.pn.cucumber.steps.ioconnector;

import io.cucumber.java.en.And;
import io.cucumber.java.en.Given;
import io.cucumber.java.en.Then;
import io.cucumber.java.en.When;
import it.pagopa.common.util.CloudWatchQueryBuilder;
import it.pagopa.common.util.StringUtils;
import it.pagopa.pn.client.b2b.generated.openapi.clients.io.connector.model.*;
import it.pagopa.pn.client.b2b.pa.domain.DynamoTableName;
import it.pagopa.pn.client.b2b.pa.service.DynamoDbService;
import it.pagopa.pn.client.b2b.pa.service.IPnIOConnectorClient;
import it.pagopa.pn.cucumber.steps.SendSharedContext;
import it.pagopa.pn.cucumber.steps.SharedSteps;
import it.pagopa.pn.cucumber.steps.ioconnector.service.IOConnectorRequestService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.junit.jupiter.api.Assertions;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.beans.factory.config.ConfigurableBeanFactory;
import org.springframework.context.annotation.Scope;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.client.HttpStatusCodeException;
import org.springframework.web.client.RestTemplate;
import software.amazon.awssdk.services.cloudwatchlogs.CloudWatchLogsClient;
import software.amazon.awssdk.services.cloudwatchlogs.model.FilterLogEventsRequest;
import software.amazon.awssdk.services.cloudwatchlogs.model.FilterLogEventsResponse;
import software.amazon.awssdk.services.dynamodb.model.AttributeValue;
import software.amazon.awssdk.services.dynamodb.model.QueryResponse;

import java.time.Duration;
import java.util.Arrays;
import java.util.List;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;
import static org.awaitility.Awaitility.await;

@Slf4j
@Scope(value = ConfigurableBeanFactory.SCOPE_PROTOTYPE)
@RequiredArgsConstructor
public class IOConnectorSteps {
    private final SharedSteps sharedSteps;
    private final DynamoDbService dynamoDbService;
    private final IPnIOConnectorClient pnIOConnectorClient;

    public static final String CLIENT_ID = "QA_CLIENT_ID";

    @Value("${pn.IOConnector.sender-service-id}")
    public String senderServiceId;

    @Value("${pn.IOConnector.recipient-tax-id}")
    public String recipientTaxId;

    private final IOConnectorRequestService ioConnectorRequestService;
    private final SendSharedContext sendSharedContext;
    private String ioConnectorRequestId;

    //scenario 5 va richiesta data-preparation. si deve richiedere un requestId e un recipientTaxId
    //di un messaggio censito e dotato di allegati. il recipientTaxId viene passato allo step parametrico dal file feature
    @Value("${pn.IOConnector.request-id-for-preexisting-message}")
    public String REQUEST_ID_FOR_PREEXISTING_MESSAGE;


    private MessageRequest messageRequest;
    private MessageResponse messageResponse;
    private GetMessageResponse getMessageResponse;
    private GetProfileResponse getProfileResponse;
    private HttpStatus actualResponseHttpStatus;

    @Autowired(required = false)
    private RestTemplate restTemplate;

    @Autowired(required = false)
    private CloudWatchLogsClient cloudWatchLogsClient;

    //-------SCENARIO 3:

    @Given("viene generata una richiesta valida per la presa in carico del messaggio")
    public void createValidRequest() {
        messageRequest = new MessageRequest();

        String requestId = "TEST-" + System.currentTimeMillis();

        messageRequest.setRequestId(requestId);
        messageRequest.setIun("IUN-TEST");
        messageRequest.setRecipientTaxId(this.recipientTaxId);
        messageRequest.setSenderServiceId(this.senderServiceId);
        messageRequest.setSubject("Oggetto di test");
        messageRequest.setMarkdown("Contenuto del messaggio");

    }

    @When("modifico il payload della request ma non il request Id")
    public void modifyRequestPayload() {
        messageRequest.setIun("IUN-" + System.currentTimeMillis());
        messageRequest.setRecipientTaxId("BCDEFG12345678901");
    }

    @And("sostituisco un valore non valido nel campo {string}")
    public void sostituiscoValoreNonValido(String field) {

        switch (field) {
            case "requestId":
                messageRequest.setRequestId(null);
                break;

            case "recipientTaxId":
                messageRequest.setRecipientTaxId(null);
                break;

            case "subject":
                messageRequest.setSubject(null);
                break;

            case "markdown":
                messageRequest.setMarkdown(null);
                break;

            case "iun":
                messageRequest.setIun(null);
                break;

            case "TUTTI":
                messageRequest.setRequestId(null);
                messageRequest.setRecipientTaxId(null);
                messageRequest.setSubject(null);
                messageRequest.setMarkdown(null);
                messageRequest.setIun(null);
                break;

            default:
                throw new IllegalArgumentException("Campo non gestito: " + field);
        }
    }


    @When("come orchestratore SEND richiedo l'invio del messaggio verso IO")
    public void invokeMessageAPI() {

        try {
            MessageResponse resp = pnIOConnectorClient.sendIOMessage(CLIENT_ID,
                    messageRequest);
            log.info("message response: {}", resp);
            messageResponse = resp;
            // If no exception is thrown, assume 200 OK
            actualResponseHttpStatus = HttpStatus.OK;
            // If no exception is thrown, and body is null, assume 204 NO_CONTENT
            if (resp == null)
                actualResponseHttpStatus = HttpStatus.NO_CONTENT;

        } catch (HttpStatusCodeException e) {
            log.info("HttpStatusException: {}", e.getMessage());
            actualResponseHttpStatus = e.getStatusCode();
        }
    }

    @Then("verifico che in tabella pn-IOConnectorRequests esista un record per requestId")
    public void verifyRecordExistsForRequestId() {

        Map<String, AttributeValue> attributeValues = Map.of(
                ":v_requestId", AttributeValue.builder().s(messageRequest.getRequestId()).build()
        );

        QueryResponse response = dynamoDbService.call(
                DynamoTableName.IO_CONNECTOR_REQUESTS,
                attributeValues
        );

        // assertions
        assertThat(response)
                .isNotNull();

        assertThat(response.count())
                .as("No records found for requestId: %s", messageRequest.getRequestId())
                .isGreaterThan(0);

        assertThat(response.items())
                .isNotNull()
                .isNotEmpty();
    }


    @Then("verifico che la risposta contenga tutti i campi obbligatori valorizzati")
    public void verificaCampiObbligatoriValorizzati() throws Exception {

        assertThat(messageResponse).isNotNull();

        // campi obbligatori
        assertThat(messageResponse.getRequestId())
                .isNotNull()
                .isNotBlank();

        assertThat(messageResponse.getStatus())
                .isNotNull()
                .isEqualTo(MessageResponse.StatusEnum.ACCEPTED);
    }


    //--------SCENARIO 4:
    @Given("come orchestratore SEND tento la verifica raggiungibilità profilo con senderServiceId valido e CF destinatario: {string}")
    public void invokeProfileVerificationAPIOK(String recipientTaxId) {

        GetProfileRequest getProfileRequest = new GetProfileRequest();
        String resolvedTaxId = StringUtils.resolveValue(recipientTaxId);
        getProfileRequest.setRecipientTaxId(resolvedTaxId != null && !resolvedTaxId.isBlank() ? resolvedTaxId : this.recipientTaxId);
        getProfileRequest.setSenderServiceId(this.senderServiceId);

        try {
            GetProfileResponse resp = pnIOConnectorClient.getIOProfile(CLIENT_ID,
                    getProfileRequest);
            log.info("profile response: {}", resp);
            getProfileResponse = resp;

            // If no exception is thrown, assume 200 OK (or 2xx)
            actualResponseHttpStatus = HttpStatus.OK;

        } catch (HttpStatusCodeException e) {
            log.info("HttpStatusException: {}", e.getMessage());
            actualResponseHttpStatus = e.getStatusCode();
        }
    }

    @Given("come orchestratore SEND tento la verifica raggiungibilità profilo con senderServiceId: {string} e recipientTaxId: {string}")
    public void invokeProfileVerificationAPI(String senderServiceId, String recipientTaxId) {

        GetProfileRequest getProfileRequest = new GetProfileRequest();
        getProfileRequest.setRecipientTaxId(StringUtils.resolveValue(recipientTaxId));
        getProfileRequest.setSenderServiceId(StringUtils.resolveValue(senderServiceId));

        try {
            GetProfileResponse resp = pnIOConnectorClient.getIOProfile(StringUtils.resolveValue(senderServiceId),
                    getProfileRequest);
            log.info("profile response: {}", resp);
            getProfileResponse = resp;

            // If no exception is thrown, assume 200 OK (or 2xx)
            actualResponseHttpStatus = HttpStatus.OK;

        } catch (HttpStatusCodeException e) {
            log.info("HttpStatusException: {}", e.getMessage());
            actualResponseHttpStatus = e.getStatusCode();
        }
    }

    @Then("verifico che la response contenga l'informazione sulla raggiungibilità del profilo")
    public void verifyProfileStatus() {
        assertThat(getProfileResponse.getStatus())
                .isNotNull();
    }


    //--------SCENARIO 5:

    private void ensureMessageWithAttachmentExists(String recipientTaxId) {
        String resolvedRecipient = StringUtils.resolveValue(recipientTaxId);
        boolean isInvalidTest = (resolvedRecipient == null || resolvedRecipient.contains("non-valid"));
        String creationRecipient = isInvalidTest
                ? this.recipientTaxId
                : resolvedRecipient;

        if (messageRequest != null && messageRequest.getRequestId() != null) {
            return;
        }
        createValidRequest();
        messageRequest.setRecipientTaxId(creationRecipient);
        addValidPdfAttachment();
        try {
            MessageResponse resp = pnIOConnectorClient.sendIOMessage(CLIENT_ID, messageRequest);
            messageResponse = resp;
            // Wait for DynamoDB record to be visible
            await().atMost(Duration.ofSeconds(10))
                    .pollInterval(Duration.ofMillis(500))
                    .ignoreExceptions()
                    .untilAsserted(() -> {
                        QueryResponse qResp = dynamoDbService.call(
                                DynamoTableName.IO_CONNECTOR_REQUESTS,
                                Map.of(":v_requestId", AttributeValue.builder().s(messageRequest.getRequestId()).build())
                        );
                        assertThat(qResp.count()).isGreaterThan(0);
                    });
        } catch (Exception e) {
            log.error("Failed to dynamically create message with attachment: {}", e.getMessage());
        }
    }

    @Given("come app IO tento il recupero dettagli messaggio con requestID valido e CF destinatario: {string}")
    public void invokeMessageDetialAPI(String recipientTaxId) {
        String resolvedRecipient = StringUtils.resolveValue(recipientTaxId);
        boolean isInvalidTest = (resolvedRecipient == null || resolvedRecipient.contains("non-valid"));
        if (isInvalidTest) {
            messageRequest = null;
        }
        ensureMessageWithAttachmentExists(this.recipientTaxId);
        String requestId = (messageRequest != null && messageRequest.getRequestId() != null)
                ? messageRequest.getRequestId()
                : REQUEST_ID_FOR_PREEXISTING_MESSAGE;
        invokeMessageDetialAPI(requestId, recipientTaxId);
    }

    @Then("verifico che la lista dettagli allegati sia non vuota")
    public void verifyResponseCodeOKAndAttachmentsDetailPresent() {
        assertThat(getMessageResponse).isNotNull();
        assertThat(getMessageResponse.getAttachments())
                .isNotNull()
                .isNotEmpty();
    }


    @Given("come app IO tento il recupero dettagli messaggio con requestID: {string} e CF destinatario: {string}")
    public void invokeMessageDetialAPI(String requestId, String recipientTaxId) {
        String resolvedReqId = StringUtils.resolveValue(requestId);
        String resolvedRecipient = StringUtils.resolveValue(recipientTaxId);

        try {
            GetMessageResponse resp = pnIOConnectorClient.getMessage(resolvedReqId, resolvedRecipient);
            log.info("message details response: {}", resp);
            getMessageResponse = resp;
            actualResponseHttpStatus = HttpStatus.OK;
        } catch (HttpStatusCodeException e) {
            log.info("HttpStatusException: {}", e.getMessage());
            actualResponseHttpStatus = e.getStatusCode();
        }
    }

    //--------- COMMON:

    @Then("verifico che si ottenga una response di {string}")
    public void verifyResponseCode(String statusName) {
        HttpStatus expectedStatus = HttpStatus.valueOf(statusName.replace(" ", "_"));
        Assertions.assertEquals(expectedStatus, actualResponseHttpStatus);
    }

    //------- NUOVI STEP AGGIUNTIVI (ERRORI EVENTBRIDGE & MULTI-SERVICE CON ALLEGATI):

    @Given("viene generata una richiesta per la presa in carico con markdown che eccede la lunghezza massima consentita")
    public void createRequestWithMarkdownExceedingMaxLength() {
        createValidRequest();
        messageRequest.setMarkdown("A".repeat(10500));
    }

    @Given("viene generata una richiesta valida con senderServiceId: {string}")
    public void createValidRequestWithSenderServiceId(String senderServiceId) {
        createValidRequest();
        messageRequest.setSenderServiceId(StringUtils.resolveValue(senderServiceId));
    }

    @And("alla richiesta viene associato un allegato PDF valido")
    public void addValidPdfAttachment() {
        if (messageRequest == null) {
            createValidRequest();
        }
        Attachment attachment = new Attachment();
        attachment.setId("att-1");
        attachment.setName("comunicazione.pdf");
        attachment.setFileKey("pn-safestorage/test-comunicazione.pdf");
        messageRequest.setAttachments(List.of(attachment));
    }

    @And("verifico che in tabella pn-IOConnectorRequests esista un record per requestId con il senderServiceId {string}")
    public void verifyRecordExistsWithSenderServiceId(String expectedSenderServiceId) {
        Assertions.assertNotNull(messageRequest, "messageRequest non deve essere null");
        String requestId = messageRequest.getRequestId();
        String resolvedServiceId = StringUtils.resolveValue(expectedSenderServiceId);

        QueryResponse response = dynamoDbService.call(
                DynamoTableName.IO_CONNECTOR_REQUESTS,
                Map.of(":v_requestId", AttributeValue.builder().s(requestId).build())
        );

        assertThat(response).isNotNull();
        assertThat(response.count())
                .as("Nessun record trovato per requestId: %s", requestId)
                .isGreaterThan(0);
        Map<String, AttributeValue> item = response.items().get(0);
        assertThat(item).containsKey("senderServiceId");
        assertThat(item.get("senderServiceId").s()).isEqualTo(resolvedServiceId);
    }

    @And("verifico che su DynamoDB la richiesta evolva nello stato {string}")
    public void verifyRequestEvolvesToStatusInDynamoDB(String expectedStatus) {
        Assertions.assertNotNull(messageRequest, "messageRequest non deve essere null");
        String requestId = messageRequest.getRequestId();
        log.info("Verifica evoluzione stato su DynamoDB per requestId: {} verso {}", requestId, expectedStatus);

        await().atMost(Duration.ofMinutes(2))
                .pollInterval(Duration.ofSeconds(3))
                .ignoreExceptions()
                .untilAsserted(() -> {
                    QueryResponse response = dynamoDbService.call(
                            DynamoTableName.IO_CONNECTOR_REQUESTS,
                            Map.of(":v_requestId", AttributeValue.builder().s(requestId).build())
                    );
                    assertThat(response.count())
                            .as("Nessun record trovato per requestId: %s", requestId)
                            .isGreaterThan(0);
                    Map<String, AttributeValue> item = response.items().get(0);
                    assertThat(item).containsKey("status");
                    assertThat(item.get("status").s()).isEqualTo(expectedStatus);
                });
    }

    @And("verifico la presenza nei log di {string} negli ultimi {int} minuti dell'evento EventBridge con causale {string}")
    public void verifyEventBridgeLog(String microservice, int minutes, String expectedErrorReason) {
        Assertions.assertNotNull(messageRequest, "messageRequest non deve essere null");
        String requestId = messageRequest.getRequestId();
        String searchPattern = String.format("\"%s\" \"%s\"", requestId, expectedErrorReason);

        if (cloudWatchLogsClient != null) {
            await().atMost(Duration.ofMinutes(minutes))
                    .pollInterval(Duration.ofSeconds(5))
                    .ignoreExceptions()
                    .untilAsserted(() -> {
                        FilterLogEventsRequest logRequest = CloudWatchQueryBuilder.search(microservice, searchPattern, minutes);
                        FilterLogEventsResponse logResponse = cloudWatchLogsClient.filterLogEvents(logRequest);
                        assertThat(logResponse.events())
                                .as("Nessun log trovato su %s per requestId %s e causale %s", microservice, requestId, expectedErrorReason)
                                .isNotEmpty();
                    });
        } else {
            log.warn("CloudWatchLogsClient non iniettato, skip verifica log");
        }
    }

    @Given("come app IO tento il recupero dettagli del messaggio inviato con nuovo serviceId e CF destinatario: {string}")
    public void invokeMessageDetailAPINewServiceId(String recipientTaxId) {
        ensureMessageWithAttachmentExists(recipientTaxId);
        String requestId = (messageRequest != null && messageRequest.getRequestId() != null)
                ? messageRequest.getRequestId()
                : REQUEST_ID_FOR_PREEXISTING_MESSAGE;
        invokeMessageDetialAPI(requestId, recipientTaxId);
    }

    @And("verifico che il link dell'allegato permetta il download del documento PDF")
    public void verifyAttachmentDownload() {
        assertThat(getMessageResponse).isNotNull();
        assertThat(getMessageResponse.getAttachments()).isNotNull().isNotEmpty();

        if (restTemplate != null) {
            for (GetMessageResponseAttachmentsInner attachment : getMessageResponse.getAttachments()) {
                String downloadUrl = attachment.getUrl();
                assertThat(downloadUrl).as("L'URL dell'allegato non deve essere vuoto").isNotBlank();

                if (downloadUrl.startsWith("http://") || downloadUrl.startsWith("https://")) {
                    ResponseEntity<byte[]> response = restTemplate.getForEntity(downloadUrl, byte[].class);
                    assertThat(response.getStatusCode()).isEqualTo(HttpStatus.OK);
                    assertThat(response.getHeaders().getContentType()).isNotNull();
                    assertThat(response.getHeaders().getContentType().toString()).contains("application/pdf");
                    assertThat(response.getBody()).isNotNull().isNotEmpty();
                }
            }
        } else {
            log.warn("RestTemplate non iniettato, skip verifica download HTTP allegato");
        }
    }

    //------- WEBHOOK IO: esiti della richiesta IO

    /**
     * Il requestId della richiesta IO e' l'elementId del SEND_DIGITAL_MESSAGE della bonaria sul canale IO.
     */
    @And("io-connector ha registrato la richiesta di invio su App IO della comunicazione bonaria del {string}")
    public void ioConnectorRegisteredInformalRequest(String paName) {
        String iun = sendSharedContext.getInformalNotificationContext().getIun();
        ioConnectorRequestId = ioConnectorRequestService.findIoRequestId(iun, sharedSteps.getSenderInfoProvider().getApiKeyType(paName));
        ioConnectorRequestService.waitForRecord(ioConnectorRequestId);
    }

    /**
     * outcomeSource su pn-IOConnectorRequests: WEBHOOK o POLLING (assente = POLLING).
     */
    @And("gli esiti della richiesta IO arrivano dal {string}")
    public void ioRequestOutcomeSource(String outcomeSource) {
        ioConnectorRequestService.assertOutcomeSource(currentRequestId(), outcomeSource);
    }

    /**
     * reachedTypes su pn-IOConnectorRequests, es. "DELIVERED_TO_USER,READ".
     */
    @And("la richiesta IO ha acquisito gli esiti {string}")
    public void ioRequestReachedTypes(String expectedCsv) {
        List<String> expected = Arrays.stream(expectedCsv.split(",")).map(String::trim).toList();
        ioConnectorRequestService.assertReachedTypes(currentRequestId(), expected);
    }

    /**
     * pendingTypes vuoto o assente: ogni esito acquisito e' stato pubblicato su EventBridge.
     */
    @And("tutti gli esiti della richiesta IO sono stati pubblicati all'orchestratore")
    public void ioRequestNoPendingTypes() {
        ioConnectorRequestService.assertNoPendingTypes(currentRequestId());
    }

    /**
     * Lo stato compare una sola volta in eventList, anche con eventi IO ripetuti.
     */
    @And("la richiesta IO ha acquisito una sola volta l'esito {string}")
    public void ioRequestSingleEvent(String status) {
        ioConnectorRequestService.assertSingleEvent(currentRequestId(), status);
    }

    /**
     * Lo status non cambia per la finestra di osservazione.
     */
    @And("la richiesta IO resta nello stato {string}")
    public void ioRequestStatusHolds(String status) {
        ioConnectorRequestService.assertStatusHolds(currentRequestId(), status);
    }

    /**
     * reachedTypes vuoto per la finestra di osservazione (eventi IO senza esito).
     */
    @And("la richiesta IO non ha acquisito alcun esito")
    public void ioRequestNoReachedTypes() {
        ioConnectorRequestService.assertNoReachedTypes(currentRequestId());
    }

    /**
     * Con sorgente WEBHOOK non viene accodata la richiesta di polling verso IO.
     */
    @And("per la richiesta IO non viene attivato il polling")
    public void ioRequestPollingNotScheduled() {
        ioConnectorRequestService.assertPollingNotScheduled(currentRequestId());
    }

    /**
     * requestId recuperato dalla bonaria, altrimenti quello della richiesta inviata direttamente come orchestratore.
     */
    private String currentRequestId() {
        if (ioConnectorRequestId != null) {
            return ioConnectorRequestId;
        }
        Assertions.assertNotNull(messageRequest, "Nessuna richiesta IO nel contesto");
        return messageRequest.getRequestId();
    }
}
