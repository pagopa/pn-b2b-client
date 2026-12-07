package it.pagopa.pn.cucumber.steps.esitiNationalRegistry.service;

import it.pagopa.pn.client.b2b.pa.domain.DynamoTableName;
import it.pagopa.pn.client.b2b.pa.service.DynamoDbService;
import it.pagopa.pn.cucumber.steps.nationalRegistry.INIPECGestionePuntualeEsitiSteps;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import software.amazon.awssdk.services.dynamodb.model.AttributeValue;

import java.util.List;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;


@Service
@RequiredArgsConstructor
public class NationalRegistryRequestService {

    private final DynamoDbService dynamoDbService;

    public List<Map<String, AttributeValue>> retrieveRequests(String correlationId, INIPECGestionePuntualeEsitiSteps.Eservice eservice) {

        return retrieveByCorrelationId(correlationId).stream().filter(item -> item.containsKey("registry")).filter(item -> eservice.name().equals(item.get("registry").s())).toList();
    }

    public Map<String, AttributeValue> assertSingleRequest(List<Map<String, AttributeValue>> items, INIPECGestionePuntualeEsitiSteps.Eservice eservice, String correlationId, String cf) {

        assertThat(items).as("Attesa una sola request %s per correlationId=%s", eservice, correlationId).hasSize(1);
        Map<String, AttributeValue> request = items.get(0);
        assertThat(request.get("taxId").s()).as("CF atteso").isEqualTo(cf);
        assertThat(request.get("registry").s()).as("Registro atteso").isEqualTo(eservice.name());

        return request;
    }

    private List<Map<String, AttributeValue>> retrieveByCorrelationId(String correlationId) {

        Map<String, AttributeValue> attributes = Map.of(":v_correlationId", AttributeValue.builder().s(correlationId).build());

        return dynamoDbService.call(DynamoTableName.NATIONAL_REGISTRIES_REQUESTS, attributes).items();
    }

    public Map<String, AttributeValue> getSingleRequest(String correlationId, INIPECGestionePuntualeEsitiSteps.Eservice eservice, String cf) {

        List<Map<String, AttributeValue>> items = retrieveRequests(correlationId, eservice);

        return assertSingleRequest(items, eservice, correlationId, cf);
    }
}
