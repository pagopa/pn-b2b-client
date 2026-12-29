package it.pagopa.pn.cucumber.steps.delayer.service;

import it.pagopa.pn.cucumber.steps.censimentoStimeMittenti.interfaces.SenderLimitCondition;
import it.pagopa.pn.cucumber.steps.delayer.client.DelayerLambdaClient;
import it.pagopa.pn.cucumber.steps.delayer.client.PortfatControlLambdaClient;
import it.pagopa.pn.cucumber.steps.delayer.client.PortfatLambdaClient;
import it.pagopa.pn.cucumber.steps.delayer.loader.DelayerCsvLoader;
import it.pagopa.pn.cucumber.steps.delayer.model.*;
import it.pagopa.pn.cucumber.steps.delayer.model.enums.WorkflowSteps;
import it.pagopa.pn.cucumber.steps.delayer.utils.DelayerPoolUtils;
import it.pagopa.pn.cucumber.steps.delayer.utils.SenderOrderCheckResponse;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.assertj.core.api.Assertions;
import org.springframework.stereotype.Service;

import java.time.Instant;
import java.time.LocalDate;
import java.util.*;
import java.util.concurrent.TimeUnit;
import java.util.stream.Stream;

import static java.lang.Thread.sleep;

@Service
@RequiredArgsConstructor
@Slf4j
public class DelayerSevice {
    public static final int POLLING_MAX_MINUTES = 90;
    public static final String[] CSV_FILES = new String[]{"tcRankingMerged.csv", "tcSenderUnknow.csv", "tcSplitSender.csv", "tcZeroDriver.csv", "tcProvCapNonCensite.csv",
            "spedizioni_3000.csv", "tcWeeklyPrintCapacity.csv", "tcSenderUnknow_5010.csv", "notificationCancelled.csv", "tcSenderPriority.csv", "tcSenderPriorityFrozenW1.csv", "tcSenderPriorityFrozenW2.csv",
            "tcResiduoBuonoRitardo.csv", "tcSenderPriorityDelayedNuova.csv", "tcSenderPriorityDelayedElaborata.csv", "tcSpedizioniRitardate.csv",
            "tcPoolIbrido890.csv", "tcPoolIbridoARRS.csv", "tcPoolEsclusivo.csv", "tcPoolCapSaturo.csv", "tcPoolTuttiZero.csv",
            "tcPool890Zero.csv", "tcPoolSoloAR.csv", "tcPoolCondiviso.csv", "tcPoolProdottoNonCoperto.csv", "tcPoolSenderLimit.csv"};

    private final DelayerLambdaClient lambdaClient;
    private final PortfatLambdaClient portfatLambdaClient;
    private final DelayerCsvLoader csvLoader;
    private final PortfatControlLambdaClient portfatControlLambdaClient;

    public SenderOrderCheckResponse executeSenderOrderCheck(String currentMonth) {
        return portfatControlLambdaClient.executeSenderOrderCheck(currentMonth);
    }

    public SenderOrderCheckResponse executeSenderOrderCheck() {
        return portfatControlLambdaClient.executeSenderOrderCheck();
    }

    public DelayerCountersPrintItem getPrintCapacityCounter(String deliveryDate) {
        try {

            var counters = lambdaClient.getCountersPrint(deliveryDate);
            return counters.getItems().get(0);

        } catch (Exception e) {
            throw new RuntimeException(
                    "Errore durante GET_PRINT_CAPACITY_COUNTER per deliveryDate %s"
                            .formatted(deliveryDate),
                    e
            );
        }
    }

    public DelayerCountersSumEstimatesItem getCountersSumEstimates(String deliveryDate, String province, String product) {
        return callGetCountersSumEstimates(deliveryDate, province, product, false);
    }

    public DelayerCountersSumEstimatesItem getCountersSumEstimates(String deliveryDate, String province, String product, boolean fromMock) {
        return callGetCountersSumEstimates(deliveryDate, province, product, fromMock);
    }

    private DelayerCountersSumEstimatesItem callGetCountersSumEstimates(String deliveryDate, String province, String product, boolean fromMock) {
        try {
            return lambdaClient.getCountersSumEstimates(deliveryDate, province, product, fromMock)
                    .getItems()
                    .stream()
                    .filter(item -> item.getSk().equals(String.format("SUM_ESTIMATES~%s~%s", product, province)))
                    .findFirst()
                    .orElseThrow(() -> new RuntimeException(
                            "Nessun item trovato per deliveryDate %s con province=%s e product=%s"
                                    .formatted(deliveryDate, province, product)
                    ));
        } catch (Exception e) {
            throw new RuntimeException(
                    "Errore durante GET_COUNTERS_SUM_ESTIMATES per deliveryDate %s, province %s e product %s"
                            .formatted(deliveryDate, province, product),
                    e
            );
        }
    }

    public Integer getPaperDeliveryItemsSize(String deliveryDate, WorkflowSteps workFlowStep) {
        return lambdaClient.getPaperDelivery(deliveryDate, workFlowStep).getItems().size();
    }

    public Integer getUsedCapacity(String unifiedDeliveryDriver, String geoKey, String deliveryDate) {
        return getUsedCapacity(unifiedDeliveryDriver, geoKey, deliveryDate, null);
    }

    /**
     * Capacità usata del pool che contiene {@code product}; senza prodotto vale per il recapitista con pool unico
     * (modalità condivisa, AS-IS). Restituisce -1 se non esiste capacità usata.
     */
    public Integer getUsedCapacity(String unifiedDeliveryDriver, String geoKey, String deliveryDate, String product) {
        return getSinglePool(unifiedDeliveryDriver, geoKey, deliveryDate, product)
                .map(DelayerUsedCapacity::getUsedCapacity)
                .orElse(-1);
    }

    public List<DelayerUsedCapacity> getUsedCapacityPools(String unifiedDeliveryDriver, String geoKey, String deliveryDate) {
        return lambdaClient.getUsedCapacity(unifiedDeliveryDriver, geoKey, deliveryDate);
    }

    public Optional<DelayerUsedCapacity> getUsedCapacityByPool(String unifiedDeliveryDriver, String geoKey, String deliveryDate, String product) {
        return getSinglePool(unifiedDeliveryDriver, geoKey, deliveryDate, product);
    }

    // Senza prodotto il recapitista deve avere un solo pool: più item indicano che la chiamata va fatta per prodotto
    private Optional<DelayerUsedCapacity> getSinglePool(String unifiedDeliveryDriver, String geoKey, String deliveryDate, String product) {
        var items = lambdaClient.getUsedCapacity(unifiedDeliveryDriver, geoKey, deliveryDate, product);
        if (items.size() > 1) {
            throw new IllegalStateException(
                    "GET_USED_CAPACITY per %s~%s (prodotto=%s) ha restituito %d pool: specificare il prodotto"
                            .formatted(unifiedDeliveryDriver, geoKey, product, items.size()));
        }
        return items.stream().findFirst();
    }

    public Integer getCountersPrintSize(String deliveryDate) {
        return lambdaClient.getCountersPrint(deliveryDate).getItems().size();
    }

    public Integer getUsedSenderLimitSize(String deliveryDate, String pk) {
        return lambdaClient.getUsedSenderLimitByPk(deliveryDate, pk).getItems().size();
    }

    public Integer getUsedSenderLimit(String deliveryDate, String pk) {
        return lambdaClient.getUsedSenderLimitByPk(deliveryDate, pk).getItems().get(0).getSenderLimit();
    }

    public Stream<DelayerPaperDelivery> getResidualPapers(String deliveryDate) {
        var residualPapersRes = lambdaClient.getResidualPapers(deliveryDate, LocalDate.now().toString());
        return csvLoader.downloadResidualPapers(residualPapersRes.getDownloadUrl());
    }

    public void deleteDataAll() {
        Arrays.stream(CSV_FILES).forEach(csv -> {
            try {
                lambdaClient.deleteData(csv);
            } catch (Exception e) {
                if (e.getMessage().contains("The specified key does not exist")) {
                    log.warn("[DELETE_DATA] Key non trovata: {}", csv);
                    return;
                }
                throw new RuntimeException(e);
            }

        });
    }

    public int getAvailableCapacity(String entityId, String deliveryDate) {
        return getAvailableCapacity(entityId, deliveryDate, null);
    }

    public int getAvailableCapacity(String entityId, String deliveryDate, String product) {
        var driver = entityId.split("~")[0];
        var province = entityId.split("~")[1];
        return getAvailableCapacity(driver, province, deliveryDate, product);
    }

    public int getAvailableCapacity(String driver, String province, String deliveryDate) {
        return getAvailableCapacity(driver, province, deliveryDate, null);
    }

    public int getAvailableCapacity(String driver, String province, String deliveryDate, String product) {
        //TODO da correggere perché sembra questo il punto del vecchio test che adesso non funziona
        var usedCapacity = getSinglePool(driver, province, deliveryDate, product);

        int declared = usedCapacity
                .map(DelayerUsedCapacity::getDeclaredCapacity)
                .orElse(-1);

        int used = usedCapacity
                .map(DelayerUsedCapacity::getUsedCapacity)
                .orElse(-1);

        if (declared == -1 && used == -1) {
            return -1;
        }

        return declared - used;
    }

    public void importData(String csvName, String deliveryWeek) {
        lambdaClient.importData(csvName, deliveryWeek);
    }

    public String runBatchWorkflowStateMachine(Integer printCapacity, String currentMonday) {
        return lambdaClient.runAlgorithm(printCapacity, currentMonday).getExecutionArn();
    }

    public void waitUntilStepFunctionEnd(DelayerContext context) throws InterruptedException {
        if (context.currentExecutionArn == null) return;

        final String arn = context.currentExecutionArn;

        final long startTime = System.currentTimeMillis();
        final long maxWaitMillis = TimeUnit.MINUTES.toMillis(POLLING_MAX_MINUTES);
        final long pollingIntervalMillis = TimeUnit.MINUTES.toMillis(1);

        log.info("Inizio polling Step Function: {}", arn);

        while (true) {

            DelayerStatusExecution status;

            try {
                status = lambdaClient.getStatusExecution(arn);
            } catch (Exception e) {
                log.error(e.getCause().toString());
                if (System.currentTimeMillis() - startTime > TimeUnit.MINUTES.toMillis(5))
                    throw new RuntimeException("Timeout durante il recupero dello stato della Step Function: " + arn, e);

                sleep(pollingIntervalMillis);
                continue;
            }

            String state = status.getStatus();
            log.info("Stato StepFunction {} → {}", arn, state);

            // Stato non ricevuto
            if (state == null) {
                log.warn("Stato null dalla Step Function {}, riprovo...", arn);
                sleep(pollingIntervalMillis);
                continue;
            }

            switch (state) {
                case "RUNNING":
                    // continua polling
                    break;

                case "SUCCEEDED":
                    log.info("Step Function {} completata con successo.", arn);
                    return;

                case "FAILED":
                case "TIMED_OUT":
                case "ABORTED":
                    log.error("Step Function {} terminata con errore: {} - cause: {}",
                            arn, status.getError(), status.getCause());
                    throw new RuntimeException(
                            "Step Function TERMINATED WITH ERROR: state=" + state +
                                    ", error=" + status.getError() +
                                    ", cause=" + status.getCause()
                    );

                default:
                    log.warn("Stato Step Function {} sconosciuto: {}", arn, state);
                    break;
            }

            // Controllo timeout
            if (System.currentTimeMillis() - startTime > maxWaitMillis) {
                throw new RuntimeException("Timeout: Step Function non è terminata entro 10 minuti: " + arn);
            }

            // Prossimo polling
            sleep(pollingIntervalMillis);
        }
    }

    public List<DelayerPaperDelivery> findByWorkflowStep(Set<String> requestIds, String workflowStep, String deliveryDate, int maxMinutes) throws Exception {
        Set<DelayerPaperDelivery> found = new LinkedHashSet<>();
        Set<String> pending = new HashSet<>(requestIds);

        final int retryFrequency = 3000; // ms
        final int pollingFrequency = 200;     // ms per richiesta
        final long totalMinPollingTimeMillis = maxMinutes * 60L * 1000L;

        long startTime = System.currentTimeMillis();
        int attempt = 0;

        do {
            attempt++;

            long elapsedMillis = System.currentTimeMillis() - startTime;
            long remainingMillis = Math.max(0, totalMinPollingTimeMillis - elapsedMillis);
            long elapsedSeconds = elapsedMillis / 1000;
            long remainingSeconds = remainingMillis / 1000;

            log.info("Tentativo {} - RequestId rimanenti: {} | Workflow step: {} | Tempo trascorso: {}s | Tempo rimanente: {}s",
                    attempt, pending.size(), workflowStep, elapsedSeconds, remainingSeconds);

            Iterator<String> iterator = pending.iterator();
            while (iterator.hasNext()) {
                String requestId = iterator.next();
                var results = pollByRequestId(requestId, 1, pollingFrequency);
                if (requestId.contains("_11") || requestId.contains("_12") || requestId.contains("_13")) {
                    log.info("DEBUG requestId={}", requestId);
                    results.forEach(r ->
                            log.warn("DEBUG requestId={} pk={} deliveryDate={} driver={} province={} product={} priority={}",
                                    requestId,
                                    r.getPk(),
                                    r.getDeliveryDate(),
                                    r.getUnifiedDeliveryDriver(),
                                    r.getProvince(),
                                    r.getProductType(),
                                    r.getPriority()
                            )
                    );
                }

                Optional<DelayerPaperDelivery> match = results.stream()
                        .filter(r -> r.getPk().contains(workflowStep) && r.getPk().contains(deliveryDate))
                        .findFirst();

                match.ifPresent(delivery -> {
                    found.add(delivery);
                    iterator.remove();
                });
            }

            if (!pending.isEmpty()) {
                sleep(retryFrequency);
            }

        } while (!pending.isEmpty() && (System.currentTimeMillis() - startTime < totalMinPollingTimeMillis));

        long elapsedMillis = System.currentTimeMillis() - startTime;
        long elapsedSeconds = elapsedMillis / 1000;

        String reason;
        if (pending.isEmpty()) {
            reason = "Tutte le notifiche trovate correttamente";
        } else if (elapsedMillis >= totalMinPollingTimeMillis) {
            reason = "Timeout raggiunto dopo almeno %d minuti".formatted(maxMinutes);
        } else {
            reason = "Uscita anticipata imprevista (possibile errore nel loop)";
        }

        if (found.size() != requestIds.size()) {
            log.warn("""
                    Trovate %d notifiche su %d attese per step '%s'
                    Tempo totale di polling: %d secondi
                    Motivo dell'uscita: %s
                    """.formatted(found.size(), requestIds.size(), workflowStep, elapsedSeconds, reason));
        } else {
            log.info("""
                    Tutte le %d notifiche trovate correttamente per step '%s'
                    Tempo di polling: %d secondi
                    """.formatted(found.size(), workflowStep, elapsedSeconds));
        }

        return new ArrayList<>(found);
    }

    public List<DelayerPaperDelivery> pollByRequestId(String requestId, int maxAttempts, int sleepMillis) throws Exception {
        for (int attempt = 1; attempt <= maxAttempts; attempt++) {
            var request = lambdaClient.getByRequestId(requestId);
            if (!request.isEmpty()) {
                return request;
            }
            sleep(sleepMillis);
        }

        log.debug("Polling esaurito per requestId {}", requestId);
        return Collections.emptyList();
    }

    public DelayerPayload runDelayerToPaperChannel() {
        return lambdaClient.delayerToPaperChannel();
    }

    private Instant extractRightmostTimestamp(String sk) {
        if (sk == null || sk.isBlank()) {
            return null;
        }

        String[] parts = sk.split("~");
        for (int i = parts.length - 1; i >= 0; i--) {
            try {
                return Instant.parse(parts[i]);
            } catch (Exception ignored) {
                // non è un timestamp, continuo a sinistra
            }
        }

        return null;
    }


    private int extractLatestNumberOfShipments(List<? extends DelayerCountersSumEstimatesItem> items) {
        try {
            Instant latestInstant = null;
            Integer latestShipments = null;

            for (var item : items) {
                String sk = item.getSk();
                Instant itemTimestamp = extractRightmostTimestamp(sk);

                if (itemTimestamp == null) {
                    continue; // item senza timestamp valido nello sk
                }

                if (latestInstant == null || itemTimestamp.isAfter(latestInstant)) {
                    latestInstant = itemTimestamp;
                    latestShipments = Optional.ofNullable(item.getNumberOfShipments()).orElse(0);
                }
            }

            if (latestShipments == null && !items.isEmpty()) {
                latestShipments = Optional.of(items).map(a -> a.get(0)).map(DelayerCountersSumEstimatesItem::getNumberOfShipments).orElse(0); // fallback: prendo il primo item se nessuno ha timestamp valido
            }

            return (latestShipments == null) ? 0 : latestShipments;
        } catch (Exception e) {
            throw new IllegalArgumentException("Invalid JSON input", e);
        }
    }

    public int getCountersExclude(String deliveryDate, String province, String product) {
        try {
            var counters = lambdaClient.getCountersExclude(deliveryDate, province, product);
            return extractLatestNumberOfShipments(counters.getItems());
        } catch (Exception e) {
            throw new RuntimeException(e);
        }
    }

    public int getDeclaredCapacity(String deliveryDate, String province, String product, Set<String> foundProducts) {
        try {
            var declaredCapacityResponse = lambdaClient.getDeclaredCapacity(province, deliveryDate);

            return extractTotalCapacityForProduct(declaredCapacityResponse, product, foundProducts);
        } catch (Exception e) {
            throw new RuntimeException(e);
        }
    }

    public List<DelayerDeclaredCapacityItem> getDeclaredCapacityItems(String province, String deliveryDate, String product) {
        var response = lambdaClient.getDeclaredCapacity(province, deliveryDate, product);
        if (response == null || response.getItems() == null)
            throw new IllegalStateException("GET_DECLARED_CAPACITY returned no items list for province " + province);
        return response.getItems();
    }

    /**
     * Capacità dichiarata del gruppo di prodotti che contiene {@code product}: GET_DECLARED_CAPACITY restituisce
     * un item per pool, quindi la capacità di un pool condiviso (es. AR,RS) è contata una sola volta.
     * In {@code foundProducts} finiscono i soli prodotti del gruppo, sui quali vanno sottratti gli EXCLUDE.
     */
    private int extractTotalCapacityForProduct(DelayerDeclaredCapacity declaredCapacityRespons, String product, Set<String> foundProducts) {
        try {

            var items = declaredCapacityRespons.getItems();

            int totalCapacity = 0;

            for (var item : items) {
                if (!DelayerPoolUtils.poolContains(item.getProducts(), product)) {
                    continue;
                }

                foundProducts.addAll(DelayerPoolUtils.toProductList(item.getProducts()));
                totalCapacity += Optional.ofNullable(item.getCapacity()).orElse(0);
            }

            return totalCapacity;

        } catch (Exception e) {
            throw new IllegalArgumentException("Invalid JSON input", e);
        }
    }


    public int fetchWeeklyEstimateForPA(String deliveryDate, String pk) {

        try {
            var senderLimitResponse = lambdaClient.getSenderLimitByPk(deliveryDate, pk);

            Assertions.assertThat(senderLimitResponse.getItems().size())
                    .as("L'operation deve restituire una lista di items non vuota altrimenti le stime non sono state elaborate")
                    .isGreaterThan(0);
            return senderLimitResponse.getItems().get(0).getWeeklyEstimate();
        } catch (Exception e) {
            throw new RuntimeException(e);
        }
    }

    public List<DelayerSenderLimit> getSenderLimits(String deliveryDate, String province) {
        var response = lambdaClient.getSenderLimitByProvince(deliveryDate, province);
        if (response == null || response.getItems() == null) {
            return List.of();
        }
        return response.getItems().stream().map(this::toSenderLimit).toList();
    }

    public DelayerSenderLimits getSenderLimitByProvinceWithTable(String table, String deliveryDate, String province) {
        return lambdaClient.getSenderLimitByProvinceWithTable(table, deliveryDate, province);
    }

    public List<DelayerSenderLimit> pollSenderLimit(
            String deliveryDate, String province, int maxAttempts, int sleepMillis) throws Exception {
        for (int attempt = 1; attempt <= maxAttempts; attempt++) {
            List<DelayerSenderLimit> items = getSenderLimits(deliveryDate, province);
            if (!items.isEmpty()) {
                return items;
            }
            Thread.sleep(sleepMillis);
        }
        log.debug("Polling esaurito per GET_SENDER_LIMIT su provincia {} e data {}", province, deliveryDate);
        return List.of();
    }

    public void pollSenderLimitUntilCondition(
            String deliveryDate,
            String province,
            int maxAttempts,
            int sleepMillis,
            SenderLimitCondition condition
    ) throws Exception {
        long startTime = System.currentTimeMillis();
        for (int attempt = 1; attempt <= maxAttempts; attempt++) {
            List<DelayerSenderLimit> items = getSenderLimits(deliveryDate, province);
            log.info("Tentativo {} - Recuperati {} senderLimit per provincia {} e data {}",
                    attempt, items.size(), province, deliveryDate);
            if (condition.test(items)) {
                log.info("Condizione soddisfatta dopo {} tentativi ({} secondi)",
                        attempt, (System.currentTimeMillis() - startTime) / 1000);
                return;
            }
            if (attempt < maxAttempts) {
                Thread.sleep(sleepMillis);
            }
        }
        throw new NoSuchElementException(
                "Condizione non soddisfatta dopo %d tentativi (sleep=%d ms)".formatted(maxAttempts, sleepMillis));
    }

    public String getPresignedUploadUrl(String filename, String checksumSha256B64) {
        return lambdaClient.getPresignedUrlUpload(filename, checksumSha256B64).getUploadUrl();
    }

    public String getPresignedDownloadUrl(String filename) {
        return lambdaClient.getPresignedUrlDownload(filename).getDownloadUrl();
    }

    public void invokePortfatLambda(String downloadUrl) {
        portfatLambdaClient.invokePortfatLambda(downloadUrl);
    }

    private DelayerSenderLimit toSenderLimit(DelayerSenderLimitItem item) {
        DelayerSenderLimit limit = new DelayerSenderLimit();
        limit.setPk(item.getPk());
        limit.setDeliveryDate(item.getDeliveryDate());
        limit.setWeeklyEstimate(item.getWeeklyEstimate() == null ? 0 : item.getWeeklyEstimate());
        limit.setMonthlyEstimate(item.getMonthlyEstimate() == null ? 0 : item.getMonthlyEstimate());
        limit.setOriginalEstimate(item.getOriginalEstimate() == null ? 0 : item.getOriginalEstimate());
        limit.setPaId(item.getPaId());
        limit.setProductType(item.getProductType());
        limit.setProvince(item.getProvince());
        return limit;
    }

}
