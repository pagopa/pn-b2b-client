package it.pagopa.pn.client.b2b.pa.polling.dto;

import it.pagopa.pn.client.b2b.pa.generated.openapi.clients.externalb2bpabundle.model.FullSentNotificationV20;
import it.pagopa.pn.client.b2b.pa.generated.openapi.clients.externalb2bpabundle.model.NewNotificationRequestStatusResponse;
import it.pagopa.pn.client.b2b.pa.generated.openapi.clients.externalb2bpabundle.model.NotificationStatusHistoryElement;
import it.pagopa.pn.client.b2b.pa.generated.openapi.clients.externalb2bpabundle.model.TimelineElementV20;
import it.pagopa.pn.client.b2b.webhook.generated.openapi.clients.externalb2bwebhook.model.ProgressResponseElement;
import lombok.Getter;
import lombok.Setter;

import java.util.List;


@Getter
@Setter
public class PnPollingResponseV20 extends PnPollingResponse {

    private FullSentNotificationV20 notification;
    private NewNotificationRequestStatusResponse statusResponse;
    private TimelineElementV20 timelineElement;
    private NotificationStatusHistoryElement notificationStatusHistoryElement;
    private List<ProgressResponseElement> progressResponseElementList;
    private ProgressResponseElement progressResponseElement;
}