package it.pagopa.pn.cucumber.steps.pa;

import io.cucumber.java.en.And;
import io.cucumber.java.en.Given;
import io.cucumber.java.en.Then;
import io.cucumber.java.en.When;
import it.pagopa.common.polling.Poller;
import it.pagopa.common.polling.PollingConfig;
import it.pagopa.common.polling.PollingTimeoutException;
import it.pagopa.pn.client.b2b.pa.service.IPnDowntimeLogsClient;
import it.pagopa.pn.client.b2b.web.generated.openapi.clients.externalDowntimeLogs.model.LegalFactDownloadMetadataResponse;
import it.pagopa.pn.client.b2b.web.generated.openapi.clients.externalDowntimeLogs.model.PnDowntimeEntry;
import it.pagopa.pn.client.b2b.web.generated.openapi.clients.externalDowntimeLogs.model.PnDowntimeHistoryResponse;
import it.pagopa.pn.client.b2b.web.generated.openapi.clients.externalDowntimeLogs.model.PnFunctionality;
import it.pagopa.pn.cucumber.steps.pa.builders.DowntimeEventBuilder;
import it.pagopa.pn.cucumber.steps.pa.utilityVersions.B2bUtils;
import lombok.extern.slf4j.Slf4j;
import org.junit.jupiter.api.Assertions;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.client.HttpClientErrorException;
import org.springframework.web.client.RestClientResponseException;

import java.io.ByteArrayInputStream;
import java.time.Duration;
import java.time.LocalDate;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.Collections;
import java.util.List;


@Slf4j
public class DowntimeLogsSteps {
    private final IPnDowntimeLogsClient downtimeLogsClient;
    private final LegalFactContentVerifySteps legalFactContentVerifySteps;
    private final DowntimeEventBuilder downtimeEventBuilder;
    private PnDowntimeHistoryResponse pnDowntimeHistoryResponse;
    private PnDowntimeEntry pnDowntimeEntry;
    private String sha256;
    private LegalFactDownloadMetadataResponse legalFact;
    private RestClientResponseException exception;

    @Autowired
    public DowntimeLogsSteps(IPnDowntimeLogsClient downtimeLogsClient, LegalFactContentVerifySteps legalFactContentVerifySteps,
                             DowntimeEventBuilder downtimeEventBuilder) {
        this.downtimeLogsClient = downtimeLogsClient;
        this.legalFactContentVerifySteps = legalFactContentVerifySteps;
        this.downtimeEventBuilder = downtimeEventBuilder;
    }

    @Given("vengono letti gli eventi di disservizio degli ultimi {int} giorni relativi al(la) {string}")
    public void vengonoLettiGliEventiDegliUltimiGiorniRelativiAlla(int time, String eventType) {
        PnFunctionality pnFunctionality = switch (eventType) {
            case "creazione notifiche" -> PnFunctionality.NOTIFICATION_CREATE;
            case "visualizzazione notifiche" -> PnFunctionality.NOTIFICATION_VISUALIZATION;
            case "workflow notifiche" -> PnFunctionality.NOTIFICATION_WORKFLOW;
            default -> null;
        };
        List<PnFunctionality> pnFunctionalities = Collections.singletonList(pnFunctionality);

        this.pnDowntimeHistoryResponse = downtimeLogsClient.statusHistory(OffsetDateTime.now().minusDays(time), OffsetDateTime.now(),
                pnFunctionalities, "0", "50");
    }

    @When("viene individuato se presente l'evento più recente")
    public void vieneIndividuatoSePresenteLEventoPiùRecente() {
        log.info("Elenco eventi {}", pnDowntimeHistoryResponse);

        Assertions.assertNotNull(pnDowntimeHistoryResponse);
        PnDowntimeEntry value = null;
        for (PnDowntimeEntry entry : pnDowntimeHistoryResponse.getResult()) {
            if (value == null && Boolean.TRUE.equals(entry.getFileAvailable())) {
                value = entry;
            }
            boolean valueNotNull = value != null && value.getEndDate() != null;
            boolean entryNotNull = entry != null && entry.getEndDate() != null && entry.getFileAvailable() != null;
            if (valueNotNull && entryNotNull && value.getEndDate().isBefore(entry.getEndDate()) && entry.getFileAvailable()) {
                value = entry;
            }
        }
        this.pnDowntimeEntry = value;
        log.info("evento {}", value);
    }


    @And("viene scaricata la relativa attestazione opponibile")
    public void vieneScaricataLaRelativaAttestazioneOpponibile() {
        if (pnDowntimeEntry != null) {
            this.legalFact = downtimeLogsClient.getLegalFact(pnDowntimeEntry.getLegalFactId());
            byte[] content = Assertions.assertDoesNotThrow(() -> B2bUtils.downloadFile(legalFact.getUrl()));
            this.sha256 = B2bUtils.computeSha256(new ByteArrayInputStream(content));
        }
    }

    @Then("l'attestazione opponibile è stata correttamente scaricata")
    public void lAttestazioneOpponibileÈStataCorrettamenteScaricata() {
        if (pnDowntimeEntry != null) {
            Assertions.assertNotNull(sha256);
        }
    }

    @Then("si effettua download della relativa attestazione opponibile e si verifica se il legalFact è di tipo {string}")
    public void siEffettuaDownloadDellaRelativaAttestazioneOpponibileESiVerificaSeIlLegalFactEDiTipo(String legalFactType) {
        if (pnDowntimeEntry != null) {
            this.legalFact = downtimeLogsClient.getLegalFact(pnDowntimeEntry.getLegalFactId());
            byte[] content = Assertions.assertDoesNotThrow(() -> B2bUtils.downloadFile(legalFact.getUrl()));
            legalFactContentVerifySteps.setLegalFactUrl(legalFact.getUrl());
            legalFactContentVerifySteps.checkLegalFactType(content, legalFactType);
        }
    }

    @Given("si chiama l'api di recupero elenco disservizi nell'anno e mese corrente")
    public void siChiamaLApiDiRecuperoElencoDisserviziNellAnnoEMeseCorrente() {
        try {
            LocalDate now = LocalDate.now(ZoneOffset.UTC);
            pnDowntimeHistoryResponse = downtimeLogsClient.getResolved(now.getYear(), now.getMonthValue());
        } catch (RestClientResponseException e) {
            exception = e;
        }
    }

    @Given("si chiama l'api di recupero elenco disservizi nell'anno {int} e mese {int}")
    public void siChiamaLApiDiRecuperoElencoDisserviziNellAnnoEMese(Integer year, Integer month) {
        try {
            pnDowntimeHistoryResponse = downtimeLogsClient.getResolved(year, month);
        } catch (RestClientResponseException e) {
            exception = e;
        }
    }

    @Given("si chiama l'api di recupero elenco disservizi con mese e anno vuoti")
    public void siChiamaLApiDiRecuperoElencoDisserviziConMeseEAnnoVuoti() {
        siChiamaLApiDiRecuperoElencoDisserviziNellAnnoEMese(null, null);
    }

    //check fileAvailable solo quello del giorno corrente
    @Then("viene restituito l'elenco dei disservizi del mese {int} dell'anno {int}")
    public void vieneRestituitoLElencoDeiDisserviziDelMeseMeseDellAnno(Integer month, Integer year) {
        Assertions.assertNotNull(pnDowntimeHistoryResponse);
        Assertions.assertNotNull(pnDowntimeHistoryResponse.getResult());
        pnDowntimeHistoryResponse.getResult()
                .forEach(data -> checkDataValue(year, month, data));
    }

    private void checkDataValue(Integer year, Integer month, PnDowntimeEntry data) {
        OffsetDateTime endDate = data.getEndDate();
        Assertions.assertNotNull(endDate);
        Assertions.assertEquals(month, endDate.getMonthValue());
        Assertions.assertEquals(year, endDate.getYear());
        checkFileAvailableTimestamp(data);
    }

    private void checkFileAvailableTimestamp(PnDowntimeEntry data) {
        LocalDate now = LocalDate.now(ZoneOffset.UTC);
        if (now.getYear() == data.getEndDate().getYear() && now.getMonthValue() == data.getEndDate().getMonth().getValue() && now.getDayOfMonth() == data.getEndDate().getDayOfMonth()) {
            OffsetDateTime fileAvailableTimestamp = data.getFileAvailableTimestamp();
            Assertions.assertNotNull(fileAvailableTimestamp);
        }
    }

    @Then("viene restituito l'elenco dei disservizi del mese e dell'anno corrente")
    public void vieneRestituitoLElencoDeiDisserviziDelMeseCorrente() {
        LocalDate date = LocalDate.now(ZoneOffset.UTC);
        vieneRestituitoLElencoDeiDisserviziDelMeseMeseDellAnno(date.getMonthValue(), date.getYear());
    }

    @Then("si controlla che l'api restituisce un codice di errore {int}")
    public void siControllaCheLApiRestituisceUnCodiceDiErrore(Integer errorCode) {
        Assertions.assertNotNull(exception);
        Assertions.assertEquals(errorCode, exception.getRawStatusCode());
    }

    @Then("viene restituito un elenco di disservizi vuoto")
    public void vieneRestituitoUnElencoDiDisserviziVuoto() {
        Assertions.assertNotNull(pnDowntimeHistoryResponse);
        Assertions.assertNotNull(pnDowntimeHistoryResponse.getResult());
        Assertions.assertTrue(pnDowntimeHistoryResponse.getResult().isEmpty());
    }

    @Given("esiste un disservizio concluso nel mese corrente")
    public void ensureResolvedDowntimeInCurrentMonth() {
        siChiamaLApiDiRecuperoElencoDisserviziNellAnnoEMeseCorrente();
        if (!isResolvedListEmpty()) {
            return;
        }
        log.info("Nessun disservizio concluso nel mese corrente, ne viene creato uno");
        try {
            downtimeLogsClient.addStatusChangeEvent(DowntimeEventBuilder.SOURCE,
                    downtimeEventBuilder.buildResolvedDowntime(PnFunctionality.NOTIFICATION_CREATE));
        } catch (HttpClientErrorException.Conflict e) {
            // un'altra esecuzione può aver creato nello stesso momento un disservizio sovrapposto: basta che ne risulti uno concluso
            log.warn("Disservizio sovrapposto a uno esistente: {}", e.getResponseBodyAsString());
        }
        // l'elenco riporta il disservizio solo quando il suo atto opponibile è disponibile
        try {
            Poller.pollUntil(() -> {
                        siChiamaLApiDiRecuperoElencoDisserviziNellAnnoEMeseCorrente();
                        return isResolvedListEmpty();
                    },
                    empty -> !empty,
                    PollingConfig.of(Duration.ofMinutes(5), Duration.ofSeconds(10)));
        } catch (PollingTimeoutException e) {
            log.warn("Disservizio concluso non ancora disponibile: {}", e.getMessage());
        }
        Assertions.assertFalse(isResolvedListEmpty(), "Nessun disservizio concluso con atto opponibile disponibile nel mese corrente");
    }

    private boolean isResolvedListEmpty() {
        return pnDowntimeHistoryResponse == null || pnDowntimeHistoryResponse.getResult() == null
                || pnDowntimeHistoryResponse.getResult().isEmpty();
    }

    @Given("viene chiamata l’API per il download dell'atto opponibile ai terzi con id {string}")
    public void vieneChiamataLAPIPerIlDownloadDellAttoOpponibileAiTerziConId(String idType) {
        try {
            if (idType.equalsIgnoreCase("CORRETTO")) {
                siChiamaLApiDiRecuperoElencoDisserviziNellAnnoEMeseCorrente();
                Assertions.assertNotNull(pnDowntimeHistoryResponse);
                Assertions.assertNotNull(pnDowntimeHistoryResponse.getResult());
                Assertions.assertFalse(pnDowntimeHistoryResponse.getResult().isEmpty());
            }
            String legalFactId = getLegalFactId(idType);
            legalFact = downtimeLogsClient.getLegalFact(idType.equals("null") ? null : legalFactId);
        } catch (RestClientResponseException e) {
            exception = e;
        }
    }

    @Then("viene scaricato l'atto opponibile ai terzi di malfunzionamento e ripristino")
    public void vieneScaricatoLAttoOpponibileAiTerziDiMalfunzionamentoERipristino() {
        Assertions.assertNotNull(legalFact);
        Assertions.assertNotNull(legalFact.getUrl());
    }

    @Then("la chiamata va con successo e la risposta contiene il campo retryAfter popolato")
    public void laChiamataVaConSuccessoELaRispostaContieneIlCampoPopolato() {
        Assertions.assertNotNull(legalFact);
        Assertions.assertNotNull(legalFact.getRetryAfter());
    }

    @Given("viene chiamata l’API per il download dell'atto opponibile prodotto piu di 365 giorni precedenti")
    public void vieneChiamataLAPIPerIlDownloadDellAttoOpponibileProdottoPiuDiGiorniPrecedenti() {
        try {
            LocalDate date = LocalDate.now();
            LocalDate before = LocalDate.of(2024, 01, 27);
            siChiamaLApiDiRecuperoElencoDisserviziNellAnnoEMese(before.getYear(), before.getMonthValue());
            Assertions.assertNotNull(pnDowntimeHistoryResponse.getResult());
            Assertions.assertFalse(pnDowntimeHistoryResponse.getResult().isEmpty());
            List<PnDowntimeEntry> validResponse = pnDowntimeHistoryResponse.getResult()
                    .stream()
                    .filter(data -> data.getEndDate() != null && data.getEndDate().getDayOfMonth() <= before.getDayOfMonth())
                    .toList();
            Assertions.assertFalse(validResponse.isEmpty(), "nella data " + before.getMonth().name() + " anno " + before.getYear() + " non è stato trovato nessun disservizio risolto");
            double index = Math.random() * validResponse.size();
            String legalFactId = validResponse.get((int) index).getLegalFactId();
            Assertions.assertNotNull(legalFactId, "non è stato trovato nessun legal fact prodotto prima del giorno " + before.getDayOfMonth() + " " + before.getMonth().name() + " anno " + before.getYear());
            legalFact = downtimeLogsClient.getLegalFact(legalFactId);
        } catch (RestClientResponseException e) {
            exception = e;
        }
    }

    private String getLegalFactId(String type) {
        switch (type) {
            case "ERRATO" -> {
                return "1234567890";
            }
            case "null" -> {
                return null;
            }
            case "" -> {
                return "";
            }
            case "CORRETTO" -> {
                return pnDowntimeHistoryResponse.getResult().get(0).getLegalFactId();
            }
            default -> throw new IllegalArgumentException();
        }
    }
}