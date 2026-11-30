package it.pagopa.common.util;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.stereotype.Component;
import software.amazon.awssdk.services.cloudwatchlogs.CloudWatchLogsClient;
import software.amazon.awssdk.services.cloudwatchlogs.model.FilterLogEventsRequest;
import software.amazon.awssdk.services.cloudwatchlogs.model.FilteredLogEvent;
import software.amazon.awssdk.services.cloudwatchlogs.paginators.FilterLogEventsIterable;

import java.util.List;
import java.util.Map;

/**
 * Integrazione con CloudWatch Logs: incapsula {@link CloudWatchLogsClient}, cosi' che i consumer (step Cucumber o
 * altri client) dipendano da questo costrutto del modulo common invece che dall'SDK AWS direttamente.
 */
@Component
public class CloudWatchLogsService {

    private final CloudWatchLogsClient cloudWatchLogsClient;
    private final ObjectMapper objectMapper = new ObjectMapper();

    public CloudWatchLogsService(CloudWatchLogsClient cloudWatchLogsClient) {
        this.cloudWatchLogsClient = cloudWatchLogsClient;
    }

    /** Numero di eventi che soddisfano il filtro, negli ultimi {@code minutes} minuti sul log group indicato. */
    public int countMatchingEvents(String logGroup, String filterPattern, long minutes) {
        return fetchMessages(logGroup, filterPattern, minutes).size();
    }

    /**
     * Variante comoda quando i termini di ricerca sono gia' liste di termini da includere/escludere (vedi
     * {@link CloudWatchQueryBuilder#buildFilterPattern}).
     */
    public int countMatchingEvents(String logGroup, List<String> includeTerms, List<String> excludeTerms, long minutes) {
        return countMatchingEvents(logGroup, CloudWatchQueryBuilder.buildFilterPattern(includeTerms, excludeTerms), minutes);
    }

    /**
     * Verifica che, tra i log JSON (un oggetto per riga) individuati da {@code filterPattern}, ne esista almeno uno
     * i cui campi di primo livello soddisfino tutte le {@code fieldAssertions}. Per ciascuna voce:
     * <ul>
     *     <li>valore atteso {@code null} (convenzione {@code $NULL} di {@link StringUtils#resolveValue}): il campo
     *     deve essere assente, sia perche' la chiave non esiste sia perche' vale JSON {@code null};</li>
     *     <li>valore atteso {@link StringUtils#NOT_EMPTY_MARKER} (convenzione {@code $NOT_EMPTY}): il campo deve
     *     essere presente con un valore non vuoto, senza pretenderne uno specifico;</li>
     *     <li>qualsiasi altro valore: il campo deve essere presente e uguale esattamente a quel valore.</li>
     * </ul>
     * A differenza di un filtro CloudWatch a soli termini (vedi {@link #countMatchingEvents}), qui il confronto e'
     * fatto lato client sul contenuto JSON gia' recuperato: necessario perche' i filter pattern di CloudWatch non
     * ammettono caratteri {@code "} letterali nei termini, quindi non possono ancorare in modo affidabile "il campo
     * X vale Y" componendo un filter pattern piu' articolato. Una ricerca per sola sottostringa su un valore breve
     * e comune (es. {@code cx_type=PF}) darebbe un falso positivo se lo stesso valore comparisse in un campo diverso
     * dello stesso log.
     */
    public boolean hasMatchingFields(String logGroup, String filterPattern, long minutes, Map<String, String> fieldAssertions) {
        return fetchMessages(logGroup, filterPattern, minutes).stream().anyMatch(message -> matchesFields(message, fieldAssertions));
    }

    private List<String> fetchMessages(String logGroup, String filterPattern, long minutes) {
        FilterLogEventsRequest request = CloudWatchQueryBuilder.search(logGroup, filterPattern, minutes);
        FilterLogEventsIterable responses = cloudWatchLogsClient.filterLogEventsPaginator(request);
        return responses.events().stream().map(FilteredLogEvent::message).toList();
    }

    private boolean matchesFields(String message, Map<String, String> fieldAssertions) {
        JsonNode json;
        try {
            json = objectMapper.readTree(message);
        } catch (JsonProcessingException e) {
            // messaggio non-JSON (o malformato): non puo' soddisfare un'asserzione sui campi, non e' un errore di programmazione
            return false;
        }
        return fieldAssertions.entrySet().stream().allMatch(expected -> fieldMatches(json, expected.getKey(), expected.getValue()));
    }

    private boolean fieldMatches(JsonNode json, String field, String expectedValue) {
        JsonNode actual = json.get(field);
        boolean present = actual != null && !actual.isNull();
        if (expectedValue == null) {
            return !present;
        }
        if (StringUtils.NOT_EMPTY_MARKER.equals(expectedValue)) {
            return present && !actual.asText().isEmpty();
        }
        return present && expectedValue.equals(actual.asText());
    }
}
