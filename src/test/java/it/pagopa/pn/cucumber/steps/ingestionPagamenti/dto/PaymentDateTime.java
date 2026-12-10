package it.pagopa.pn.cucumber.steps.ingestionPagamenti.dto;

import java.time.Instant;
import java.time.LocalDateTime;
import java.time.MonthDay;
import java.time.ZoneId;
import java.time.ZonedDateTime;
import java.time.format.DateTimeFormatter;
import java.time.temporal.ChronoUnit;
import java.util.Arrays;
import java.util.function.Supplier;

/**
 * Data di pagamento di un evento pagoPA: l'istante che SEND deve registrare e il testo con cui viene pubblicato.
 */
public record PaymentDateTime(Instant instant, String text) {

    private static final ZoneId ROME = ZoneId.of("Europe/Rome");
    private static final DateTimeFormatter SECONDS = DateTimeFormatter.ofPattern("uuuu-MM-dd'T'HH:mm:ss");
    private static final int DEFAULT_DECIMALS = 6;
    // Cifre tutte diverse da zero: una precisione persa o arrotondata cambia l'istante registrato
    private static final String FRACTION_DIGITS = "939137251";
    private static final MonthDay STANDARD_TIME_DAY = MonthDay.of(1, 15);
    private static final MonthDay SUMMER_TIME_DAY = MonthDay.of(7, 15);
    private static final int TEN_O_CLOCK = 10;

    /**
     * Ora attuale di Roma senza offset, troncata al secondo, con 6 decimali.
     */
    public static PaymentDateTime now() {
        return romeLocal(Instant.now().truncatedTo(ChronoUnit.SECONDS), DEFAULT_DECIMALS);
    }

    /**
     * Ora attuale di Roma senza offset, al microsecondo: rende l'evento riconoscibile dalla sola data.
     */
    public static PaymentDateTime nowToTheMicrosecond() {
        return romeLocal(Instant.now().truncatedTo(ChronoUnit.MICROS), DEFAULT_DECIMALS);
    }

    /**
     * Ora attuale di Roma senza offset, con il numero di decimali indicato.
     */
    public static PaymentDateTime nowWithDecimals(int decimals) {
        return romeLocal(nowWithFraction(decimals), decimals);
    }

    /**
     * Variante della data di pagamento corrispondente all'etichetta usata negli scenari.
     */
    public static PaymentDateTime fromLabel(String label) {
        return Arrays.stream(Variant.values())
                .filter(variant -> variant.label.equalsIgnoreCase(label))
                .findFirst()
                .map(variant -> variant.factory.get())
                .orElseThrow(() -> new IllegalArgumentException("Formato della data di pagamento non gestito: " + label));
    }

    private static PaymentDateTime romeLocal(Instant instant, int decimals) {
        return new PaymentDateTime(instant, format(instant.atZone(ROME).toLocalDateTime(), decimals));
    }

    /**
     * Le 10:00 di Roma dell'ultima occorrenza passata del giorno indicato: gennaio è in ora solare, luglio in ora legale.
     */
    private static PaymentDateTime lastOccurrenceOf(MonthDay day) {
        ZonedDateTime now = ZonedDateTime.now(ROME);
        ZonedDateTime candidate = day.atYear(now.getYear()).atTime(TEN_O_CLOCK, 0).atZone(ROME);
        ZonedDateTime date = candidate.isBefore(now) ? candidate : candidate.minusYears(1);
        return romeLocal(date.toInstant(), DEFAULT_DECIMALS);
    }

    private static Instant nowWithFraction(int decimals) {
        Instant seconds = Instant.now().truncatedTo(ChronoUnit.SECONDS);
        if (decimals == 0) {
            return seconds;
        }
        String fraction = FRACTION_DIGITS.substring(0, decimals);
        long nanos = Long.parseLong(String.format("%-9s", fraction).replace(' ', '0'));
        return seconds.plusNanos(nanos);
    }

    private static String format(LocalDateTime dateTime, int decimals) {
        String text = SECONDS.format(dateTime);
        if (decimals == 0) {
            return text;
        }
        String nanos = String.format("%09d", dateTime.getNano());
        return text + "." + nanos.substring(0, decimals);
    }

    private enum Variant {
        STANDARD_TIME("in ora solare", () -> lastOccurrenceOf(STANDARD_TIME_DAY)),
        SUMMER_TIME("in ora legale", () -> lastOccurrenceOf(SUMMER_TIME_DAY));

        private final String label;
        private final Supplier<PaymentDateTime> factory;

        Variant(String label, Supplier<PaymentDateTime> factory) {
            this.label = label;
            this.factory = factory;
        }
    }
}
