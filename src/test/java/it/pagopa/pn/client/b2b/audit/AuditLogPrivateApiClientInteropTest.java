package it.pagopa.pn.client.b2b.audit;

import it.pagopa.pn.client.b2b.pa.service.utils.InteropTokenInjector;
import it.pagopa.pn.client.b2b.pa.service.utils.InteropTokenSingleton;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.MediaType;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestTemplate;

import java.time.OffsetDateTime;

import static org.hamcrest.Matchers.startsWith;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.header;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.headerDoesNotExist;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;

/**
 * Regression on the audit log private client: the Interop token on delivery-push follows the refresh of
 * {@link InteropTokenSingleton} (the client is a singleton, it used to keep the first token forever).
 */
class AuditLogPrivateApiClientInteropTest {

    private static final String DELIVERY_URL = "http://delivery";
    private static final String DELIVERY_PUSH_URL = "http://delivery-push";
    private static final String AUTHORIZATION = "Authorization";

    private InteropTokenSingleton singleton;
    private RestTemplate restTemplate;
    private MockRestServiceServer server;

    @BeforeEach
    void setUp() {
        singleton = mock(InteropTokenSingleton.class);
        restTemplate = new RestTemplate();
        server = MockRestServiceServer.bindTo(restTemplate).build();
    }

    private AuditLogPrivateApiClient client(String interopEnabled) {
        return new AuditLogPrivateApiClient(restTemplate, new InteropTokenInjector(singleton, interopEnabled),
                DELIVERY_URL, DELIVERY_PUSH_URL, "key-1");
    }

    @Test
    void deliveryPushCallsFollowTheRefreshedToken() {
        when(singleton.getTokenInterop()).thenReturn("token-1", "token-1", "token-2");
        AuditLogPrivateApiClient client = client("true");

        // MockRestServiceServer requires all the expectations before the first request
        server.expect(requestTo(startsWith(DELIVERY_PUSH_URL)))
                .andExpect(header(AUTHORIZATION, "Bearer token-1"))
                .andExpect(header("x-api-key", "key-1"))
                .andRespond(withSuccess("[]", MediaType.APPLICATION_JSON));
        server.expect(requestTo(startsWith(DELIVERY_PUSH_URL)))
                .andExpect(header(AUTHORIZATION, "Bearer token-2"))
                .andRespond(withSuccess("[]", MediaType.APPLICATION_JSON));

        client.getNotificationLegalFactsPrivate("PF-1", "IUN", null, null, null);
        client.getNotificationLegalFactsPrivate("PF-1", "IUN", null, null, null);

        server.verify();
    }

    @Test
    void deliveryCallsNeverCarryTheInteropToken() {
        when(singleton.getTokenInterop()).thenReturn("token-1");
        AuditLogPrivateApiClient client = client("true");
        server.expect(requestTo(startsWith(DELIVERY_URL + "/")))
                .andExpect(headerDoesNotExist(AUTHORIZATION))
                .andRespond(withSuccess("{}", MediaType.APPLICATION_JSON));

        client.searchNotificationsPrivate(OffsetDateTime.now().minusDays(1), OffsetDateTime.now(), "sender", 1, null, null, null);

        server.verify();
    }

    @Test
    void withoutInteropDeliveryPushCallsCarryNoAuthorization() {
        AuditLogPrivateApiClient client = client("false");
        server.expect(requestTo(startsWith(DELIVERY_PUSH_URL)))
                .andExpect(headerDoesNotExist(AUTHORIZATION))
                .andRespond(withSuccess("[]", MediaType.APPLICATION_JSON));

        client.getNotificationLegalFactsPrivate("PF-1", "IUN", null, null, null);

        server.verify();
    }
}
