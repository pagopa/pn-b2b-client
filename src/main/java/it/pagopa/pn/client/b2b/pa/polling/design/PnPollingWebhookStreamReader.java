package it.pagopa.pn.client.b2b.pa.polling.design;

import it.pagopa.pn.client.b2b.pa.polling.dto.PnPollingParameter;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.HttpHeaders;
import org.springframework.http.ResponseEntity;
import org.springframework.web.client.HttpClientErrorException;

import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.function.Function;
import java.util.function.Predicate;

/**
 * Legge le pagine dello stream finché il servizio segnala eventi in coda (retry-after = 0),
 * fermandosi appena compare l'evento cercato. Il lastEventId viene salvato dopo ogni pagina
 * e il retry-after (millisecondi) viene rispettato fra un poll e l'altro e fra i tentativi.
 */
@Slf4j
public final class PnPollingWebhookStreamReader {
    private static final String RETRY_AFTER_HEADER = "retry-after";
    private static final int MAX_PAGES = 100;
    private static final Map<UUID, Instant> NEXT_READ_BY_STREAM = new ConcurrentHashMap<>();

    private PnPollingWebhookStreamReader() {
    }

    public static <E> List<E> readQueuedEvents(PnPollingParameter pnPollingParameter,
                                               Function<String, ResponseEntity<List<E>>> consumeStream,
                                               Function<E, String> eventIdOf,
                                               Predicate<E> isSearchedEvent,
                                               Instant deadline) {
        UUID streamId = Objects.requireNonNull(pnPollingParameter.getStreamId());
        List<E> events = new ArrayList<>();
        for (int pages = 0; pages < MAX_PAGES; pages++) {
            Instant now = Instant.now();
            if (!now.isBefore(deadline) || now.isBefore(NEXT_READ_BY_STREAM.getOrDefault(streamId, Instant.MIN))) {
                break;
            }
            ResponseEntity<List<E>> response;
            try {
                response = consumeStream.apply(pnPollingParameter.getLastEventId());
            } catch (HttpClientErrorException.TooManyRequests tooManyRequests) {
                Long retryAfter = retryAfterMillis(tooManyRequests.getResponseHeaders());
                waitBeforeNextRead(streamId, retryAfter);
                log.info("Stream {} throttled after {} pages, next read from {} in {} ms",
                        streamId, pages, pnPollingParameter.getLastEventId(), retryAfter);
                break;
            }
            Long retryAfter = retryAfterMillis(response.getHeaders());
            waitBeforeNextRead(streamId, retryAfter);
            List<E> page = response.getBody() == null ? List.of() : response.getBody();
            events.addAll(page);
            if (page.isEmpty()) {
                break;
            }
            pnPollingParameter.setLastEventId(lastEventIdOf(page, eventIdOf));
            if (!Long.valueOf(0).equals(retryAfter) || page.stream().anyMatch(isSearchedEvent)) {
                break;
            }
        }
        return events;
    }

    private static void waitBeforeNextRead(UUID streamId, Long retryAfter) {
        long wait = retryAfter == null ? 0 : Math.max(0, retryAfter);
        NEXT_READ_BY_STREAM.put(streamId, Instant.now().plusMillis(wait));
    }

    private static Long retryAfterMillis(HttpHeaders headers) {
        String value = headers == null ? null : headers.getFirst(RETRY_AFTER_HEADER);
        try {
            return value == null ? null : Long.valueOf(value.trim());
        } catch (NumberFormatException e) {
            return null;
        }
    }

    private static <E> String lastEventIdOf(List<E> page, Function<E, String> eventIdOf) {
        return page.stream()
                .map(eventIdOf)
                .reduce((prev, curr) -> prev.compareTo(curr) < 0 ? curr : prev)
                .orElseThrow();
    }
}
