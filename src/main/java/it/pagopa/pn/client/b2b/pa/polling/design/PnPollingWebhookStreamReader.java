package it.pagopa.pn.client.b2b.pa.polling.design;

import lombok.extern.slf4j.Slf4j;
import org.springframework.http.ResponseEntity;
import org.springframework.web.client.HttpClientErrorException;

import java.util.ArrayList;
import java.util.List;
import java.util.function.Function;
import java.util.function.Predicate;

/**
 * Legge le pagine dello stream finché il servizio segnala eventi in coda (retry-after = 0),
 * fermandosi appena compare l'evento cercato.
 */
@Slf4j
public final class PnPollingWebhookStreamReader {
    private static final String RETRY_AFTER_HEADER = "retry-after";
    private static final int MAX_PAGES = 100;

    private PnPollingWebhookStreamReader() {
    }

    public static <E> List<E> readQueuedEvents(Function<String, ResponseEntity<List<E>>> consumeStream,
                                               String lastEventId,
                                               Function<E, String> eventIdOf,
                                               Predicate<E> isSearchedEvent) {
        ResponseEntity<List<E>> response = consumeStream.apply(lastEventId);
        List<E> events = new ArrayList<>(nullToEmpty(response.getBody()));
        int pages = 1;
        while (hasQueuedEvents(response)
                && !nullToEmpty(response.getBody()).isEmpty()
                && events.stream().noneMatch(isSearchedEvent)
                && pages < MAX_PAGES) {
            String cursor = lastEventIdOf(response.getBody(), eventIdOf);
            try {
                response = consumeStream.apply(cursor);
            } catch (HttpClientErrorException.TooManyRequests tooManyRequests) {
                log.info("Stream throttled after {} pages, next read restarts from {}", pages, cursor);
                break;
            }
            events.addAll(nullToEmpty(response.getBody()));
            pages++;
        }
        return events;
    }

    private static boolean hasQueuedEvents(ResponseEntity<?> response) {
        return "0".equals(response.getHeaders().getFirst(RETRY_AFTER_HEADER));
    }

    private static <E> String lastEventIdOf(List<E> page, Function<E, String> eventIdOf) {
        return page.stream()
                .map(eventIdOf)
                .reduce((prev, curr) -> prev.compareTo(curr) < 0 ? curr : prev)
                .orElseThrow();
    }

    private static <E> List<E> nullToEmpty(List<E> list) {
        return list == null ? List.of() : list;
    }
}
