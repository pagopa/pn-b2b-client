package it.pagopa.interop.authorization.service.utils;

import it.pagopa.interop.conf.InteropClientConfigs;
import lombok.Getter;
import lombok.extern.slf4j.Slf4j;

import java.util.function.Function;
import java.util.function.Predicate;
import java.util.function.Supplier;

@Slf4j
public class PollingService {
    private static final double DOCUMENTS_MAX_TRY_MULTIPLIER = 3.0;
    private static final double DOCUMENTS_MAX_SLEEP_MULTIPLIER = 2.0;

    private final InteropClientConfigs interopClientConfigs;
    @Getter
    private final int documentsPollingMaxTries;
    @Getter
    private final int documentsPollingSleepMs;

    public PollingService(InteropClientConfigs interopClientConfigs) {
        this.interopClientConfigs = interopClientConfigs;
        this.documentsPollingMaxTries = (int) (interopClientConfigs.getMaxPollingTry() * DOCUMENTS_MAX_TRY_MULTIPLIER);
        this.documentsPollingSleepMs = (int) (interopClientConfigs.getMaxPollingSleep() * DOCUMENTS_MAX_SLEEP_MULTIPLIER);
    }

    public <T> T makePolling(Supplier<T> promise, Predicate<T> shouldStop, String errorMessage) {
        return makePolling(promise, shouldStop, res -> errorMessage);
    }

    public <T> T makePolling(Supplier<T> promise, Predicate<T> shouldStop, Function<T, String> errorMessageMaker) {
        int maxPollingTry = interopClientConfigs.getMaxPollingTry();
        int maxPollingSleep = interopClientConfigs.getMaxPollingSleep();
        return makePolling(promise, shouldStop, errorMessageMaker, maxPollingTry, maxPollingSleep);
    }

    public <T> T makePollingForDocuments(Supplier<T> promise, Predicate<T> shouldStop, String errorMessage) {
        return makePollingForDocuments(promise, shouldStop, res -> errorMessage);
    }

    public <T> T makePollingForDocuments(Supplier<T> promise, Predicate<T> shouldStop, Function<T, String> errorMessageMaker) {
        return makePolling(promise, shouldStop, errorMessageMaker, documentsPollingMaxTries, documentsPollingSleepMs);
    }

    private static <T> T makePolling(Supplier<T> promise, Predicate<T> shouldStop, Function<T, String> errorMessageMaker, int maxPollingTry, int maxPollingSleep) {
        T response = null;
        try {
            for (int i = 0; i < maxPollingTry; i++) {
                Thread.sleep(maxPollingSleep);

                // Execute the provided function and obtain the result
                response = promise.get();

                boolean shouldStopPolling = shouldStop.test(response);
                if (shouldStopPolling) {
                    return response;
                }
            }
        } catch (InterruptedException e) {
            log.error("Unexpected thread interruption  during polling: {}", e.getMessage());
            Thread.currentThread().interrupt();
        } catch (Exception e) {
            throw new IllegalArgumentException("Error during polling: " + e.getMessage());
        }

        String errorMsg = errorMessageMaker !=null ? errorMessageMaker.apply(response) : "unknown";
        throw new PollingPredicateException("Eventual consistency error: " + errorMsg);
    }

    public static <T> T makePolling(Supplier<T> promise, Predicate<T> shouldStop, String errorMessage, int maxTries, long pollingFrequencyMillis) {
        try {
            for (int i = 0; i < maxTries; i++) {
                // Esegue la funzione di polling
                T response = promise.get();

                // Verifica se la condizione di stop è soddisfatta
                if (shouldStop.test(response)) {
                    return response;
                }

                // Attendi prima del prossimo tentativo (solo se non è l'ultimo)
                if (i < maxTries - 1) {
                    Thread.sleep(pollingFrequencyMillis);
                }
            }
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException("Thread interrupted during polling", e);
        } catch (Exception e) {
            throw new IllegalArgumentException("Error during polling: " + e.getMessage(), e);
        }

        throw new PollingPredicateException("Eventual consistency error: " + errorMessage);
    }

}
