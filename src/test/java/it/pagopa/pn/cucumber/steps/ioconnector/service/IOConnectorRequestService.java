package it.pagopa.pn.cucumber.steps.ioconnector.service;

import it.pagopa.pn.client.b2b.pa.domain.DynamoTableName;
import it.pagopa.pn.client.b2b.pa.generated.openapi.clients.externalb2bpainformal.model.InformalTimelineElementV1;
import it.pagopa.pn.client.b2b.pa.service.DynamoDbService;
import it.pagopa.pn.client.b2b.pa.service.impl.PnPaB2bExternalInformalClientImpl;
import it.pagopa.pn.client.b2b.pa.service.utils.SettableApiKey;
import it.pagopa.pn.cucumber.steps.informalNotification.utils.NotificationInformalUtilsWorkFlowV1;
import it.pagopa.pn.cucumber.utils.ObservationWindow;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import software.amazon.awssdk.services.dynamodb.model.AttributeValue;
import software.amazon.awssdk.services.dynamodb.model.QueryResponse;

import java.time.Duration;
import java.util.List;
import java.util.Map;
import java.util.Optional;

import static org.assertj.core.api.Assertions.assertThat;
import static org.awaitility.Awaitility.await;

/**
 * Lettura e verifica delle richieste di pn-io-connector (tabella pn-IOConnectorRequests).
 * Il requestId coincide con l'elementId dell'elemento SEND_DIGITAL_MESSAGE della bonaria sul canale IO.
 */
@Service
@RequiredArgsConstructor
public class IOConnectorRequestService {

    private static final String SEND_DIGITAL_MESSAGE = "SEND_DIGITAL_MESSAGE";
    private static final String IO_CHANNEL_SUFFIX = ".CHANNEL_IO";
    private static final String POLLING = "POLLING";

    private static final Duration TIMEOUT = Duration.ofMinutes(2);
    private static final Duration POLL_INTERVAL = Duration.ofSeconds(3);
    // Finestra in cui un esito o uno stato, una volta acquisito, non deve cambiare o ripetersi.
    // TODO: valutare se censirla come property.
    private static final Duration OBSERVATION_WINDOW = Duration.ofSeconds(30);

    private final DynamoDbService dynamoDbService;
    private final PnPaB2bExternalInformalClientImpl informalClient;

    // ---------------------------------------------------------------------------------------------------------
    // Recupero della richiesta
    // ---------------------------------------------------------------------------------------------------------

    public String findIoRequestId(String iun, SettableApiKey.ApiKeyType apiKeyType) {
        List<InformalTimelineElementV1> sends = NotificationInformalUtilsWorkFlowV1.waitForTimelineElementsByCategory(
                () -> informalClient.getSentInformalNotificationSender(iun, true, apiKeyType), SEND_DIGITAL_MESSAGE);
        return sends.stream()
                .map(InformalTimelineElementV1::getElementId)
                .filter(id -> id != null && id.endsWith(IO_CHANNEL_SUFFIX))
                .findFirst()
                .orElseThrow(() -> new AssertionError("Nessun " + SEND_DIGITAL_MESSAGE + " sul canale IO per la bonaria " + iun));
    }

    public Map<String, AttributeValue> waitForRecord(String requestId) {
        return await().atMost(TIMEOUT).pollInterval(POLL_INTERVAL).ignoreExceptions()
                .until(() -> findRecord(requestId), Optional::isPresent)
                .orElseThrow();
    }

    /** serviceId del servizio IO del mittente: e' il {serviceId} del path del webhook e va ripetuto nel body. */
    public String getSenderServiceId(String requestId) {
        return waitForStringAttribute(requestId, "senderServiceId");
    }

    /**
     * Id del messaggio restituito da IO, da mettere negli eventi del webhook. Viene scritto dopo la risposta di IO,
     * quindi si attende l'attributo e non solo il record.
     * TODO-DEV: confermare il nome dell'attributo (chiave del GSI ioMessageIdIndex).
     */
    public String getIoMessageId(String requestId) {
        return waitForStringAttribute(requestId, "ioMessageId");
    }

    // ---------------------------------------------------------------------------------------------------------
    // Verifiche
    // ---------------------------------------------------------------------------------------------------------

    /** outcomeSource: se assente (record precedenti al rilascio) vale POLLING. */
    public void assertOutcomeSource(String requestId, String expected) {
        await().atMost(TIMEOUT).pollInterval(POLL_INTERVAL).ignoreExceptions().untilAsserted(() ->
                assertThat(stringOrDefault(waitForRecord(requestId), "outcomeSource", POLLING))
                        .as("outcomeSource della richiesta %s", requestId)
                        .isEqualTo(expected));
    }

    public void assertReachedTypes(String requestId, List<String> expected) {
        await().atMost(TIMEOUT).pollInterval(POLL_INTERVAL).ignoreExceptions().untilAsserted(() ->
                assertThat(stringSet(waitForRecord(requestId), "reachedTypes"))
                        .as("reachedTypes della richiesta %s", requestId)
                        .containsExactlyInAnyOrderElementsOf(expected));
    }

    public void assertNoPendingTypes(String requestId) {
        await().atMost(TIMEOUT).pollInterval(POLL_INTERVAL).ignoreExceptions().untilAsserted(() ->
                assertThat(stringSet(waitForRecord(requestId), "pendingTypes"))
                        .as("pendingTypes della richiesta %s", requestId)
                        .isEmpty());
    }

    /** Lo stato compare una sola volta in eventList per tutta la finestra (intercetta i doppioni tardivi). */
    public void assertSingleEvent(String requestId, String status) {
        await().atMost(TIMEOUT).pollInterval(POLL_INTERVAL).ignoreExceptions()
                .until(() -> !eventsWithStatus(waitForRecord(requestId), status).isEmpty());

        List<Map<String, AttributeValue>> events = ObservationWindow.assertHoldsFor(OBSERVATION_WINDOW, POLL_INTERVAL,
                () -> eventsWithStatus(waitForRecord(requestId), status),
                current -> assertThat(current).as("Più di un evento %s per la richiesta %s", status, requestId)
                        .hasSizeLessThanOrEqualTo(1));
        assertThat(events).as("Atteso un evento %s per la richiesta %s", status, requestId).hasSize(1);
    }

    /** Lo stato non cambia per tutta la finestra (es. read.false dopo READ). */
    public void assertStatusHolds(String requestId, String expected) {
        ObservationWindow.assertHoldsFor(OBSERVATION_WINDOW, POLL_INTERVAL,
                () -> stringOrDefault(waitForRecord(requestId), "status", null),
                status -> assertThat(status).as("status della richiesta %s", requestId).isEqualTo(expected));
    }

    public void assertNoReachedTypes(String requestId) {
        ObservationWindow.assertHoldsFor(OBSERVATION_WINDOW, POLL_INTERVAL,
                () -> stringSet(waitForRecord(requestId), "reachedTypes"),
                types -> assertThat(types).as("reachedTypes della richiesta %s", requestId).isEmpty());
    }

    /** TODO (DEV): confermare che con sorgente WEBHOOK pollingMaxDate non venga valorizzato. */
    public void assertPollingNotScheduled(String requestId) {
        assertThat(waitForRecord(requestId))
                .as("pollingMaxDate valorizzato per la richiesta %s", requestId)
                .doesNotContainKey("pollingMaxDate");
    }

    // ---------------------------------------------------------------------------------------------------------

    private Optional<Map<String, AttributeValue>> findRecord(String requestId) {
        QueryResponse response = dynamoDbService.call(DynamoTableName.IO_CONNECTOR_REQUESTS,
                Map.of(":v_requestId", AttributeValue.builder().s(requestId).build()));
        return response.items().stream().findFirst();
    }

    private String waitForStringAttribute(String requestId, String attribute) {
        try {
            return await().atMost(TIMEOUT).pollInterval(POLL_INTERVAL).ignoreExceptions()
                    .until(() -> stringOrDefault(waitForRecord(requestId), attribute, null), value -> value != null && !value.isBlank());
        } catch (org.awaitility.core.ConditionTimeoutException e) {
            throw new AssertionError(attribute + " assente sulla richiesta " + requestId + " in pn-IOConnectorRequests", e);
        }
    }

    private static String stringOrDefault(Map<String, AttributeValue> item, String attribute, String defaultValue) {
        AttributeValue value = item.get(attribute);
        return value != null && value.s() != null ? value.s() : defaultValue;
    }

    /** TODO: se DEV salva reachedTypes/pendingTypes come lista invece che come String Set, leggere value.l(). */
    private static List<String> stringSet(Map<String, AttributeValue> item, String attribute) {
        AttributeValue value = item.get(attribute);
        return value != null && value.hasSs() ? value.ss() : List.of();
    }

    private static List<Map<String, AttributeValue>> eventsWithStatus(Map<String, AttributeValue> item, String status) {
        AttributeValue eventList = item.get("eventList");
        if (eventList == null || !eventList.hasL()) {
            return List.of();
        }
        return eventList.l().stream()
                .map(AttributeValue::m)
                .filter(event -> event.get("status") != null && status.equals(event.get("status").s()))
                .toList();
    }
}
