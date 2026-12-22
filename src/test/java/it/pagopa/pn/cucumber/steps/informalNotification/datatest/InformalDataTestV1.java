package it.pagopa.pn.cucumber.steps.informalNotification.datatest;


import it.pagopa.pn.client.b2b.pa.generated.openapi.clients.externalb2bpainformal.model.*;
import lombok.Data;

import java.util.Map;

//Per aggiungere nuovi campi aggiornare anche la classe: NotificationInformalUtilsWorkFlowV1
@Data
public class InformalDataTestV1 {

    private InformalTimelineElementV1 timelineElement;

    public static InformalDataTestV1 convertMap(Map<String, String> data) {

        if (data == null || data.isEmpty()) {
            return null;
        }
        if (data.size() == 1 && data.get("NULL") != null) {
            return null;
        }
        try {
            String recIndex = data.get("details_recIndex");
            String responseStatus = data.get("details_responseStatus");
            String digitalAddressSource = data.get("details_digitalAddressSource");
            String sentAttemptMade = data.get("details_sentAttemptMade");
            String sourceElementId = data.get("details_sourceElementId");
            String deliveryDetailFailureCause = data.get("details_deliveryDetailFailureCause");
            String channel = data.get("details_channel");
            String deliveryDetailCode = data.get("details_deliveryDetailCode");
            String isAvailable = data.get("details_isAvailable");
            String isTosAccepted = data.get("details_isTosAccepted");
            String digitalAddressAddress = data.get("details_digitalAddress_address");
            String digitalAddressType = data.get("details_digitalAddress_type");
            String completionFeedback = data.get("details_completionFeedback");

            DigitalAddress digitalAddress = null;

            if (digitalAddressAddress != null || digitalAddressType != null) {
                digitalAddress = new DigitalAddress().address(digitalAddressAddress).type(digitalAddressType);
            }
            InformalDataTestV1 result = new InformalDataTestV1();

            InformalTimelineElementDetailsV1 details = new InformalTimelineElementDetailsV1()
                    .recIndex(recIndex != null ? Integer.valueOf(recIndex) : null)
                    .responseStatus(responseStatus != null ? ResponseStatus.valueOf(responseStatus) : null)
                    .digitalAddressSource(digitalAddressSource != null ? DigitalAddressSource.valueOf(digitalAddressSource) : null)
                    .digitalAddress(digitalAddress)
                    .isAvailable(parseBooleanStrict(isAvailable))
                    .isTosAccepted(parseBooleanStrict(isTosAccepted))
                    .sentAttemptMade(sentAttemptMade != null ? Integer.valueOf(sentAttemptMade) : null)
                    .sourceElementId(sourceElementId)
                    .completionFeedback(completionFeedback)
                    .channel(channel)
                    .deliveryDetail(
                            deliveryDetailCode != null || deliveryDetailFailureCause != null ? new AnalogDeliveryDetail()
                                    .code(deliveryDetailCode)
                                    .failureCause(deliveryDetailFailureCause) : null
                    );

            InformalTimelineElementV1 element = new InformalTimelineElementV1().details(details);

            result.setTimelineElement(element);

            return result;

        } catch (Exception e) {
            throw new RuntimeException(e);
        }
    }

    private static Boolean parseBooleanStrict(String value) {
        if (value == null) {
            return null;
        }
        if ("true".equalsIgnoreCase(value)) {
            return true;
        }
        if ("false".equalsIgnoreCase(value)) {
            return false;
        }
        throw new IllegalArgumentException("Invalid boolean value: '" + value + "'. Expected 'true' or 'false'.");
    }
}