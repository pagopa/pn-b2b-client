package it.pagopa.pn.client.b2b.pa.polling.dto;

import lombok.Builder;
import lombok.Getter;
import lombok.Setter;
import java.util.UUID;


@Getter
@Builder
@Setter
public class PnPollingParameter {
    private int user;
    private int deepCount;
    private UUID streamId;
    private String value;
    // scritto dal thread di Awaitility pagina per pagina, letto dallo step a fine attesa
    private volatile String lastEventId;
    private PollingType pollingType;
    public enum PollingType {SLOW, RAPID, SHORT}
    private PnPollingPredicate pnPollingPredicate;
    private PnPollingWebhook pnPollingWebhook;
    private PnPollingPaymentInfo pnPollingPaymentInfo;
}