package it.pagopa.pn.client.b2b.pa.service;

import org.springframework.http.ResponseEntity;
import org.springframework.web.client.RestClientException;

import java.util.List;
import java.util.Map;

/**
 * Client del webhook pubblico di pn-io-connector (POST /io-connector/webhook/{serviceId}): invia eventi di cambio
 * stato firmati come farebbe IO (Standard Webhooks, HMAC-SHA256). La firma e' calcolata dall'implementazione.
 */
public interface IPnIOConnectorWebhookClient {

    void receiveIoWebhookEvents(String serviceId, List<Map<String, Object>> requestBody) throws RestClientException;

    ResponseEntity<Void> receiveIoWebhookEventsWithHttpInfo(String serviceId, List<Map<String, Object>> requestBody) throws RestClientException;
}
