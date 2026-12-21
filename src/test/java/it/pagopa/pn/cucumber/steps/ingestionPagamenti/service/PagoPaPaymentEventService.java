package it.pagopa.pn.cucumber.steps.ingestionPagamenti.service;

import it.pagopa.pn.client.b2b.generated.openapi.clients.externalchannels.nodopagopa.model.NoticePaymentRequest;
import it.pagopa.pn.client.b2b.pa.service.IPnKafkaMockClient;
import it.pagopa.pn.cucumber.steps.ingestionPagamenti.context.PaymentEventsScenarioContext;
import it.pagopa.pn.cucumber.steps.ingestionPagamenti.dto.PaymentDateTime;
import it.pagopa.pn.cucumber.steps.ingestionPagamenti.dto.PaymentEventAnomaly;
import it.pagopa.pn.cucumber.steps.ingestionPagamenti.dto.PaymentNotice;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Component;

import java.math.BigDecimal;
import java.time.Instant;

/**
 * Pubblica gli eventi di pagamento tramite il mock del Nodo pagoPA, registrando nel contesto dello scenario il
 * contenuto con cui ritrovarli in DLQ o nei log.
 */
@Component
@RequiredArgsConstructor
public class PagoPaPaymentEventService {

    private final IPnKafkaMockClient nodoPagoPaMockClient;
    private final PaymentEventsScenarioContext context;

    /**
     * Pubblica il pagamento dell'avviso. La data è troncata al secondo, così il confronto con l'eventTimestamp del
     * PAYMENT non dipende dalla precisione con cui SEND la memorizza.
     */
    public void publishPaymentOf(PaymentNotice notice) {
        publishPaymentOf(notice, PaymentDateTime.now(), euros(notice.amount()));
    }

    public void publishPaymentOf(PaymentNotice notice, PaymentDateTime paymentDateTime) {
        publishPaymentOf(notice, paymentDateTime, euros(notice.amount()));
    }

    public void publishPaymentOf(PaymentNotice notice, String amount) {
        publishPaymentOf(notice, PaymentDateTime.now(), amount);
    }

    /**
     * Pubblica il pagamento dell'avviso con il canale indicato; null pubblica l'evento senza canale.
     */
    public void publishPaymentWithChannelOf(PaymentNotice notice, String paymentChannel) {
        PaymentDateTime paymentDateTime = PaymentDateTime.now();
        NoticePaymentRequest request = paymentRequestOf(notice, paymentDateTime, euros(notice.amount()))
                .paymentChannel(paymentChannel);
        publish(notice, request, paymentDateTime);
    }

    private void publishPaymentOf(PaymentNotice notice, PaymentDateTime paymentDateTime, String amount) {
        publish(notice, paymentRequestOf(notice, paymentDateTime, amount), paymentDateTime);
    }

    private void publish(PaymentNotice notice, NoticePaymentRequest request, PaymentDateTime paymentDateTime) {
        nodoPagoPaMockClient.publishPaymentEvent(request);
        context.setPagoPaPaymentDateTime(paymentDateTime.instant());
        context.setPagoPaPaymentChannel(request.getPaymentChannel());
        trackPublishedEvent(notice.noticeCode());
    }

    /**
     * Pubblica un evento con l'anomalia indicata. Il riferimento per ritrovarlo è il numero avviso o, se l'anomalia
     * lo ha rimosso, la data di pagamento.
     */
    public void publishMalformed(PaymentEventAnomaly anomaly) {
        NoticePaymentRequest request = anomaly.applyTo(validRequestOf(PaymentNotice.unknownToSend()));
        nodoPagoPaMockClient.publishPaymentEvent(request);
        String marker = request.getNoticeNumber() != null ? request.getNoticeNumber() : request.getPaymentDateTime();
        context.setMalformedEventMarker(marker);
        trackPublishedEvent(marker);
    }

    private static NoticePaymentRequest validRequestOf(PaymentNotice notice) {
        return paymentRequestOf(notice, PaymentDateTime.nowToTheMicrosecond(), euros(notice.amount()));
    }

    private static NoticePaymentRequest paymentRequestOf(PaymentNotice notice, PaymentDateTime paymentDateTime, String amount) {
        return new NoticePaymentRequest()
                .noticeNumber(notice.noticeCode())
                .creditorTaxId(notice.creditorTaxId())
                .paymentDateTime(paymentDateTime.text())
                .amount(amount);
    }

    // L'importo dell'avviso è in centesimi, l'evento pagoPA lo riporta in euro
    private static String euros(int cents) {
        return BigDecimal.valueOf(cents, 2).toPlainString();
    }

    private void trackPublishedEvent(String marker) {
        context.setLastEventMarker(marker);
        context.setLastEventPublishedAt(Instant.now());
    }
}
