package it.pagopa.pn.interop.cucumber.steps.datapreparationservice;

import it.pagopa.interop.generated.openapi.clients.bff.model.*;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.function.Function;

/**
 * Compares a successful descriptor PUT's payload with its observable read-model fields.
 * Response-only and omitted optional fields are not part of this consistency check.
 */
final class DescriptorUpdateConsistency {

    private DescriptorUpdateConsistency() {
    }

    static List<String> differences(UpdateEServiceDescriptorSeed expected, ProducerEServiceDescriptor actual) {
        List<String> differences = new ArrayList<>();
        if (actual == null) {
            differences.add("descriptor not visible");
            return differences;
        }

        compare(differences, "audience", frequencies(expected.getAudience(), Function.identity()),
                frequencies(actual.getAudience(), Function.identity()));
        compare(differences, "dailyCallsPerConsumer", expected.getDailyCallsPerConsumer(), actual.getDailyCallsPerConsumer());
        compare(differences, "dailyCallsTotal", expected.getDailyCallsTotal(), actual.getDailyCallsTotal());
        compare(differences, "agreementApprovalPolicy", expected.getAgreementApprovalPolicy(), actual.getAgreementApprovalPolicy());
        compare(differences, "voucherLifespan", expected.getVoucherLifespan(), actual.getVoucherLifespan());
        compareIfPresent(differences, "description", expected.getDescription(), actual.getDescription());
        compareIfPresent(differences, "asyncExchangeProperties", expected.getAsyncExchangeProperties(),
                actual.getAsyncExchangeProperties());
        compareAttributes(differences, expected.getAttributes(), actual.getAttributes());
        return differences;
    }

    static List<String> differences(UpdateEServiceDescriptorTemplateInstanceSeed expected,
            ProducerEServiceDescriptor actual) {
        List<String> differences = new ArrayList<>();
        if (actual == null) {
            differences.add("descriptor not visible");
            return differences;
        }

        compare(differences, "audience", frequencies(expected.getAudience(), Function.identity()),
                frequencies(actual.getAudience(), Function.identity()));
        compare(differences, "dailyCallsPerConsumer", expected.getDailyCallsPerConsumer(), actual.getDailyCallsPerConsumer());
        compare(differences, "dailyCallsTotal", expected.getDailyCallsTotal(), actual.getDailyCallsTotal());
        compare(differences, "agreementApprovalPolicy", expected.getAgreementApprovalPolicy(), actual.getAgreementApprovalPolicy());
        compareAttributes(differences, expected.getAttributes(), actual.getAttributes());

        // The instance seed can only override these three async properties.
        // confirmation, bulk, voucherLifespan and other inherited fields are not sent in this PUT.
        AsyncExchangePropertiesInstanceSeed expectedAsync = expected.getAsyncExchangeProperties();
        AsyncExchangeProperties actualAsync = actual.getAsyncExchangeProperties();
        if (expectedAsync != null) {
            compareIfPresent(differences, "asyncExchangeProperties.responseTime", expectedAsync.getResponseTime(),
                    actualAsync == null ? null : actualAsync.getResponseTime());
            compareIfPresent(differences, "asyncExchangeProperties.resourceAvailableTime", expectedAsync.getResourceAvailableTime(),
                    actualAsync == null ? null : actualAsync.getResourceAvailableTime());
            compareIfPresent(differences, "asyncExchangeProperties.maxResultSet", expectedAsync.getMaxResultSet(),
                    actualAsync == null ? null : actualAsync.getMaxResultSet());
        }
        return differences;
    }

    private static void compareAttributes(List<String> differences, DescriptorAttributesSeed expected,
            DescriptorAttributes actual) {
        if (expected == null) {
            return; // Template instances can inherit attributes instead of updating them.
        }
        if (actual == null) {
            differences.add("attributes");
            return;
        }

        compare(differences, "attributes.certified",
                attributeGroups(expected.getCertified(), Function.identity()),
                attributeGroups(actual.getCertified(), DescriptorUpdateConsistency::toSeed));
        compare(differences, "attributes.declared",
                attributeGroups(expected.getDeclared(), Function.identity()),
                attributeGroups(actual.getDeclared(), DescriptorUpdateConsistency::toSeed));
        compare(differences, "attributes.verified",
                attributeGroups(expected.getVerified(), Function.identity()),
                attributeGroups(actual.getVerified(), DescriptorUpdateConsistency::toSeed));
    }

    private static DescriptorAttributeSeed toSeed(DescriptorAttribute attribute) {
        return new DescriptorAttributeSeed()
                .id(attribute.getId())
                .explicitAttributeVerification(attribute.getExplicitAttributeVerification())
                .dailyCallsPerConsumer(attribute.getDailyCallsPerConsumer())
                .discreteConfig(attribute.getDiscreteConfig());
    }

    // Preserve group boundaries and multiplicity, but not the order of logically equivalent groups
    // or of their attributes. Never flatten groups: that would change the attribute requirements.
    private static <T> Map<Map<DescriptorAttributeSeed, Integer>, Integer> attributeGroups(
            List<List<T>> groups, Function<T, DescriptorAttributeSeed> projection) {
        return frequencies(groups, group -> frequencies(group, projection));
    }

    private static <T, R> Map<R, Integer> frequencies(List<T> values, Function<T, R> projection) {
        if (values == null) {
            return null;
        }
        Map<R, Integer> frequencies = new HashMap<>();
        for (T value : values) {
            frequencies.merge(value == null ? null : projection.apply(value), 1, Integer::sum);
        }
        return frequencies;
    }

    private static void compare(List<String> differences, String field, Object expected, Object actual) {
        if (!Objects.equals(expected, actual)) {
            differences.add(field);
        }
    }

    private static void compareIfPresent(List<String> differences, String field, Object expected, Object actual) {
        if (expected != null) {
            compare(differences, field, expected, actual);
        }
    }
}
