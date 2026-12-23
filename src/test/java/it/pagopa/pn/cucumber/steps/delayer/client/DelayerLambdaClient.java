package it.pagopa.pn.cucumber.steps.delayer.client;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import it.pagopa.pn.cucumber.steps.delayer.model.DelayerCountersExclude;
import it.pagopa.pn.cucumber.steps.delayer.model.DelayerCountersPrint;
import it.pagopa.pn.cucumber.steps.delayer.model.DelayerCountersSumEstimates;
import it.pagopa.pn.cucumber.steps.delayer.model.DelayerDeclaredCapacity;
import it.pagopa.pn.cucumber.steps.delayer.model.DelayerPaperDelivery;
import it.pagopa.pn.cucumber.steps.delayer.model.DelayerPaperDeliverys;
import it.pagopa.pn.cucumber.steps.delayer.model.DelayerPayload;
import it.pagopa.pn.cucumber.steps.delayer.model.DelayerPresigneUrlDownload;
import it.pagopa.pn.cucumber.steps.delayer.model.DelayerPresigneUrlUpload;
import it.pagopa.pn.cucumber.steps.delayer.model.DelayerResidualPapers;
import it.pagopa.pn.cucumber.steps.delayer.model.DelayerSenderLimits;
import it.pagopa.pn.cucumber.steps.delayer.model.DelayerStatusExecution;
import it.pagopa.pn.cucumber.steps.delayer.model.DelayerUsedCapacities;
import it.pagopa.pn.cucumber.steps.delayer.model.DelayerUsedCapacity;
import it.pagopa.pn.cucumber.steps.delayer.model.DelayerUsedSenderLimit;
import it.pagopa.pn.cucumber.steps.delayer.model.FirstStepFunctionResponseWrapper;
import it.pagopa.pn.cucumber.steps.delayer.model.enums.DelayerCounterType;
import it.pagopa.pn.cucumber.steps.delayer.model.enums.DelayerOperation;
import it.pagopa.pn.cucumber.steps.delayer.model.enums.DelayerTable;
import it.pagopa.pn.cucumber.steps.delayer.model.enums.WorkflowSteps;
import it.pagopa.pn.cucumber.utils.LambdaInvoker;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

@Slf4j
@Service
@RequiredArgsConstructor
public class DelayerLambdaClient {
    private final LambdaInvoker lambdaInvoker;
    private final ObjectMapper objectMapper;
    @Value("${pn.delayer.lambda.arn}")
    private String lambdaName;

    public void importData(String filename, String deliveryWeek) {
        importData(
                DelayerTable.DelayerPaperDelivery,
                DelayerTable.PaperDeliveryCounters,
                DelayerTable.PaperDeliverySenderLimit,
                DelayerTable.PaperDeliveryUsedSenderLimit,
                filename,
                deliveryWeek
        );
    }

    public void importDataMock(String filename, String deliveryWeek) {
        importData(
                DelayerTable.DelayerPaperDeliveryMock,
                DelayerTable.PaperDeliveryCountersMock,
                DelayerTable.PaperDeliverySenderLimitMock,
                DelayerTable.PaperDeliveryUsedSenderLimitMock,
                filename,
                deliveryWeek
        );
    }

    private void importData(DelayerTable paperDeliveryTable,
                            DelayerTable countersTable,
                            DelayerTable senderLimitTable,
                            DelayerTable usedSenderLimitTable,
                            String filename,
                            String deliveryWeek) {
        var params = paramsOf(
                paperDeliveryTable,
                countersTable,
                senderLimitTable,
                usedSenderLimitTable,
                mandatory("filename", filename),
                deliveryWeek
        );
        invoke(DelayerOperation.IMPORT_DATA, Void.class, params);
    }

    public void importData(String filename) {
        importData(filename, null);
    }

    public void deleteData(String filename) {
        deleteData(
                DelayerTable.DelayerPaperDelivery,
                DelayerTable.PaperDeliveryDriverUsedCapacities,
                DelayerTable.PaperDeliveryUsedSenderLimit,
                DelayerTable.PaperDeliveryCounters,
                filename
        );
    }

    public void deleteDataMock(String filename) {
        deleteData(
                DelayerTable.DelayerPaperDeliveryMock,
                DelayerTable.PaperDeliveryDriverUsedCapacitiesMock,
                DelayerTable.PaperDeliveryUsedSenderLimitMock,
                DelayerTable.PaperDeliveryCountersMock,
                mandatory("filename", filename)
        );
    }

    private void deleteData(DelayerTable paperDeliveryTable,
                            DelayerTable usedCapacitiesTable,
                            DelayerTable usedSenderLimitTable,
                            DelayerTable countersTable,
                            Object filename) {
        var params = paramsOf(
                paperDeliveryTable,
                usedCapacitiesTable,
                usedSenderLimitTable,
                countersTable,
                filename
        );

        invoke(DelayerOperation.DELETE_DATA, Void.class, params);
    }

    public void deleteData() {
        deleteData(null);
    }

    // DELETE_MOCK_TABLES non accetta parametri: la lambda conosce già le tabelle mock pn-* da eliminare e ricreare
    public void deleteMockTables() {
        invoke(DelayerOperation.DELETE_MOCK_TABLES, Void.class, List.of());
    }

    public List<DelayerUsedCapacity> getUsedCapacity(String unifiedDeliveryDriver,
                                                     String geoKey,
                                                     String deliveryDate) {
        return getUsedCapacity(DelayerTable.PaperDeliveryDriverUsedCapacities, unifiedDeliveryDriver, geoKey, deliveryDate, null);
    }

    public List<DelayerUsedCapacity> getUsedCapacity(String unifiedDeliveryDriver,
                                                     String geoKey,
                                                     String deliveryDate,
                                                     String product) {
        return getUsedCapacity(DelayerTable.PaperDeliveryDriverUsedCapacities, unifiedDeliveryDriver, geoKey, deliveryDate, product);
    }

    /**
     * GET_USED_CAPACITY risponde sempre {@code { items: [...] }} con un item per pool di prodotti.
     * Il parametro opzionale {@code product} restituisce il solo pool che contiene quel prodotto;
     * se non c'è capacità usata la lista è vuota.
     */
    public List<DelayerUsedCapacity> getUsedCapacity(DelayerTable table,
                                                     String unifiedDeliveryDriver,
                                                     String geoKey,
                                                     String deliveryDate,
                                                     String product) {
        var params = paramsOf(
                table,
                mandatory("unifiedDeliveryDriver", unifiedDeliveryDriver),
                mandatory("geokey", geoKey),
                mandatory("deliveryDate", deliveryDate),
                product
        );

        var response = invoke(DelayerOperation.GET_USED_CAPACITY, DelayerUsedCapacities.class, params);

        return Optional.ofNullable(response)
                .map(DelayerUsedCapacities::getItems)
                .orElseGet(List::of);
    }

    public List<DelayerPaperDelivery> getByRequestId(String requestId) {
        var params = paramsOf(
                mandatory("requestId", requestId)
        );
        return invoke(DelayerOperation.GET_BY_REQUEST_ID, new TypeReference<>() {
        }, params);
    }

    public DelayerPayload runAlgorithm(Integer printCapacity, String deliveryWeek) {
        return runAlgorithm(
                DelayerTable.DelayerPaperDelivery,
                DelayerTable.PaperDeliveryDriverCapacities,
                DelayerTable.PaperDeliveryDriverUsedCapacities,
                DelayerTable.PaperDeliverySenderLimit,
                DelayerTable.PaperDeliveryUsedSenderLimit,
                DelayerTable.PaperDeliveryCounters,
                printCapacity,
                deliveryWeek
        );
    }

    public DelayerPayload runAlgorithmMock(Integer printCapacity, String deliveryWeek) {
        return runAlgorithm(
                DelayerTable.DelayerPaperDeliveryMock,
                DelayerTable.PaperDeliveryDriverCapacitiesMock,
                DelayerTable.PaperDeliveryDriverUsedCapacitiesMock,
                DelayerTable.PaperDeliverySenderLimitMock,
                DelayerTable.PaperDeliveryUsedSenderLimitMock,
                DelayerTable.PaperDeliveryCountersMock,
                printCapacity,
                deliveryWeek
        );
    }

    private DelayerPayload runAlgorithm(DelayerTable paperDeliveryTable,
                                        DelayerTable driverCapacitiesTable,
                                        DelayerTable driverUsedCapacitiesTable,
                                        DelayerTable senderLimitTable,
                                        DelayerTable usedSenderLimitTable,
                                        DelayerTable countersTable,
                                        Integer printCapacity,
                                        String deliveryWeek) {
        var params = paramsOf(
                paperDeliveryTable,
                driverCapacitiesTable,
                driverUsedCapacitiesTable,
                senderLimitTable,
                usedSenderLimitTable,
                countersTable,
                mandatory("printCapacity", printCapacity),
                mandatory("deliveryWeek", deliveryWeek)
        );

        return invoke(DelayerOperation.RUN_ALGORITHM, FirstStepFunctionResponseWrapper.class, params).getBody();
    }

    public DelayerPayload delayerToPaperChannel() {
        var params = paramsOf(
                DelayerTable.DelayerPaperDelivery,
                DelayerTable.PaperDeliveryCounters
        );
        return invoke(DelayerOperation.DELAYER_TO_PAPER_CHANNEL, DelayerPayload.class, params);
    }

    public DelayerStatusExecution getStatusExecution(String executionArn) {
        var params = paramsOf(
                mandatory("executionArn", executionArn)
        );
        return invoke(DelayerOperation.GET_STATUS_EXECUTION, DelayerStatusExecution.class, params);
    }

    public DelayerPaperDeliverys getPaperDelivery(String deliveryDate, WorkflowSteps workFlowStep, String lastEvaluatedKey) {
        return getPaperDelivery(DelayerTable.DelayerPaperDelivery, deliveryDate, workFlowStep, lastEvaluatedKey);
    }

    public DelayerPaperDeliverys getPaperDelivery(DelayerTable table, String deliveryDate, WorkflowSteps workFlowStep, String lastEvaluatedKey) {
        var params = paramsOf(
                table,
                mandatory("deliveryDate", deliveryDate),
                mandatory("workFlowStep", workFlowStep),
                lastEvaluatedKey
        );
        return invoke(DelayerOperation.GET_PAPER_DELIVERY, DelayerPaperDeliverys.class, params);
    }

    public DelayerPaperDeliverys getPaperDelivery(String deliveryDate, WorkflowSteps workFlowStep) {
        return getPaperDelivery(deliveryDate, workFlowStep, null);
    }

    public DelayerSenderLimits getSenderLimitByProvinceWithTable(String table, String deliveryDate, String province) {
        var params = mapOf(
                mandatoryEntry("table", table),
                mandatoryEntry("deliveryDate", deliveryDate),
                mandatoryEntry("province", province)
        );
        return invoke(DelayerOperation.GET_SENDER_LIMIT, DelayerSenderLimits.class, params);
    }

    public DelayerSenderLimits getSenderLimitByProvince(String deliveryDate, String province) {
        var params = mapOf(
                mandatoryEntry("deliveryDate", deliveryDate),
                mandatoryEntry("province", province)
        );
        return invoke(DelayerOperation.GET_SENDER_LIMIT, DelayerSenderLimits.class, params);
    }

    public DelayerSenderLimits getSenderLimitByProvince(String deliveryDate, String province, String lastEvaluatedKey) {
        var params = mapOf(
                mandatoryEntry("deliveryDate", deliveryDate),
                mandatoryEntry("province", province),
                entry("lastEvaluatedKey", lastEvaluatedKey)
        );
        return invoke(DelayerOperation.GET_SENDER_LIMIT, DelayerSenderLimits.class, params);
    }

    public DelayerSenderLimits getSenderLimitByPk(String deliveryDate, String pk) {
        var params = mapOf(
                mandatoryEntry("table", DelayerTable.PaperDeliverySenderLimit),
                mandatoryEntry("deliveryDate", deliveryDate),
                mandatoryEntry("pk", pk)
        );
        return invoke(DelayerOperation.GET_SENDER_LIMIT, DelayerSenderLimits.class, params);
    }

    public DelayerUsedSenderLimit getUsedSenderLimitByProvince(String deliveryDate, String province) {
        return getUsedSenderLimitByProvince(DelayerTable.PaperDeliveryUsedSenderLimit, deliveryDate, province);
    }

    public DelayerUsedSenderLimit getUsedSenderLimitByProvince(DelayerTable table, String deliveryDate, String province) {
        var params = mapOf(
                entry("table", table),
                mandatoryEntry("deliveryDate", deliveryDate),
                mandatoryEntry("province", province)
        );
        return invoke(DelayerOperation.GET_USED_SENDER_LIMIT, DelayerUsedSenderLimit.class, params);
    }

    public DelayerUsedSenderLimit getUsedSenderLimitByProvince(String deliveryDate, String province, String lastEvaluatedKey) {
        var params = mapOf(
                entry("table", DelayerTable.PaperDeliveryUsedSenderLimit),
                mandatoryEntry("deliveryDate", deliveryDate),
                mandatoryEntry("province", province),
                entry("lastEvaluatedKey", lastEvaluatedKey)
        );
        return invoke(DelayerOperation.GET_USED_SENDER_LIMIT, DelayerUsedSenderLimit.class, params);
    }

    public DelayerUsedSenderLimit getUsedSenderLimitByPk(String deliveryDate, String pk) {
        var params = mapOf(
                entry("table", DelayerTable.PaperDeliveryUsedSenderLimit),
                mandatoryEntry("deliveryDate", deliveryDate),
                mandatoryEntry("pk", pk)
        );
        return invoke(DelayerOperation.GET_USED_SENDER_LIMIT, DelayerUsedSenderLimit.class, params);
    }

    public DelayerPresigneUrlUpload getPresignedUrlUpload(String filename, String checksumSha256B64) {
        var params = Map.of(
                "fileName", filename,
                "checksumSha256B64", checksumSha256B64,
                "presignedUrlType", "UPLOAD"
        );
        return invoke(DelayerOperation.GET_PRESIGNED_URL, DelayerPresigneUrlUpload.class, params);
    }

    public DelayerPresigneUrlDownload getPresignedUrlDownload(String filename) {
        var params = Map.of(
                "fileName", filename,
                "presignedUrlType", "DOWNLOAD"
        );
        return invoke(DelayerOperation.GET_PRESIGNED_URL, DelayerPresigneUrlDownload.class, params);
    }

    public DelayerDeclaredCapacity getDeclaredCapacity(String province, String deliveryDate) {
        return getDeclaredCapacity(DelayerTable.PaperDeliveryDriverCapacities, province, deliveryDate, null);
    }

    public DelayerDeclaredCapacity getDeclaredCapacity(String province, String deliveryDate, String product) {
        return getDeclaredCapacity(DelayerTable.PaperDeliveryDriverCapacities, province, deliveryDate, product);
    }

    public DelayerDeclaredCapacity getDeclaredCapacity(DelayerTable table, String province, String deliveryDate) {
        return getDeclaredCapacity(table, province, deliveryDate, null);
    }

    /**
     * GET_DECLARED_CAPACITY restituisce un item per pool di prodotti (senza duplicati per i prodotti dello stesso pool),
     * con pk normalizzata e la versione più recente per pool. Il parametro opzionale {@code product}
     * restituisce il solo pool che contiene quel prodotto.
     */
    public DelayerDeclaredCapacity getDeclaredCapacity(DelayerTable table, String province, String deliveryDate, String product) {
        var params = paramsOf(
                table,
                mandatory("province", province),
                mandatory("deliveryDate", deliveryDate),
                product
        );
        return invoke(DelayerOperation.GET_DECLARED_CAPACITY, DelayerDeclaredCapacity.class, params);
    }

    public void insertMockCapacities(String filename) {
        var params = paramsOf(
                DelayerTable.PaperDeliveryDriverCapacitiesMock,
                mandatory("filename", filename)
        );
        invoke(DelayerOperation.INSERT_MOCK_CAPACITIES, Void.class, params);
    }

    private <T> T getCounters(DelayerCounterType counterType,
                              String deliveryDate,
                              Map<String, String> parameters,
                              Class<T> responseType,
                              boolean fromMock) {

        var params = mapOf(
                entry("table", fromMock ? DelayerTable.PaperDeliveryCountersMock : DelayerTable.PaperDeliveryCounters),
                mandatoryEntry("counterType", counterType),
                mandatoryEntry("deliveryDate", deliveryDate),
                entryMap(parameters)
        );

        return invoke(DelayerOperation.GET_COUNTERS, responseType, params);
    }

    public DelayerCountersPrint getCountersPrint(String deliveryDate) {
        return getCountersPrint(deliveryDate, false);
    }

    public DelayerCountersPrint getCountersPrint(String deliveryDate, boolean fromMock) {
        return getCounters(
                DelayerCounterType.PRINT,
                deliveryDate,
                null,
                DelayerCountersPrint.class,
                fromMock
        );
    }

    public DelayerCountersSumEstimates getCountersSumEstimates(String deliveryDate, String province,
                                                               String productType) {
        return getCountersSumEstimates(deliveryDate, province, productType, null, false);
    }

    public DelayerCountersSumEstimates getCountersSumEstimates(String deliveryDate, String province,
                                                               String productType,
                                                               boolean fromMock) {
        return getCountersSumEstimates(deliveryDate, province, productType, null, fromMock);
    }

    public DelayerCountersSumEstimates getCountersSumEstimates(String deliveryDate, String province,
                                                               String productType,
                                                               String lastEvaluatedKey,
                                                               boolean fromMock) {
        var params = mapOf(
                entry("province", province),
                entry("productType", productType),
                entry("lastEvaluatedKey", lastEvaluatedKey)
        );

        return getCounters(
                DelayerCounterType.SUM_ESTIMATES,
                deliveryDate,
                params,
                DelayerCountersSumEstimates.class,
                fromMock
        );
    }

    public DelayerCountersExclude getCountersExclude(String deliveryDate, String province,
                                                     String productType) {
        return getCountersExclude(deliveryDate, province, productType, null);
    }

    public DelayerCountersExclude getCountersExclude(String deliveryDate, String province,
                                                     String productType,
                                                     String lastEvaluatedKey) {
        var params = mapOf(
                entry("province", province),
                entry("productType", productType),
                entry("lastEvaluatedKey", lastEvaluatedKey)
        );

        return getCounters(
                DelayerCounterType.EXCLUDE,
                deliveryDate,
                params,
                DelayerCountersExclude.class,
                false
        );
    }

    public DelayerResidualPapers getResidualPapers(String deliveryDate, String executionDate) {
        var params = paramsOf(
                DelayerTable.DelayerPaperDeliveryJsonView,
                mandatory("deliveryDate", deliveryDate),
                executionDate
        );
        return invoke(DelayerOperation.GET_RESIDUAL_PAPERS, DelayerResidualPapers.class, params);
    }

    public DelayerResidualPapers getResidualPapers(String deliveryDate) {
        return getResidualPapers(deliveryDate, null);
    }

    public void insertMockSenderLimits(String filename) {
        var params = paramsOf(
                mandatory("parameters", filename)
        );
        invoke(DelayerOperation.INSERT_MOCK_SENDER_LIMITS, Void.class, params);
    }

    private <T> T invoke(DelayerOperation operationType, TypeReference<T> responseType, Object parameters) {
        try {
            String payload = objectMapper.writeValueAsString(
                    Map.of("operationType", operationType, "parameters", parameters)
            );
            return lambdaInvoker.invokeMyLambda(lambdaName, payload, responseType);
        } catch (Exception e) {
            throw new RuntimeException("Failed to invoke lambda operation " + operationType, e);
        }
    }

    private <T> T invoke(DelayerOperation operationType, Class<T> responseType, Object parameters) {
        try {
            String payload = objectMapper.writeValueAsString(Map.of("operationType", operationType, "parameters", parameters));
            return lambdaInvoker.invokeMyLambda(lambdaName, payload, responseType);
        } catch (Exception e) {
            throw new RuntimeException("Failed to build JSON payload", e);
        }
    }

    private static final String MAP_ENTRY_KEY = "__MAP__";

    private List<String> paramsOf(Object... values) {
        return Arrays.stream(values)
                .filter(value -> !isBlank(value))
                .map(Object::toString)
                .toList();
    }

    private Object mandatory(String name, Object value) {
        if (isBlank(value)) {
            log.warn("Parametro mancante: {}, stai testando un edge case", name);
        }
        return value;
    }

    private boolean isBlank(Object value) {
        return value == null || value.toString().isBlank();
    }

    private Map<String, String> mapOf(ParamEntry... entries) {
        Map<String, String> result = new HashMap<>();

        for (ParamEntry e : entries) {
            if (MAP_ENTRY_KEY.equals(e.key()) && e.value() instanceof Map<?, ?> m) {
                m.forEach((k, v) -> {
                    if (!isBlank(v)) {
                        result.put(k.toString(), v.toString());
                    }
                });
            } else if (!isBlank(e.value())) {
                result.put(e.key(), e.value().toString());
            }
        }

        return result;
    }

    private ParamEntry entry(Object key, Object value) {
        return new ParamEntry(key.toString(), value);
    }

    private ParamEntry mandatoryEntry(Object key, Object value) {
        mandatory(key.toString(), value);
        return entry(key, value);
    }

    private ParamEntry entryMap(Map<String, String> map) {
        return new ParamEntry(MAP_ENTRY_KEY, map);
    }

    private record ParamEntry(String key, Object value) {
    }

}
