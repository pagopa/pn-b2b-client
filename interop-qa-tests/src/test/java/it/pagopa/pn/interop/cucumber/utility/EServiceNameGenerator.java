package it.pagopa.pn.interop.cucumber.utility;

import java.util.concurrent.ThreadLocalRandom;

/**
 * Synthetic e-service names must not contain long numeric strings: the personal-data
 * validator can mistake a random integer for a phone number, card or VAT number.
 * Do not use this helper to rewrite literal inputs of negative validation scenarios.
 */
public final class EServiceNameGenerator {
    private static final int RANDOM_SUFFIX_LENGTH = 16;

    private EServiceNameGenerator() {
    }

    /**
     * Encodes all 32 bits of the scenario seed as eight letters (a-p).
     * The fixed length preserves a stable, collision-free token for name filters.
     */
    public static String seedToken(int seed) {
        char[] token = new char[8];
        for (int i = token.length - 1; i >= 0; i--) {
            token[i] = (char) ('a' + (seed & 0xF));
            seed >>>= 4;
        }
        return new String(token);
    }

    public static String randomName(String prefix) {
        return prefix + "-" + randomLetters(RANDOM_SUFFIX_LENGTH);
    }

    /** Returns exactly length ASCII letters, including for boundary-length tests. */
    public static String randomLetters(int length) {
        char[] result = new char[length];
        ThreadLocalRandom random = ThreadLocalRandom.current();
        for (int i = 0; i < result.length; i++) {
            result[i] = (char) ('a' + random.nextInt(26));
        }
        return new String(result);
    }
}
