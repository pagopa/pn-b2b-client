package it.pagopa.pn.cucumber.steps.esitiNationalRegistry.service;


import it.pagopa.common.polling.PollingConfig;
import it.pagopa.pn.client.b2b.pa.domain.DynamoTableName;
import it.pagopa.pn.client.b2b.pa.service.DynamoDbService;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import software.amazon.awssdk.services.dynamodb.model.AttributeValue;

import java.util.List;
import java.util.Map;
import java.util.function.Consumer;
import java.util.function.Supplier;

import static org.assertj.core.api.Assertions.assertThat;

import it.pagopa.common.polling.Poller;
import software.amazon.awssdk.services.dynamodb.model.QueryResponse;

@Service
@RequiredArgsConstructor
public class NationalRegistryBatchService {

    private static final String NO_BATCH_ID = "NO_BATCH_ID";

    private final DynamoDbService dynamoDbService;

    public Map<String, AttributeValue> waitBatch(Supplier<List<Map<String, AttributeValue>>> requestSupplier, Consumer<List<Map<String, AttributeValue>>> requestAssertions, PollingConfig pollingConfig) {

        List<Map<String, AttributeValue>> requests = Poller.pollUntil(requestSupplier, requestAssertions, pollingConfig);
        String batchId = requests.get(0).get("batchId").s();

        return Poller.pollUntil(() -> retrieveNationalRegistryBatchesByBatchId(batchId), (Consumer<List<Map<String, AttributeValue>>>) batches -> assertThat(batches).as("Nessun batch trovato per batchId=%s", batchId).hasSize(1), pollingConfig).get(0);
    }

    public boolean hasBatchId(Map<String, AttributeValue> item) {
        return item.containsKey("batchId") && item.get("batchId").s() != null && !item.get("batchId").s().isEmpty() && !NO_BATCH_ID.equals(item.get("batchId").s());
    }

    private List<Map<String, AttributeValue>> retrieveNationalRegistryBatchesByBatchId(String batchId) {

        Map<String, AttributeValue> attributes = Map.of(":v_batchId", AttributeValue.builder().s(batchId).build());
        QueryResponse response = dynamoDbService.call(DynamoTableName.NATIONAL_REGISTRIES_BATCHES, attributes);

        return response.items();
    }
}
