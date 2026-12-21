package it.pagopa.pn.cucumber.utils.notificationsearch;

import it.pagopa.pn.client.b2b.generated.openapi.clients.external.generate.model.external.bff.pa.recipient.BffLegalNotificationSearchRow;
import it.pagopa.pn.client.b2b.generated.openapi.clients.external.generate.model.external.bff.pa.recipient.BffLegalNotificationsResponse;
import it.pagopa.pn.client.b2b.pa.domain.Destinatario;
import it.pagopa.pn.client.b2b.pa.generated.openapi.clients.externalb2bpa.model.FullSentNotificationV29;
import it.pagopa.pn.client.b2b.pa.provider.DestinatarioRegistry;
import it.pagopa.pn.client.b2b.pa.service.IPnWebPaClient;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.*;
import java.util.function.Function;
import it.pagopa.pn.client.b2b.generated.openapi.clients.external.generate.model.external.bff.pa.recipient.NotificationStatusV26;

    @Slf4j
    @Service
    public class OldNotificationSearchService {

        private static final String KEY_PA = "pa mittente";
        private static final String KEY_MULTIDEST = "multidestinatario";
        private static final String KEY_STATO = "stato finale";
        private static final String KEY_INTERVALLO = "intervallo di tempo di invio";
        private static final String KEY_DESTINATARIO = "destinatario";
        private static final String KEY_ALLEGATI = "con allegati";
        private static final String KEY_VISUALIZZATA = "visualizzata";

        private static final int PAGE_SIZE = 50;
        private static final int MAX_PAGES = 10;

        private static final Set<String> ALLOWED_KEYS = Set.of(KEY_PA, KEY_MULTIDEST, KEY_STATO, KEY_INTERVALLO, KEY_DESTINATARIO, KEY_ALLEGATI, KEY_VISUALIZZATA);

        private static final Set<String> VIEWED_CATEGORIES =
                Set.of("NOTIFICATION_VIEWED", "NOTIFICATION_VIEWED_CREATION_REQUEST");

        /** Criteri di ricerca. I Boolean a null significano "nessun filtro". */
        public record SearchCriteria(String paName, String status, int minDays, int maxDays,
                                     String recipientTaxId, Boolean multiDest,
                                     Boolean withAttachments, Boolean viewed) {

            public SearchCriteria {
                int min = Math.min(minDays, maxDays);
                int max = Math.max(minDays, maxDays);
                minDays = min;
                maxDays = max;
                status = status.trim().toUpperCase();
            }

            @Override
            public String toString() {
                return "pa=" + paName + ", stato=" + status + ", giorni=" + minDays + "-" + maxDays
                        + ", taxId=" + recipientTaxId + ", multidest=" + multiDest
                        + ", allegati=" + withAttachments + ", visualizzata=" + viewed;
            }
        }

        private final IPnWebPaClient webPaClient;
        private final DestinatarioRegistry destinatarioRegistry;

        public OldNotificationSearchService(IPnWebPaClient webPaClient, DestinatarioRegistry destinatarioRegistry) {
            this.webPaClient = webPaClient;
            this.destinatarioRegistry = destinatarioRegistry;
        }

        // ---------- costruzione criteri ----------

        /** Converte la tabella dello step in criteri, validando le chiavi. */
        public SearchCriteria parseCriteria(Map<String, String> table) {
            Map<String, String> criteria = new HashMap<>();
            table.forEach((k, v) -> criteria.put(k.trim().toLowerCase(), v == null ? null : v.trim()));

            Set<String> unknown = new HashSet<>(criteria.keySet());
            unknown.removeAll(ALLOWED_KEYS);
            if (!unknown.isEmpty()) {
                throw new IllegalArgumentException("Chiavi non riconosciute: " + unknown + " - ammesse: " + ALLOWED_KEYS);
            }

            String[] interval = required(criteria, KEY_INTERVALLO).split("-");
            if (interval.length != 2) {
                throw new IllegalArgumentException("Intervallo non valido, formato atteso 'min-max': " + criteria.get(KEY_INTERVALLO));
            }

            String recipientName = required(criteria, KEY_DESTINATARIO);
            Destinatario recipient = destinatarioRegistry.destinatario(recipientName);
            if (recipient == null || recipient.getTaxId() == null || recipient.getTaxId().isBlank()) {
                throw new IllegalArgumentException("Destinatario non riconosciuto: " + recipientName);
            }

            return new SearchCriteria(
                    required(criteria, KEY_PA),
                    required(criteria, KEY_STATO),
                    Integer.parseInt(interval[0].trim()),
                    Integer.parseInt(interval[1].trim()),
                    recipient.getTaxId(),
                    yesNo(criteria.get(KEY_MULTIDEST)),
                    yesNo(criteria.get(KEY_ALLEGATI)),
                    yesNo(criteria.get(KEY_VISUALIZZATA)));
        }
        // ---------- ricerca ----------

        /**
         * Cerca la prima notifica che soddisfa i criteri.
         *
         * Esempio di utilizzo:
         *
         * Given recupero lato web di una notifica con le seguenti caratteristiche:
         *       | PA mittente                  | Comune_Multi       |
         *       | multidestinatario            | NO                 |
         *       | stato finale                 | RETURNED_TO_SENDER |
         *       | Intervallo di tempo di invio | 120-200            |
         *       | destinatario                 | Mario Cucumber     |
         *       | con allegati                 | NO                 |
         *       | visualizzata                 | NO                 |
         *
         *@param detailLoader carica il dettaglio dato lo IUN (es. getSentNotificationLastVersionByIun)
         */
        public Optional<FullSentNotificationV29> findOldNotification(SearchCriteria c,
                                                                     Function<String, FullSentNotificationV29> detailLoader) {
            OffsetDateTime today = OffsetDateTime.now(ZoneOffset.UTC);
            OffsetDateTime from = today.minusDays(c.maxDays());
            OffsetDateTime to = today.minusDays(c.minDays());
            String taxId = c.recipientTaxId();
            NotificationStatusV26 status = NotificationStatusV26.valueOf(c.status());

            log.info("[RICERCA NOTIFICA] criteri: [{}] - finestra di invio: {} -> {}", c, from, to);

            String nextPagesKey = null;
            int page = 0;
            int total = 0;
            int byRecipient = 0;
            int byAttachments = 0;
            int byViewed = 0;

            do {
                page++;
                BffLegalNotificationsResponse response = webPaClient.searchSentNotification(
                        from, to, taxId, status, null, null, PAGE_SIZE, nextPagesKey);

                if (response == null) {
                    log.info("[RICERCA NOTIFICA] pagina {}: risposta nulla, ricerca interrotta", page);
                    break;
                }
                List<BffLegalNotificationSearchRow> rows =
                        response.getResultsPage() == null ? List.of() : response.getResultsPage();

                if (rows.isEmpty()) {
                    log.info("[RICERCA NOTIFICA] pagina {}: nessuna notifica restituita (moreResult: {})",
                            page, response.getMoreResult());
                }

                total += rows.size();
                log.info("[RICERCA NOTIFICA] pagina {}: notifiche restituite: {} - IUN: {}",
                        page, rows.size(), rows.stream().map(BffLegalNotificationSearchRow::getIun).toList());

                for (BffLegalNotificationSearchRow row : rows) {
                    List<String> recipients = row.getRecipients();

                    if (recipients == null || !recipients.contains(taxId)
                            || !matches(c.multiDest(), recipients.size() > 1)) {
                        byRecipient++;
                        log.info("[RICERCA NOTIFICA] IUN {} scartato - destinatari {} non compatibili (multidest richiesto: {})",
                                row.getIun(), recipients, c.multiDest());
                        continue;
                    }
                    FullSentNotificationV29 fsn = detailLoader.apply(row.getIun());
                    boolean documentsAvailable = Boolean.TRUE.equals(fsn.getDocumentsAvailable());
                    boolean viewed = isViewed(fsn);

                    if (!matches(c.withAttachments(), documentsAvailable)) {
                        byAttachments++;
                        log.info("[RICERCA NOTIFICA] IUN {} scartato - allegati disponibili: {} (richiesto: {})",
                                fsn.getIun(), documentsAvailable, c.withAttachments());
                        continue;
                    }
                    if (!matches(c.viewed(), viewed)) {
                        byViewed++;
                        log.info("[RICERCA NOTIFICA] IUN {} scartato - visualizzata: {} (richiesto: {})",
                                fsn.getIun(), viewed, c.viewed());
                        continue;
                    }

                    log.info("[RICERCA NOTIFICA] IUN {} selezionato (pagina {}) - destinatari: {}, allegati disponibili: {}, visualizzata: {}",
                            fsn.getIun(), page, recipients, documentsAvailable, viewed);
                    logSummary(page, total, byRecipient, byAttachments, byViewed);
                    return Optional.of(fsn);
                }

                nextPagesKey = nextPageKey(response);
            } while (nextPagesKey != null && page < MAX_PAGES);

            if (nextPagesKey != null) {
                log.info("[RICERCA NOTIFICA] raggiunto il limite di {} pagine: ci sono altre notifiche non esaminate", MAX_PAGES);
            }
            log.info("[RICERCA NOTIFICA] nessuna notifica soddisfa i criteri");
            logSummary(page, total, byRecipient, byAttachments, byViewed);
            return Optional.empty();
        }

        /** Chiave della pagina successiva, oppure null se non ci sono altre pagine. */
        private static String nextPageKey(BffLegalNotificationsResponse response) {
            if (!Boolean.TRUE.equals(response.getMoreResult())) {
                return null;
            }
            List<String> keys = response.getNextPagesKey();
            return (keys == null || keys.isEmpty()) ? null : keys.get(0);
        }

        private void logSummary(int pages, int total, int byRecipient, int byAttachments, int byViewed) {
            log.info("[RICERCA NOTIFICA] riepilogo - pagine lette: {}, notifiche esaminate: {}, scartate per destinatari: {}, per allegati: {}, per visualizzazione: {}",
                    pages, total, byRecipient, byAttachments, byViewed);
        }

        public boolean isViewed(FullSentNotificationV29 fsn) {
            return fsn.getTimeline() != null && fsn.getTimeline().stream()
                    .anyMatch(e -> e.getCategory() != null
                            && VIEWED_CATEGORIES.contains(String.valueOf(e.getCategory())));
        }

        // ---------- utility ----------

        private static boolean matches(Boolean expected, boolean actual) {
            return expected == null || expected == actual;
        }

        private static String required(Map<String, String> criteria, String key) {
            String value = criteria.get(key);
            if (value == null || value.isBlank()) {
                throw new IllegalArgumentException("Campo obbligatorio mancante: " + key);
            }
            return value;
        }

        /** null o vuoto = nessun filtro */
        private static Boolean yesNo(String value) {
            if (value == null || value.isBlank()) {
                return null;
            }
            return switch (value.toUpperCase()) {
                case "SI", "SÌ" -> true;
                case "NO" -> false;
                default -> throw new IllegalArgumentException("Valore SI/NO non valido: " + value);
            };
        }


    }

