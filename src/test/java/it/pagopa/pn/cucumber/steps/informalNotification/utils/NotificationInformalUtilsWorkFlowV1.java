package it.pagopa.pn.cucumber.steps.informalNotification.utils;

import it.pagopa.pn.client.b2b.pa.generated.openapi.clients.externalb2bpainformal.model.FullSentInformalNotificationV1;
import it.pagopa.pn.client.b2b.pa.generated.openapi.clients.externalb2bpainformal.model.InformalTimelineElementDetailsV1;
import it.pagopa.pn.client.b2b.pa.generated.openapi.clients.externalb2bpainformal.model.InformalTimelineElementV1;
import it.pagopa.pn.client.b2b.pa.generated.openapi.clients.externalb2bpainformal.model.NewInformalNotificationRequestStatusResponseV1;
import it.pagopa.pn.cucumber.steps.informalNotification.datatest.InformalStatusPollingConfig;
import it.pagopa.pn.cucumber.steps.informalNotification.datatest.InformalTimelinePollingConfig;
import it.pagopa.pn.cucumber.utils.ObservationWindow;
import lombok.extern.slf4j.Slf4j;

import java.time.Duration;
import java.util.Collections;
import java.util.List;
import java.util.concurrent.atomic.AtomicReference;
import java.util.function.Supplier;

import static org.assertj.core.api.Assertions.assertThat;
import static org.awaitility.Awaitility.await;
import static org.junit.jupiter.api.Assertions.*;

@Slf4j
//Per aggiungere nuovi campi aggiornare anche la classe: InformalDataTestV1
public class NotificationInformalUtilsWorkFlowV1 {

    // Finestra in cui un elemento di timeline, una volta prodotto, non deve comparire una seconda volta.
    // TODO: valutare se censirla come property (es. pn.informal.timeline.single-element-window).
    private static final Duration SINGLE_ELEMENT_OBSERVATION_WINDOW = Duration.ofSeconds(30);

    public static void checkTimelineElement(InformalTimelineElementV1 actual, InformalTimelineElementV1 expected) {

        InformalTimelineElementDetailsV1 actualDetails = actual.getDetails();
        InformalTimelineElementDetailsV1 expectedDetails = expected.getDetails();

        if (expectedDetails.getRecIndex() != null) {
            assertEquals(expectedDetails.getRecIndex(), actualDetails.getRecIndex());
        }
        if (expectedDetails.getResponseStatus() != null) {
            assertEquals(expectedDetails.getResponseStatus(), actualDetails.getResponseStatus());
        }
        if (expectedDetails.getDigitalAddressSource() != null) {
            assertEquals(expectedDetails.getDigitalAddressSource(), actualDetails.getDigitalAddressSource());
        }
        if (expectedDetails.getSentAttemptMade() != null) {
            assertEquals(expectedDetails.getSentAttemptMade(), actualDetails.getSentAttemptMade());
        }
        if (expectedDetails.getSourceElementId() != null) {
            assertEquals(expectedDetails.getSourceElementId(), actualDetails.getSourceElementId());
        }
        if (expectedDetails.getCompletionFeedback() != null) {
            assertEquals(expectedDetails.getCompletionFeedback(), actualDetails.getCompletionFeedback());
        }
        if (expectedDetails.getChannel() != null) {
            assertEquals(expectedDetails.getChannel(), actualDetails.getChannel());
        }
        if (expectedDetails.getChannel() != null) {
            assertEquals(expectedDetails.getChannel(), actualDetails.getChannel());
        }

        if (expectedDetails.getIsAvailable() != null) {
            assertEquals(expectedDetails.getIsAvailable(), actualDetails.getIsAvailable());
        }
        if (expectedDetails.getIsTosAccepted() != null) {
            assertEquals(expectedDetails.getIsTosAccepted(), actualDetails.getIsTosAccepted());
        }
        if (expectedDetails.getDeliveryDetail() != null && expectedDetails.getDeliveryDetail().getFailureCause() != null) {
            assertNotNull(actualDetails.getDeliveryDetail());
            assertEquals(expectedDetails.getDeliveryDetail().getFailureCause(), actualDetails.getDeliveryDetail().getFailureCause());
        }
        if (expectedDetails.getDeliveryDetail() != null && expectedDetails.getDeliveryDetail().getCode() != null) {
            assertNotNull(actualDetails.getDeliveryDetail());
            assertEquals(expectedDetails.getDeliveryDetail().getCode(), actualDetails.getDeliveryDetail().getCode());
        }
        if (expectedDetails.getDigitalAddress() != null) {

            if (expectedDetails.getDigitalAddress().getAddress() != null) {
                assertEquals(expectedDetails.getDigitalAddress().getAddress(), actualDetails.getDigitalAddress().getAddress());
            }
            if (expectedDetails.getDigitalAddress().getType() != null) {
                assertEquals(expectedDetails.getDigitalAddress().getType(), actualDetails.getDigitalAddress().getType());
            }
        }
    }

    public static List<InformalTimelineElementV1> getTimelineElementsByCategory(FullSentInformalNotificationV1 notification, String category) {
        if (notification == null || notification.getTimeline() == null) {
            return Collections.emptyList();
        }
        return notification.getTimeline().stream().filter(t -> t.getCategory() != null && category.equals(t.getCategory().getValue())).toList();
    }

    /**
     * Esito di {@link #checkTimelineElement} come booleano; senza dettagli attesi ogni elemento corrisponde.
     */
    public static boolean matches(InformalTimelineElementV1 actual, InformalTimelineElementV1 expected) {
        if (expected == null || expected.getDetails() == null) {
            return true;
        }
        try {
            checkTimelineElement(actual, expected);
            return true;
        } catch (AssertionError e) {
            return false;
        }
    }

    public static List<InformalTimelineElementV1> getMatchingTimelineElements(FullSentInformalNotificationV1 notification, String category, InformalTimelineElementV1 expected) {
        return getTimelineElementsByCategory(notification, category).stream()
                .filter(actual -> matches(actual, expected))
                .toList();
    }

    /**
     * Attende l'elemento con i dettagli attesi e verifica che, per tutta la finestra di osservazione, nella timeline
     * ce ne sia uno solo: intercetta i doppioni che arrivano dopo il primo (es. eventi IO ripetuti).
     */
    public static InformalTimelineElementV1 waitForSingleTimelineElement(Supplier<FullSentInformalNotificationV1> notificationSupplier, String category, InformalTimelineElementV1 expected) {

        waitForTimelineElement(notificationSupplier, category, expected);

        List<InformalTimelineElementV1> matching = ObservationWindow.assertHoldsFor(
                SINGLE_ELEMENT_OBSERVATION_WINDOW,
                getPollingInterval(category),
                () -> getMatchingTimelineElements(notificationSupplier.get(), category, expected),
                current -> assertThat(current)
                        .as("Più di un elemento %s con i dettagli attesi nella timeline della notifica bonaria", category)
                        .hasSizeLessThanOrEqualTo(1));
        assertThat(matching)
                .as("Atteso un solo elemento %s con i dettagli attesi nella timeline della notifica bonaria", category)
                .hasSize(1);
        return matching.get(0);
    }

    public static List<InformalTimelineElementV1> waitForTimelineElementsByCategory(Supplier<FullSentInformalNotificationV1> notificationSupplier, String category) {
        Duration timeout = getTimeout(category);
        Duration pollInterval = getPollingInterval(category);

        AtomicReference<List<InformalTimelineElementV1>> foundElements = new AtomicReference<>(Collections.emptyList());
        await().atMost(timeout).pollInterval(pollInterval).until(() -> {
            FullSentInformalNotificationV1 notification = notificationSupplier.get();
            List<InformalTimelineElementV1> elements = getTimelineElementsByCategory(notification, category);
            foundElements.set(elements);
            return !elements.isEmpty();
        });
        return foundElements.get();
    }

    public static Duration getTimeout(String category) {
        InformalTimelinePollingConfig.DefaultElementTimeValue config = getPollingConfig(category);
        return Duration.ofSeconds(config.getNumCheck() * config.getWaitingMultiplier());
    }

    public static Duration getPollingInterval(String category) {
        InformalTimelinePollingConfig.DefaultElementTimeValue config = getPollingConfig(category);
        return Duration.ofSeconds(config.getWaitingMultiplier());
    }

    public static InformalTimelinePollingConfig.DefaultElementTimeValue getPollingConfig(String category) {

        return InformalTimelinePollingConfig.DefaultElementTimeValue.valueOf(category);
    }

    public static InformalTimelineElementV1 waitForTimelineElement(Supplier<FullSentInformalNotificationV1> notificationSupplier, String category, InformalTimelineElementV1 expected) {

        Duration timeout = getTimeout(category);
        Duration pollInterval = getPollingInterval(category);

        AtomicReference<InformalTimelineElementV1> foundElement = new AtomicReference<>();
        AtomicReference<FullSentInformalNotificationV1> lastNotification = new AtomicReference<>();
        try {

            await().atMost(timeout).pollInterval(pollInterval).until(() -> {

                FullSentInformalNotificationV1 notification = notificationSupplier.get();
                lastNotification.set(notification);
                List<InformalTimelineElementV1> elements = getTimelineElementsByCategory(notification, category);

                if (elements.isEmpty()) {
                    return false;
                }
                // Nessun dettaglio atteso: basta che esista almeno un elemento
                if (expected == null || expected.getDetails() == null) {
                    foundElement.set(elements.get(0));
                    return true;
                }
                for (InformalTimelineElementV1 actual : elements) {
                    try {
                        checkTimelineElement(actual, expected);
                        foundElement.set(actual);
                        return true;

                    } catch (AssertionError ignored) {
                    }
                }
                return false;
            });

        } catch (Exception e) {

            FullSentInformalNotificationV1 notification = lastNotification.get();

            throw new AssertionError("""
                    Elemento timeline non trovato. Categoria attesa: %s Ultima FullSentInformalNotificationV1: %s """.formatted(category, notification), e);
        }
        return foundElement.get();
    }

    public static NewInformalNotificationRequestStatusResponseV1 waitForStatus(Supplier<NewInformalNotificationRequestStatusResponseV1> statusSupplier, String expectedStatus) {

        AtomicReference<NewInformalNotificationRequestStatusResponseV1> responseRef = new AtomicReference<>();
        AtomicReference<String> stopStatusReached = new AtomicReference<>();
        AtomicReference<String> lastStatus = new AtomicReference<>();

        InformalStatusPollingConfig.DefaultStatusValue config = InformalStatusPollingConfig.DefaultStatusValue.valueOf(expectedStatus);

        await().atMost(Duration.ofMinutes(12)).pollInterval(Duration.ofSeconds(5)).until(() -> {
            NewInformalNotificationRequestStatusResponseV1 response = statusSupplier.get();

            responseRef.set(response);

            if (response == null) {
                return false;
            }
            String actualStatus = response.getNotificationRequestStatus();

            lastStatus.set(actualStatus);

            if (config.getStopStatuses().contains(actualStatus)) {
                stopStatusReached.set(actualStatus);
                return true;
            }
            return expectedStatus.equals(actualStatus);
        });

        if (stopStatusReached.get() != null) {
            fail("Atteso stato " + expectedStatus + " ma raggiunto lo stato " + stopStatusReached.get());
        }

        if (responseRef.get() == null) {
            fail("Nessuna response disponibile. " + "Atteso stato: " + expectedStatus);
        }
        return responseRef.get();
    }

}
