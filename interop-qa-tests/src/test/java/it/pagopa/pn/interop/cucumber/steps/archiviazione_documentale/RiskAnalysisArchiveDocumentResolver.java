package it.pagopa.pn.interop.cucumber.steps.archiviazione_documentale;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import it.pagopa.interop.authorization.enums.M2MRole;
import it.pagopa.interop.authorization.service.identity.IdentityService;
import it.pagopa.interop.authorization.service.utils.PollingService;
import it.pagopa.interop.generated.openapi.clients.m2mGateway.model.FileDownloadMultipart;
import it.pagopa.interop.purpose.service.IM2MPurposeClient;
import it.pagopa.pn.interop.cucumber.steps.common.RiskAnalysisCommonContext;
import it.pagopa.pn.interop.cucumber.steps.common.RiskAnalysisCommonContext.UnsignedRiskAnalysisDocument;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.HttpStatus;
import org.springframework.web.client.HttpClientErrorException;

import java.util.Objects;
import java.util.UUID;

/**
 * Risolve l'ID del PDF originale, distinto dall'ID del documento firmato restituito dal BFF.
 * Il prefisso S3 STANDARD usa l'ID del PDF originale; quello firmato serve solo alla diagnostica.
 */
@Slf4j
@RequiredArgsConstructor
class RiskAnalysisArchiveDocumentResolver {
    private static final String DOCUMENT_NOT_READY_ERROR_CODE = "012-0040";
    private static final ObjectMapper OBJECT_MAPPER = new ObjectMapper();

    private final IM2MPurposeClient purposeClient;
    private final IdentityService identityService;

    UUID resolve(String tenantType, UUID purposeId, UUID versionId, RiskAnalysisCommonContext context) {
        UnsignedRiskAnalysisDocument cached = context.getUnsignedRiskAnalysisDocument();
        if (cached != null && purposeId.equals(cached.purposeId()) && versionId.equals(cached.versionId())) {
            return cached.id();
        }

        // Il client dedicato non usa il configuratore o l'HttpCallExecutor condivisi con il BFF.
        purposeClient.setBearerToken(identityService.getToken(tenantType, M2MRole.M2M.name()));

        FileDownloadMultipart document = PollingService.makePolling(
                () -> downloadIfAvailable(purposeId, versionId),
                Objects::nonNull,
                "Documento originale di analisi del rischio non disponibile per purpose "
                        + purposeId + ", versione " + versionId,
                181,
                1_000L);

        UUID documentId = Objects.requireNonNull(document.getId(),
                "L'API M2M non ha restituito l'ID del documento originale");
        context.setUnsignedRiskAnalysisDocument(new UnsignedRiskAnalysisDocument(purposeId, versionId, documentId));
        log.info("Risk analysis purposeId={}, versionId={}, unsignedDocumentId={}, signedDocumentId={}",
                purposeId, versionId, documentId, context.getSignedRiskAnalysisDocumentId());
        return documentId;
    }

    private FileDownloadMultipart downloadIfAvailable(UUID purposeId, UUID versionId) {
        try {
            return purposeClient.downloadPurposeVersionDocument(purposeId, versionId);
        } catch (HttpClientErrorException e) {
            // Il read model può non avere ancora il documento; gli altri KO restano errori.
            if (e.getStatusCode().value() == HttpStatus.NOT_FOUND.value()
                    || isDocumentNotReadyConflict(e)) {
                return null;
            }
            throw e;
        }
    }

    // Il 409 con codice 012-0040 indica che il documento non è ancora pronto: solo quel 409 va ritentato.
    // Vedi rae\interop\rae_NRTStandard_20261216200120.md, RESULT dei KO 6 e 7
    // (M2M_PURPOSES_DOCUMENT_1, QA-19763, righe 1084 e 1115).
    private static boolean isDocumentNotReadyConflict(HttpClientErrorException e) {
        if (e.getStatusCode().value() != HttpStatus.CONFLICT.value()) {
            return false;
        }

        try {
            JsonNode errorResponse = OBJECT_MAPPER.readTree(e.getResponseBodyAsString());
            JsonNode errors = errorResponse == null ? null : errorResponse.path("errors");
            if (errors != null && errors.isArray()) {
                for (JsonNode error : errors) {
                    if (DOCUMENT_NOT_READY_ERROR_CODE.equals(error.path("code").asText())) {
                        return true;
                    }
                }
            }
        } catch (JsonProcessingException parseException) {
            log.warn("Unable to parse M2M error response while checking document readiness", parseException);
        }
        return false;
    }
}
