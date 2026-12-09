package it.pagopa.pn.cucumber.steps.pa.webhookVersions;

import it.pagopa.pn.client.b2b.pa.polling.dto.PnPollingWebhook;
import it.pagopa.pn.client.b2b.pa.utils.TimingForPolling;
import it.pagopa.pn.client.b2b.webhook.generated.openapi.clients.externalb2bwebhook.model.CommunicationType;
import it.pagopa.pn.cucumber.steps.pa.AvanzamentoNotificheWebhookB2bSteps;

import java.util.List;
import java.util.UUID;

public interface WebhookStepsInterface {

    /**
     * Ogni classe che implementa WebhookStepsInterface nella propria implementazione dovrà restituire
     * la fullSentNotification relativa alla propria versione ottenuta chiamando il b2b client.
     * Vi dovrà poi essere un metodo PRIVATO getFullSentNotificationVersioned che restituisce l'oggetto
     * castato alla classe corrispondente alla versione in uso.
     */
    Object getFullSentNotification();

    void initializeStreamRequest(String action, String pa);

    void createStreamRequest(List<String> filterValues, int number, String title, String eventType);

    Object retrieveStreamEvent(UUID streamId);

    void deleteStream(UUID streamId);

    void deleteStreams(String pa);

    void cleanWebHookDelete();

    void deleteStreamsBeforeTest(String pa);

    void updateStreamCreatingNewRequest(UUID idStream);

    void updateStreamWithExistingRequest(UUID idStream);

    void updateStreams();

    void checkIfStreamContains(String type, String timelineCategoryOrStatus, boolean contains);

    void createStreamRequestWithGroupsPA(List<String> groupIdByPa);

    UUID getStreamId();

    Object getStreamRequest();

    Object initStreamRequest(Object streamRequest);

    void checkCorrectCancellation();

    void getStreamById(UUID streamId);

    void consumeEventStream(UUID streamId);

    void consumeEventStreamWithHttpInfo(UUID streamId);

    void checkHeader(boolean contains, String headerParameterName, String headerParameterValue);

    void consumeEventStreamAndCheckNumEvents(int numEvents);

    void verifyNoEventsInStream();

    void createEventStream(String pa, List<String> listGroups, UUID streamIdToReplace, List<String> filteredValues, boolean forced);

    void disableStream(UUID streamId);

    void disableStreams();

    Object searchTimelineElementInWebhook(String lastEventId, int deepCount, int position, AvanzamentoNotificheWebhookB2bSteps.TimelineElementSearchResult<?> timelineForStream);

    String getLastReadEventId();

    Object searchStatusElementInWebhook(String lastEventId, int deepCount, int position, AvanzamentoNotificheWebhookB2bSteps.StatusElementSearchResult<?> statusForStream);

    boolean checkTimeline(AvanzamentoNotificheWebhookB2bSteps.TimelineElementSearchResult<?> timelineForStream);

    boolean checkStatus(AvanzamentoNotificheWebhookB2bSteps.StatusElementSearchResult<?> statusForStream);

    <T> void verifyAssertionsTimeline(AvanzamentoNotificheWebhookB2bSteps.TimelineElementSearchResult<?> timelineForStream, T progressResponseElement);

    default void setValueForWaitForAccepted(String waitForAccepted) {
        // waitForAccepted introdotto a partire dalla V27
    }

    default void setValueForCommunicationType(String communicationType) {
        // communicationType introdotto a partire dalla V30
    }

    void verifyIncrementalEventId();

    <T> AvanzamentoNotificheWebhookB2bSteps.TimelineElementSearchResult<T> getTimelineEventForStream(String timelineEventCategory, TimingForPolling.TimingResult timingForElement);

    <T> AvanzamentoNotificheWebhookB2bSteps.StatusElementSearchResult<T> getStatusEventForStream(String notificationStatusName, TimingForPolling.TimingResult timingForElement);

    <T> PnPollingWebhook getPnPollingWebhook(T timeLineOrStatus);

    void compareTimestampWebhook(String timelineElementCategory, String webhookElementCategory, boolean mustBeEqual);

    void getStreamEventListForStressTest();

    void verificaDeanonimizzazioneEventiTimeline(boolean isDigitale, boolean delega);

    void setProgressResponseElement(Object progressResponseElement);

    List<Object> verificaCorrispondenzaElementiTimelineWebhookAndB2B();

    void checkLegalFactId();

    void checkCorrectDisabling(UUID streamId);

    void verificaPresenzaSercQ(boolean isPresent);

    void checkLegalFactCategory(String timelineCategory, String legalFactCategory, boolean arePresent);

    default void checkCommunicationTypeOfConsumeOutput(CommunicationType communicationType) {
        // communicationType introdotto a partire dalla V30
    }
}