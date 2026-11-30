package it.pagopa.pn.client.b2b.pa.domain;

import lombok.Getter;

@Getter
public enum DynamoTableName {
    TIMELINE("pn-Timelines"),//da usare per ricerche filtrate (iun + category)
    TIMELINE_FULL("pn-Timelines"),//da usare per recuperare l'intera timeline (solo iun)
    PAYMENT_INFO("pn-PaymentInfo"),
    NOTIFICATION_DELIVERY_COST("pn-NotificationDeliveryCost"),
    ONBOARD_INSTITUTIONS("pn-OnboardInstitutions"),
    NOTIFICATION_REWORKS("pn-NotificationReworks"),
    REWORKED_TIMELINES_FOR_INVOICING("pn-ReworkedTimelinesForInvoicing"),
    TIMELINES_FOR_INVOICING("pn-TimelinesForInvoicing"),
    INFORMAL_TIMELINES_FOR_INVOICING("pn-InformalTimelinesForInvoicing"),
    COST_COMPONENTS("pn-CostComponents"),
    COST_UPDATE_RESULT("pn-CostUpdateResult"),
    USER_ATTRIBUTES("pn-UserAttributes"),
    IO_CONNECTOR_REQUESTS("pn-IOConnectorRequests"),
    BATCH_REQUESTS_WITH_INDEX_SEND_STATUS("pn-batchRequests"),
    BATCH_REQUESTS_WITH_INDEX_STATUS("pn-batchRequests"),
    BATCH_POLLING("pn-batchPolling"),
    NATIONAL_REGISTRIES_REQUESTS("pn-NationalRegistriesRequests"),
    PAPER_REQUEST_ERROR("pn-PaperRequestError"),
    PAPER_TRACKER_ERROR("pn-paperTrackerError"),
    PAPER_TRACKINGS("pn-PaperTrackings"),
    NOTIFICATIONS("pn-Notifications"),
    NATIONAL_REGISTRIES_REQUESTS("pn-NationalRegistriesRequests"),
    NATIONAL_REGISTRIES_BATCHES("pn-NationalRegistriesBatches"),
    NATIONAL_REGISTRIES_REQUESTS_WITH_INDEX_REGISTRY_STATUS("pn-NationalRegistriesRequests"),
    NATIONAL_REGISTRIES_BATCHES_WITH_INDEX_STATUS("pn-NationalRegistriesBatches"),
    NOTIFICATIONS_METADATA("pn-NotificationsMetadata"),
    PT_DELEGATIONS("pn-PtDelegations"),
    CAMPAIGNS("pn-Campaigns");

    private final String value;

    DynamoTableName(String value) {
        this.value = value;
    }

}
