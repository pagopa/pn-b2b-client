package it.pagopa.pn.cucumber.steps.pa.builders;

import it.pagopa.pn.client.b2b.web.generated.openapi.clients.externalDowntimeLogs.model.PnFunctionality;
import it.pagopa.pn.client.b2b.web.generated.openapi.clients.externalDowntimeLogs.model.PnFunctionalityStatus;
import it.pagopa.pn.client.b2b.web.generated.openapi.clients.externalDowntimeLogs.model.PnStatusUpdateEvent;
import org.springframework.stereotype.Component;

import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.time.temporal.ChronoUnit;
import java.util.List;

@Component
public class DowntimeEventBuilder {

    public static final String SOURCE = "pn-b2b-client";
    // senza descrizione pn-templates-engine rifiuta la generazione dell'atto opponibile
    private static final String HTML_DESCRIPTION = "<p>Disservizio di prova creato dai test automatici</p>";

    // pn-downtime-logs scarta gli eventi con timestamp futuro: inizio e fine stanno prima della chiamata
    public List<PnStatusUpdateEvent> buildResolvedDowntime(PnFunctionality functionality) {
        OffsetDateTime end = OffsetDateTime.now(ZoneOffset.UTC).minusMinutes(1).truncatedTo(ChronoUnit.MILLIS);
        OffsetDateTime start = end.minusMinutes(1);
        return List.of(
                buildEvent(PnFunctionalityStatus.KO, start, functionality),
                buildEvent(PnFunctionalityStatus.OK, end, functionality));
    }

    private PnStatusUpdateEvent buildEvent(PnFunctionalityStatus status, OffsetDateTime timestamp, PnFunctionality functionality) {
        return new PnStatusUpdateEvent()
                .status(status)
                .timestamp(timestamp)
                .functionality(List.of(functionality))
                .sourceType(PnStatusUpdateEvent.SourceTypeEnum.OPERATOR)
                .source(SOURCE)
                .htmlDescription(HTML_DESCRIPTION);
    }
}
