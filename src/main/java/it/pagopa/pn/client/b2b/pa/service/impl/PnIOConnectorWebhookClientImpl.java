package it.pagopa.pn.client.b2b.pa.service.impl;

import it.pagopa.pn.client.b2b.generated.openapi.clients.io.connector.external.webhook.ApiClient;
import it.pagopa.pn.client.b2b.generated.openapi.clients.io.connector.external.webhook.api.IoWebhookApi;
import it.pagopa.pn.client.b2b.pa.service.IPnIOConnectorWebhookClient;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.beans.factory.config.ConfigurableBeanFactory;
import org.springframework.context.annotation.Scope;
import org.springframework.http.HttpRequest;
import org.springframework.http.ResponseEntity;
import org.springframework.http.client.ClientHttpRequestExecution;
import org.springframework.http.client.ClientHttpRequestInterceptor;
import org.springframework.http.client.ClientHttpResponse;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClientException;
import org.springframework.web.client.RestTemplate;

import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Base64;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * Client del webhook pubblico di pn-io-connector. La firma va calcolata sui byte del body gia' serializzato, quindi
 * non viene passata come parametro di header: la calcola un interceptor registrato su un RestTemplate dedicato
 * (non su quello condiviso, che altrimenti firmerebbe ogni chiamata).
 */
@Slf4j
@Component
@Scope(value = ConfigurableBeanFactory.SCOPE_PROTOTYPE)
public class PnIOConnectorWebhookClientImpl implements IPnIOConnectorWebhookClient {

    private final IoWebhookApi ioWebhookApi;

    // TODO-DEV: base-url = solo https://<ApiDnsName> del webhook pubblico (il path /io-connector/... e' nel client).
    // Il segreto whsec_ non va mai in chiaro nel repo: arriva da variabile/system property della pipeline.
    public PnIOConnectorWebhookClientImpl(RestTemplate restTemplate,
                                          @Value("${pn.IOConnector.webhook.base-url:}") String basePath,
                                          @Value("${pn.IOConnector.webhook.secret:}") String secret) {
        ApiClient apiClient = new ApiClient(withSignature(restTemplate, secret));
        apiClient.setBasePath(basePath);
        this.ioWebhookApi = new IoWebhookApi(apiClient);
    }

    @Override
    public void receiveIoWebhookEvents(String serviceId, List<Map<String, Object>> requestBody) throws RestClientException {
        log.info("Invio di {} eventi al webhook di io-connector per serviceId {}", requestBody.size(), serviceId);
        // Gli header webhook-* li imposta l'interceptor di firma sul body serializzato.
        ioWebhookApi.receiveIoWebhookEvents(serviceId, requestBody, null, null, null);
    }

    @Override
    public ResponseEntity<Void> receiveIoWebhookEventsWithHttpInfo(String serviceId, List<Map<String, Object>> requestBody) throws RestClientException {
        log.info("Invio di {} eventi al webhook di io-connector per serviceId {}", requestBody.size(), serviceId);
        return ioWebhookApi.receiveIoWebhookEventsWithHttpInfo(serviceId, requestBody, null, null, null);
    }

    /** Copia del RestTemplate condiviso (request factory, converter, error handler, interceptor) con in coda la firma. */
    private static RestTemplate withSignature(RestTemplate sharedRestTemplate, String secret) {
        RestTemplate webhookRestTemplate = new RestTemplate(sharedRestTemplate.getRequestFactory());
        webhookRestTemplate.setMessageConverters(sharedRestTemplate.getMessageConverters());
        webhookRestTemplate.setErrorHandler(sharedRestTemplate.getErrorHandler());
        List<ClientHttpRequestInterceptor> interceptors = new ArrayList<>(sharedRestTemplate.getInterceptors());
        interceptors.add(new StandardWebhookSignatureInterceptor(secret));
        webhookRestTemplate.setInterceptors(interceptors);
        return webhookRestTemplate;
    }

    /**
     * Firma Standard Webhooks, come verificata da IoWebhookSignatureVerifier di pn-io-connector:
     * webhook-signature = "v1," + base64(HMAC-SHA256(base64decode(secret senza "whsec_"), "{id}.{ts}." + body)).
     */
    static final class StandardWebhookSignatureInterceptor implements ClientHttpRequestInterceptor {

        private static final String SECRET_PREFIX = "whsec_";
        private static final String HMAC_SHA256 = "HmacSHA256";

        private final String secret;

        StandardWebhookSignatureInterceptor(String secret) {
            this.secret = secret;
        }

        @Override
        public ClientHttpResponse intercept(HttpRequest request, byte[] body, ClientHttpRequestExecution execution) throws IOException {
            if (secret == null || !secret.startsWith(SECRET_PREFIX)) {
                throw new IllegalStateException("Segreto del webhook io-connector non configurato (pn.IOConnector.webhook.secret)");
            }
            String webhookId = "msg_" + UUID.randomUUID();
            String timestamp = String.valueOf(Instant.now().getEpochSecond());
            request.getHeaders().set("webhook-id", webhookId);
            request.getHeaders().set("webhook-timestamp", timestamp);
            request.getHeaders().set("webhook-signature", "v1," + sign(webhookId, timestamp, body));
            return execution.execute(request, body);
        }

        private String sign(String webhookId, String timestamp, byte[] body) {
            byte[] prefix = (webhookId + "." + timestamp + ".").getBytes(StandardCharsets.UTF_8);
            byte[] signedContent = new byte[prefix.length + body.length];
            System.arraycopy(prefix, 0, signedContent, 0, prefix.length);
            System.arraycopy(body, 0, signedContent, prefix.length, body.length);
            try {
                Mac mac = Mac.getInstance(HMAC_SHA256);
                mac.init(new SecretKeySpec(Base64.getDecoder().decode(secret.substring(SECRET_PREFIX.length())), HMAC_SHA256));
                return Base64.getEncoder().encodeToString(mac.doFinal(signedContent));
            } catch (GeneralSecurityException | IllegalArgumentException e) {
                throw new IllegalStateException("Firma del webhook io-connector non riuscita", e);
            }
        }
    }
}
