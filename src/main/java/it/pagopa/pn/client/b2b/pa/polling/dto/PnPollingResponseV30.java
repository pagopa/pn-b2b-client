package it.pagopa.pn.client.b2b.pa.polling.dto;

import it.pagopa.pn.client.b2b.pa.generated.openapi.clients.externalb2bpabundle.model.FullSentNotificationV29;
import it.pagopa.pn.client.b2b.pa.generated.openapi.clients.externalb2bpabundle.model.NewNotificationRequestStatusResponseV26;
import it.pagopa.pn.client.b2b.pa.generated.openapi.clients.externalb2bpabundle.model.NotificationStatusHistoryElementV26;
import it.pagopa.pn.client.b2b.pa.generated.openapi.clients.externalb2bpabundle.model.TimelineElementV28;
import it.pagopa.pn.client.b2b.webhook.generated.openapi.clients.externalb2bwebhook.model.ProgressResponseElementV30;
import lombok.Getter;
import lombok.Setter;

import java.util.List;

@Getter
@Setter
public class PnPollingResponseV30 extends PnPollingResponse {

    private FullSentNotificationV29 notification;
    private NewNotificationRequestStatusResponseV26 statusResponse;
    private TimelineElementV28 timelineElement;
    private NotificationStatusHistoryElementV26 notificationStatusHistoryElement;
    private List<ProgressResponseElementV30> progressResponseElementList;
    private ProgressResponseElementV30 progressResponseElement;
}