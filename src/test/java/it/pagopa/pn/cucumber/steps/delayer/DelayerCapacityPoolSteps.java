package it.pagopa.pn.cucumber.steps.delayer;

import io.cucumber.datatable.DataTable;
import io.cucumber.java.en.Then;
import io.cucumber.java.en.When;
import io.cucumber.spring.ScenarioScope;
import it.pagopa.common.polling.Poller;
import it.pagopa.common.polling.PollingConfig;
import it.pagopa.common.polling.PollingTimeoutException;
import it.pagopa.pn.cucumber.steps.delayer.model.DelayerContext;
import it.pagopa.pn.cucumber.steps.delayer.model.DelayerDeclaredCapacityItem;
import it.pagopa.pn.cucumber.steps.delayer.model.DelayerUsedCapacity;
import it.pagopa.pn.cucumber.steps.delayer.model.enums.DelayerTable;
import it.pagopa.pn.cucumber.steps.delayer.service.DelayerMockService;
import it.pagopa.pn.cucumber.steps.delayer.service.DelayerMockService.DeclaredCapacityRecord;
import it.pagopa.pn.cucumber.steps.delayer.service.DelayerSevice;
import it.pagopa.pn.cucumber.steps.delayer.utils.DelayerPoolUtils;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.assertj.core.api.Assertions;
import org.assertj.core.api.SoftAssertions;

import java.time.Duration;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.function.Predicate;
import java.util.stream.Collectors;

/**
 * Step per la capacità di recapito per pool di prodotti (890 / AR / RS):
 * GET_USED_CAPACITY e GET_DECLARED_CAPACITY per pool, INSERT_MOCK_CAPACITIES con un record per prodotto.
 */
@Slf4j
@RequiredArgsConstructor
@ScenarioScope
public class DelayerCapacityPoolSteps {

    private static final PollingConfig MOCK_TABLE_POLLING = PollingConfig.of(Duration.ofMinutes(5), Duration.ofSeconds(10));

    private final DelayerContext context;
    private final DelayerSevice service;
    private final DelayerMockService mockService;

    // ---------------------------------------------------------------------------------------------
    // GET_USED_CAPACITY (capacità utilizzate, un item per pool di prodotti)
    // ---------------------------------------------------------------------------------------------

    @Then("si verifica che la capacità utilizzata dei recapitisti per pool di prodotti sia:")
    public void checkUsedCapacityByPool(DataTable dataTable) {
        SoftAssertions softly = new SoftAssertions();

        for (Map<String, String> row : dataTable.asMaps(String.class, String.class)) {
            DriverGeoKey key = DriverGeoKey.of(row.get("unifiedDeliveryDriverId"));
            String expectedPool = DelayerPoolUtils.normalizePool(row.get("products"));
            String product = firstProduct(expectedPool);

            Optional<DelayerUsedCapacity> actual = service.getUsedCapacityByPool(key.driver(), key.geoKey(), context.expectedDeliveryDate, product);

            softly.assertThat(actual)
                    .as("Nessuna capacità usata per %s, pool %s, deliveryDate %s", key, expectedPool, context.expectedDeliveryDate)
                    .isPresent();
            actual.ifPresent(item -> {
                softly.assertThat(item.getPoolKey())
                        .as("Pool restituito per %s e prodotto %s", key, product)
                        .isEqualTo(expectedPool);
                softly.assertThat(item.getDeclaredCapacity())
                        .as("Capacità dichiarata per %s, pool %s", key, expectedPool)
                        .isEqualTo(Integer.valueOf(row.get("declaredCapacity")));
                softly.assertThat(item.getUsedCapacity())
                        .as("Capacità utilizzata per %s, pool %s", key, expectedPool)
                        .isEqualTo(Integer.valueOf(row.get("usedCapacity")));
            });
        }

        softly.assertAll();
    }

    @Then("GET_USED_CAPACITY per il recapitista {string} e geoKey {string} restituisce {int} pool")
    public void checkUsedCapacityPoolCount(String driver, String geoKey, int expectedPools) {
        List<DelayerUsedCapacity> items = service.getUsedCapacityPools(driver, geoKey, context.expectedDeliveryDate);

        Assertions.assertThat(items)
                .as("Pool restituiti da GET_USED_CAPACITY per %s~%s alla deliveryDate %s: %s",
                        driver, geoKey, context.expectedDeliveryDate, poolsOf(items))
                .hasSize(expectedPools);
        Assertions.assertThat(poolsOf(items))
                .as("GET_USED_CAPACITY non deve restituire più item per lo stesso pool")
                .doesNotHaveDuplicates();
    }

    @Then("GET_USED_CAPACITY per il recapitista {string}, geoKey {string} e prodotto {string} restituisce il pool {string}")
    public void checkUsedCapacityPoolForProduct(String driver, String geoKey, String product, String expectedPool) {
        Optional<DelayerUsedCapacity> item = service.getUsedCapacityByPool(driver, geoKey, context.expectedDeliveryDate, product);

        Assertions.assertThat(item)
                .as("Nessun pool restituito da GET_USED_CAPACITY per %s~%s e prodotto %s", driver, geoKey, product)
                .isPresent();
        Assertions.assertThat(item.get().getPoolKey())
                .as("Pool che contiene il prodotto %s per %s~%s", product, driver, geoKey)
                .isEqualTo(DelayerPoolUtils.normalizePool(expectedPool));
    }

    @Then("GET_USED_CAPACITY per il recapitista {string}, geoKey {string} e prodotto {string} non restituisce alcun pool")
    public void checkNoUsedCapacityPoolForProduct(String driver, String geoKey, String product) {
        Optional<DelayerUsedCapacity> item = service.getUsedCapacityByPool(driver, geoKey, context.expectedDeliveryDate, product);

        Assertions.assertThat(item)
                .as("GET_USED_CAPACITY per %s~%s e prodotto %s deve restituire { items: [] }", driver, geoKey, product)
                .isEmpty();
    }

    // Pool condiviso: filtrando per ciascun prodotto del pool si deve ottenere lo stesso item (stessa pk e stessi valori)
    @Then("GET_USED_CAPACITY per il recapitista {string} e geoKey {string} restituisce lo stesso item per i prodotti:")
    public void checkSameUsedCapacityItemForProducts(String driver, String geoKey, DataTable dataTable) {
        List<String> products = dataTable.asMaps(String.class, String.class).stream()
                .map(row -> row.get("product"))
                .toList();

        Set<String> distinctItems = products.stream()
                .map(product -> service.getUsedCapacityByPool(driver, geoKey, context.expectedDeliveryDate, product)
                        .map(item -> String.join("|", item.getUnifiedDeliveryDriverGeokey(), item.getPoolKey(),
                                String.valueOf(item.getDeclaredCapacity()), String.valueOf(item.getUsedCapacity())))
                        .orElseThrow(() -> new AssertionError("Nessun pool restituito da GET_USED_CAPACITY per %s~%s e prodotto %s"
                                .formatted(driver, geoKey, product))))
                .collect(Collectors.toSet());

        Assertions.assertThat(distinctItems)
                .as("GET_USED_CAPACITY per %s~%s deve restituire lo stesso item per i prodotti %s", driver, geoKey, products)
                .hasSize(1);
    }

    // ---------------------------------------------------------------------------------------------
    // GET_DECLARED_CAPACITY (capacità dichiarate, un item per pool di prodotti)
    // ---------------------------------------------------------------------------------------------

    @Then("GET_DECLARED_CAPACITY per la provincia {string} alla deliveryDate {string} restituisce:")
    public void checkDeclaredCapacityByPool(String province, String deliveryDate, DataTable dataTable) {
        checkDeclaredCapacity(province, deliveryDate, null, dataTable);
    }

    @Then("GET_DECLARED_CAPACITY per la provincia {string}, la deliveryDate {string} e il prodotto {string} restituisce:")
    public void checkDeclaredCapacityByProduct(String province, String deliveryDate, String product, DataTable dataTable) {
        checkDeclaredCapacity(province, deliveryDate, product, dataTable);
    }

    @Then("le pk restituite da GET_DECLARED_CAPACITY per la provincia {string} alla deliveryDate {string} non contengono il segmento prodotto")
    public void checkDeclaredCapacityPkNormalized(String province, String deliveryDate) {
        List<DelayerDeclaredCapacityItem> items = service.getDeclaredCapacityItems(province, deliveryDate, null);
        Assertions.assertThat(items)
                .as("GET_DECLARED_CAPACITY per la provincia %s alla deliveryDate %s non ha restituito item", province, deliveryDate)
                .isNotEmpty();

        SoftAssertions softly = new SoftAssertions();
        items.forEach(item -> {
            softly.assertThat(item.getPk())
                    .as("pk dell'item %s~%s", item.getUnifiedDeliveryDriver(), item.getPoolKey())
                    .isNotBlank();
            if (item.getPk() == null) return;
            String lastSegment = item.getPk().substring(item.getPk().lastIndexOf('~') + 1);
            softly.assertThat(DelayerPoolUtils.toProductList(lastSegment))
                    .as("La pk %s non deve terminare con il segmento prodotto", item.getPk())
                    .noneMatch(segment -> DelayerPoolUtils.toProductList(DelayerPoolUtils.DEFAULT_POOL).contains(segment));
        });
        softly.assertAll();
    }

    private void checkDeclaredCapacity(String province, String deliveryDate, String product, DataTable dataTable) {
        List<Map<String, String>> rows = dataTable.asMaps(String.class, String.class);
        Set<String> expectedDrivers = rows.stream().map(row -> row.get("unifiedDeliveryDriver")).collect(Collectors.toSet());

        List<String> expected = rows.stream()
                .map(row -> declaredSignature(row.get("unifiedDeliveryDriver"),
                        DelayerPoolUtils.normalizePool(row.get("products")),
                        Integer.valueOf(row.get("capacity"))))
                .toList();

        // Solo i recapitisti dello scenario: sulla provincia possono essere censiti anche altri recapitisti
        List<String> actual = service.getDeclaredCapacityItems(province, deliveryDate, product).stream()
                .filter(item -> expectedDrivers.contains(item.getUnifiedDeliveryDriver()))
                .map(item -> declaredSignature(item.getUnifiedDeliveryDriver(), item.getPoolKey(), item.getCapacity()))
                .toList();

        Assertions.assertThat(actual)
                .as("GET_DECLARED_CAPACITY per provincia %s, deliveryDate %s, prodotto %s: un item per pool, senza duplicati",
                        province, deliveryDate, product)
                .containsExactlyInAnyOrderElementsOf(expected);
    }

    private static String declaredSignature(String driver, String pool, Integer capacity) {
        return "%s [%s] capacity=%s".formatted(driver, pool, capacity);
    }

    // ---------------------------------------------------------------------------------------------
    // INSERT_MOCK_CAPACITIES e capacità utilizzate mock
    // ---------------------------------------------------------------------------------------------

    @When("il caricamento delle capacità dei recapitisti mock tramite il file {string} fallisce")
    public void insertMockCapacitiesFails(String filename) {
        Assertions.assertThatThrownBy(() -> mockService.insertMockCapacities(filename))
                .as("INSERT_MOCK_CAPACITIES con il file %s non valido deve restituire un errore", filename)
                .isInstanceOf(RuntimeException.class);
    }

    @Then("nella tabella {string} esistono i seguenti record di capacità dichiarata:")
    public void checkMockDeclaredCapacityRecords(String tableName, DataTable dataTable) {
        requireDeclaredCapacitiesMock(tableName);
        List<Map<String, String>> rows = dataTable.asMaps(String.class, String.class);

        List<DeclaredCapacityRecord> records = awaitMockDeclaredCapacityRecords(
                found -> rows.stream().allMatch(row -> findByPkSuffix(found, row.get("pkSuffix")).isPresent()),
                "%s non contiene tutti i record attesi: %s".formatted(tableName, rows));

        SoftAssertions softly = new SoftAssertions();
        for (Map<String, String> row : rows) {
            String pkSuffix = row.get("pkSuffix");
            findByPkSuffix(records, pkSuffix).ifPresent(record -> {
                softly.assertThat(record.products())
                        .as("products del record %s (intero pool, non il singolo prodotto)", record.pk())
                        .isEqualTo(DelayerPoolUtils.normalizePool(row.get("products")));
                softly.assertThat(record.capacity())
                        .as("capacity del record %s", record.pk())
                        .isEqualTo(Integer.valueOf(row.get("capacity")));
                softly.assertThat(record.peakCapacity())
                        .as("peakCapacity del record %s", record.pk())
                        .isEqualTo(Integer.valueOf(row.get("peakCapacity")));
            });
        }
        softly.assertAll();
    }

    @Then("la tabella {string} contiene esattamente {int} record")
    public void checkMockDeclaredCapacityRecordsCount(String tableName, int expectedRecords) {
        requireDeclaredCapacitiesMock(tableName);
        List<DeclaredCapacityRecord> records = awaitMockDeclaredCapacityRecords(
                found -> found.size() >= expectedRecords,
                "%s contiene meno di %d record".formatted(tableName, expectedRecords));

        Assertions.assertThat(records)
                .as("Record in %s: %s", tableName, records.stream().map(DeclaredCapacityRecord::pk).toList())
                .hasSize(expectedRecords);
    }

    @Then("si verifica che la capacità utilizzata mock alla deliveryDate {string} per pool di prodotti sia:")
    public void checkMockUsedCapacityByPool(String deliveryDate, DataTable dataTable) {
        SoftAssertions softly = new SoftAssertions();

        for (Map<String, String> row : dataTable.asMaps(String.class, String.class)) {
            DriverGeoKey key = DriverGeoKey.of(row.get("unifiedDeliveryDriverId"));
            String expectedPool = DelayerPoolUtils.normalizePool(row.get("products"));
            String product = firstProduct(expectedPool);

            Optional<DelayerUsedCapacity> actual = mockService.getMockUsedCapacityByPool(key.driver(), key.geoKey(), deliveryDate, product);

            softly.assertThat(actual)
                    .as("Nessuna capacità usata mock per %s, pool %s, deliveryDate %s", key, expectedPool, deliveryDate)
                    .isPresent();
            actual.ifPresent(item -> {
                softly.assertThat(item.getPoolKey())
                        .as("Pool mock restituito per %s e prodotto %s", key, product)
                        .isEqualTo(expectedPool);
                softly.assertThat(item.getUsedCapacity())
                        .as("Capacità utilizzata mock per %s, pool %s", key, expectedPool)
                        .isEqualTo(Integer.valueOf(row.get("usedCapacity")));
            });
        }

        softly.assertAll();
    }

    // ---------------------------------------------------------------------------------------------

    private List<DeclaredCapacityRecord> awaitMockDeclaredCapacityRecords(Predicate<List<DeclaredCapacityRecord>> condition,
                                                                           String failMessage) {
        try {
            return Poller.pollUntil(mockService::getMockDeclaredCapacityRecords, condition, MOCK_TABLE_POLLING);
        } catch (PollingTimeoutException e) {
            return Assertions.fail(failMessage);
        }
    }

    private static Optional<DeclaredCapacityRecord> findByPkSuffix(List<DeclaredCapacityRecord> records, String pkSuffix) {
        return records.stream()
                .filter(record -> record.pk() != null && record.pk().endsWith(pkSuffix))
                .findFirst();
    }

    // La lettura dei singoli record è prevista solo sulla tabella mock delle capacità dichiarate
    private static void requireDeclaredCapacitiesMock(String tableName) {
        if (!DelayerTable.PaperDeliveryDriverCapacitiesMock.tableName.equals(tableName)) {
            throw new IllegalArgumentException("Verifica dei record supportata solo su %s, richiesta: %s"
                    .formatted(DelayerTable.PaperDeliveryDriverCapacitiesMock.tableName, tableName));
        }
    }

    private static String firstProduct(String pool) {
        return DelayerPoolUtils.toProductList(pool).stream()
                .findFirst()
                .orElseThrow(() -> new IllegalArgumentException("Pool di prodotti vuoto"));
    }

    private record DriverGeoKey(String driver, String geoKey) {
        static DriverGeoKey of(String unifiedDeliveryDriverId) {
            String[] parts = unifiedDeliveryDriverId.split("~");
            if (parts.length != 2) {
                throw new IllegalArgumentException("Formato atteso 'driver~geoKey': " + unifiedDeliveryDriverId);
            }
            return new DriverGeoKey(parts[0], parts[1]);
        }

        @Override
        public String toString() {
            return driver + "~" + geoKey;
        }
    }
}
