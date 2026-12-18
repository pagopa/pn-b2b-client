package it.pagopa.pn.interop.cucumber.steps.archiviazione_documentale.client;

import it.pagopa.pn.interop.cucumber.steps.archiviazione_documentale.client.model.ArchivedFileMatched;
import it.pagopa.pn.interop.cucumber.steps.archiviazione_documentale.client.model.BucketRole;
import it.pagopa.pn.interop.cucumber.steps.archiviazione_documentale.client.model.BucketUrl;
import it.pagopa.pn.interop.cucumber.steps.archiviazione_documentale.client.model.S3BucketInfoBuilder;
import it.pagopa.pn.interop.cucumber.steps.archiviazione_documentale.client.polling.AbstractPolling;
import it.pagopa.pn.interop.cucumber.steps.archiviazione_documentale.client.polling.S3Polling;
import it.pagopa.pn.interop.cucumber.steps.archiviazione_documentale.file.model.*;
import it.pagopa.pn.interop.cucumber.steps.archiviazione_documentale.file.processor.FileProcessor;
import it.pagopa.pn.interop.cucumber.steps.archiviazione_documentale.file.processor.model.FileCandidate;
import it.pagopa.pn.interop.cucumber.steps.archiviazione_documentale.file.processor.model.ProcessedFile;
import it.pagopa.pn.interop.cucumber.steps.archiviazione_documentale.file.validator.model.ValidationResult;
import it.pagopa.pn.interop.cucumber.steps.archiviazione_documentale.utils.ArchivingUtils;
import it.pagopa.pn.interop.cucumber.utility.S3Utils;
import lombok.Builder;
import lombok.Data;
import lombok.NonNull;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import software.amazon.awssdk.regions.Region;
import software.amazon.awssdk.services.s3.S3Client;
import software.amazon.awssdk.services.s3.model.*;

import java.io.IOException;
import java.io.InputStream;
import java.time.Duration;
import java.time.Instant;
import java.time.ZoneOffset;
import java.time.format.DateTimeFormatter;
import java.util.*;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicReference;
import java.util.function.Function;
import java.util.function.Predicate;

@RequiredArgsConstructor
@Slf4j
public class ArchivingClient {

    @Data
    @Builder
    public static class PollingSpecification {

        @NonNull
        private FileInfo fileInfo;

        @Builder.Default
        private BucketRole bucketRole = BucketRole.STANDARD;

        @Builder.Default
        private String centerTimestamp = null;

        @Builder.Default
        private int deltaSeconds = 30;

        @Builder.Default
        private long timeoutMs = 10_000;

        @Builder.Default
        private long pollIntervalMs = 1_000;

        public boolean hasTimestamp() {
            return centerTimestamp != null;
        }
    }

    private final FileProcessor fileProcessor = new FileProcessor();

    public ArchivedFileMatched findS3FileInInterval(PollingSpecification spec) {
        return findS3FileInInterval(spec, condition -> new S3Polling(Region.EU_SOUTH_1, condition));
    }

    ArchivedFileMatched findS3FileInInterval(PollingSpecification spec,
                                             Function<Predicate<S3Client>, AbstractPolling<S3Client>> pollingFactory) {

        FileLocation location = resolveLocation(spec);
        BucketUrl bucket = location.bucketUrl();

        AtomicInteger windowEnlargement = new AtomicInteger();
        // La finestra si allarga a ogni tentativo fallito di un intervallo di polling, cioè quanto tempo è passato
        int enlargementStepSeconds = Math.toIntExact((spec.getPollIntervalMs() + 999) / 1000);
        Instant center = ArchivingUtils.parse(spec.getCenterTimestamp());

        Set<String> checkedKeys = new HashSet<>();
        AtomicReference<ArchivedFileMatched> match = new AtomicReference<>();
        AtomicInteger attempts = new AtomicInteger();
        AtomicReference<Instant> lastWindowStart = new AtomicReference<>();
        AtomicReference<Instant> lastWindowEnd = new AtomicReference<>();
        Instant pollingStart = Instant.now();

        AbstractPolling<S3Client> polling = pollingFactory.apply(s3 -> {
            long deltaSeconds = (long) spec.getDeltaSeconds() + windowEnlargement.get();
            Instant start = center.minusSeconds(deltaSeconds);
            Instant end = center.plusSeconds(deltaSeconds);
            int attempt = attempts.incrementAndGet();
            lastWindowStart.set(start);
            lastWindowEnd.set(end);

            // Il filtro sulle key già controllate è applicato prima del limite, altrimenti
            // con più di 50 oggetti in finestra i più vecchi non verrebbero mai esaminati
            log.info("[tentativo {}] Ricerco il file all'interno del bucket: {}", attempt, bucket.fullPath());
            List<S3Object> candidates = getLatestNObjects(s3, bucket, 50, start, end, checkedKeys);

            for (S3Object obj : candidates) {
                log.info("Verifica del file {} all'interno del bucket {}", obj.key(), bucket.fullPath());

                ArchivedFileMatched result = tryMatchFile(s3, bucket, obj.key(), spec.fileInfo, checkedKeys);
                if (result != null) {
                    log.info("Il file è stato trovato all'interno del bucket: {}", bucket.fullPath());
                    match.set(result);
                    return true;
                }
            }

            int newWindow = windowEnlargement.addAndGet(enlargementStepSeconds);
            logTimeWindow(spec, newWindow);

            log.info("Il file non è stato trovato all'interno del bucket: {}", bucket.fullPath());

            return false;
        });

        int maxAttempts = maxAttempts(spec);
        try {
            polling.executePolling(maxAttempts, spec.getPollIntervalMs());
        } finally {
            logPollingSummary(spec, bucket, center, match.get() != null, attempts.get(), maxAttempts,
                    checkedKeys.size(), lastWindowStart.get(), lastWindowEnd.get(), pollingStart);
        }

        return match.get();
    }

    private FileLocation resolveLocation(PollingSpecification spec) {
        return spec.fileInfo
                .locationFor(spec.getBucketRole())
                .orElseThrow(() ->
                        new IllegalStateException(
                                "Nessuna location trovata per %s e %s"
                                        .formatted(spec.fileInfo, spec.getBucketRole())
                        ));
    }

    private boolean isNotAlreadyChecked(String key, Set<String> checkedKeys) {
       return !checkedKeys.contains(key);
    }

    private void addKeyToChecked(String key, Set<String> checkedKeys){
        checkedKeys.add(key);
    }

    private int maxAttempts(PollingSpecification spec) {return (int) ((spec.getTimeoutMs() / spec.getPollIntervalMs()) + 1);}

    private List<S3Object> getLatestNObjects(S3Client s3, BucketUrl bucketInfo, int limit, Instant start, Instant end,
                                             Set<String> checkedKeys) {

        Comparator<S3Object> minHeapComparator = Comparator.comparing(S3Object::lastModified);
        PriorityQueue<S3Object> minHeap = new PriorityQueue<>(limit, minHeapComparator);
        String continuationToken = null;
        int pageNumber = 0;
        int listedObjects = 0;

        do {
            ListObjectsV2Request.Builder req = ListObjectsV2Request.builder()
                    .bucket(bucketInfo.base())
                    .prefix(bucketInfo.prefix());

            if (continuationToken != null) {
                req.continuationToken(continuationToken);
            }

            pageNumber++;
            // Chiamate consecutive senza attesa = paginazione della stessa ricerca (max 1000 oggetti per pagina),
            // non tentativi di polling: l'attesa tra tentativi avviene in AbstractPolling
            ListObjectsV2Response page = s3.listObjectsV2(req.build());
            listedObjects += page.contents().size();
            log.debug("Listing {}/{} - pagina {}: {} oggetti", bucketInfo.base(), bucketInfo.prefix(),
                    pageNumber, page.contents().size());

            for (S3Object obj : page.contents()) {
                Instant ts = obj.lastModified();
                if (ts == null) continue;

                if (ts.isBefore(start) || ts.isAfter(end)) {
                    continue;
                }

                if (!isNotAlreadyChecked(obj.key(), checkedKeys)) {
                    continue;
                }

                if (minHeap.size() < limit) {
                    minHeap.offer(obj);
                } else if (ts.isAfter(minHeap.peek().lastModified())) {
                    minHeap.poll();
                    minHeap.offer(obj);
                }
            }

            continuationToken = page.nextContinuationToken();

        } while (continuationToken != null);

        log.info("Listing {}/{} completato: {} pagine, {} oggetti scansionati, {} candidati in finestra [{} - {}]",
                bucketInfo.base(), bucketInfo.prefix(), pageNumber, listedObjects, minHeap.size(), start, end);

        List<S3Object> result = new ArrayList<>(minHeap);

        // Ordina per lastModified DESC (più recenti prima)
        result.sort(Comparator.comparing(S3Object::lastModified).reversed());

        return result;
    }

    public ProcessedFile normalizeFile(ArchivedFileMatched archivedFile) throws IOException {
        FileCandidate candidate = new FileCandidate(
                archivedFile.file().getContent(),
                archivedFile.file().getFilename(),
                ContentType.fromExtension(
                        archivedFile.file().getFilename().substring(archivedFile.file().getFilename().lastIndexOf(".") + 1)
                )
        );
        return fileProcessor.normalize(candidate);
    }

    private ArchivedFileMatched tryMatchFile(S3Client s3, BucketUrl bucket, String key, FileInfo fileInfo, Set<String> checkedKeys) {
        this.addKeyToChecked(key, checkedKeys);

        String filename = ArchivingUtils.extractFilenameFromS3Key(key);
        FileNameParts parts = FileNameParts.parse(filename);
        BucketUrl fileUrl = S3BucketInfoBuilder.builder().fullPath(String.join("/", bucket.base(),key)).build();

        if (parts == null || parts.extension() == null) {
            throw new IllegalStateException("FileNameParts non valido per " + filename);
        }

        ContentType contentType = ContentType.fromExtension(parts.extension());

        FileCandidate candidate = new FileCandidate(
                S3Utils.getFileStream(s3, fileUrl),
                filename,
                contentType
        );

        ProcessedFile processed = fileProcessor.normalize(candidate);
        ValidationResult validation = fileInfo.validation().validate(processed);

        log.info("Controllata la key {}", key);

        if (!validation.hasAllRequired()) {
            return null;
        }

        ArchivedFile archivedFile = buildArchivedDocument(s3, fileUrl);
        return new ArchivedFileMatched(archivedFile, validation);
    }

    private ArchivedFile buildArchivedDocument(S3Client s3, BucketUrl bucketInfo) {
        ArchivedFile.ArchivedFileBuilder builder = ArchivedFile.builder();
        String key = bucketInfo.key();

        // Bucket info
        builder.bucketInfo(bucketInfo);

        // Estrai il nome file
        String filename = ArchivingUtils.extractFilenameFromS3Key(key);
        builder.filename(filename);

        // Recupero i metadati classici via HeadObject
        HeadObjectResponse headResp = S3Utils.getHeader(s3, bucketInfo);

        builder.contentLength(headResp.contentLength());
        builder.contentType(headResp.contentType());
        builder.creationDate(headResp.lastModified());

        // Recupero retention info (se Object Lock attivo)
        GetObjectRetentionResponse retentionResp = S3Utils.getRetentionInfo(s3, bucketInfo);

        if (retentionResp != null && retentionResp.retention() != null) {
            builder.retentionMode(retentionResp.retention().modeAsString());
            builder.retainUntilDate(retentionResp.retention().retainUntilDate());
        }

        // Recupero legal hold (se presente)
        GetObjectLegalHoldResponse legalHoldInfo = S3Utils.getLegalHoldInfo(s3, bucketInfo);

        if (legalHoldInfo != null && legalHoldInfo.legalHold() != null) {
            builder.legalHoldEnabled(legalHoldInfo.legalHold().statusAsString().equals("ON"));
        }

        // Recupero il contenuto
        InputStream content = S3Utils.getFileStream(s3, bucketInfo);
        builder.content(content);

        return builder.build();
    }

    private void logPollingSummary(PollingSpecification spec, BucketUrl bucket, Instant center, boolean found,
                                   int attempts, int maxAttempts, int analyzedFiles,
                                   Instant windowStart, Instant windowEnd, Instant pollingStart) {
        var LOG_TS_FORMAT = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss").withZone(ZoneOffset.UTC);
        long elapsedSeconds = Duration.between(pollingStart, Instant.now()).toSeconds();
        String window = windowStart == null
                ? "nessuna (polling non eseguito)"
                : "%s → %s (±%d s)".formatted(LOG_TS_FORMAT.format(windowStart), LOG_TS_FORMAT.format(windowEnd),
                Duration.between(center, windowEnd).toSeconds());

        log.info(
                """
                S3 polling terminato (UTC)
                  esito            : {}
                  file atteso      : {}
                  bucket           : {}
                  tentativi        : {} di {}
                  file analizzati  : {}
                  ultima finestra  : {}
                  center           : {}
                  durata           : {} s (timeout {} s, intervallo {} s)
                """,
                found ? "TROVATO" : "NON TROVATO",
                spec.getFileInfo().type(),
                bucket.fullPath(),
                attempts, maxAttempts,
                analyzedFiles,
                window,
                LOG_TS_FORMAT.format(center),
                elapsedSeconds, spec.getTimeoutMs() / 1000, spec.getPollIntervalMs() / 1000
        );
    }

    private void logTimeWindow(PollingSpecification spec, long windowEnlargementSeconds) {
        var LOG_TS_FORMAT = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss").withZone(ZoneOffset.UTC);
        Instant center = ArchivingUtils.parse(spec.getCenterTimestamp());

        long totalDelta = spec.getDeltaSeconds() + windowEnlargementSeconds;

        Instant start = center.minusSeconds(totalDelta);
        Instant end = center.plusSeconds(totalDelta);

        log.info(
                """
                S3 polling window for next attempt (UTC)
                  interval : {} → {}
                  center   : {}
                  window   : ±{} min ({} s)
                """,
                LOG_TS_FORMAT.format(start),
                LOG_TS_FORMAT.format(end),
                LOG_TS_FORMAT.format(center),
                totalDelta / 60,
                totalDelta
        );
    }

}
