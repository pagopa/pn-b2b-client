package it.pagopa.pn.cucumber.steps.delayer.utils;

import com.fasterxml.jackson.databind.JsonNode;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collection;
import java.util.List;
import java.util.Objects;
import java.util.stream.Collectors;
import java.util.stream.StreamSupport;

/**
 * Normalizzazione dei pool di prodotti (es. "890", "AR,RS", "890,AR,RS").
 * <p>
 * Il formato dell'attributo {@code products} e il separatore del pool nella pk ({@code AR,RS} oppure {@code AR#RS})
 * non sono ancora definiti: qui si accettano lista JSON, stringa con "," o "#" e si restituisce sempre
 * la forma canonica con prodotti ordinati lessicograficamente e separati da virgola.
 */
public final class DelayerPoolUtils {

    /** Pool unico dell'AS-IS: senza colonna products tutti i prodotti condividono la stessa capacità. */
    public static final String DEFAULT_POOL = "890,AR,RS";

    private DelayerPoolUtils() {
    }

    public static String normalizePool(Object products) {
        return String.join(",", toProductList(products));
    }

    public static List<String> toProductList(Object products) {
        if (products == null) {
            return List.of();
        }
        if (products instanceof JsonNode node) {
            if (node.isNull() || node.isMissingNode()) return List.of();
            if (node.isArray()) {
                return sortDistinct(StreamSupport.stream(node.spliterator(), false).map(JsonNode::asText).toList());
            }
            return toProductList(node.asText());
        }
        if (products instanceof Collection<?> collection) {
            return sortDistinct(collection.stream().filter(Objects::nonNull).map(Object::toString).toList());
        }
        return sortDistinct(Arrays.asList(products.toString().split("[,#]")));
    }

    public static boolean poolContains(Object products, String product) {
        return toProductList(products).contains(product == null ? null : product.trim());
    }

    private static List<String> sortDistinct(List<String> products) {
        return new ArrayList<>(products.stream()
                .map(String::trim)
                .filter(p -> !p.isEmpty())
                .distinct()
                .sorted()
                .collect(Collectors.toList()));
    }
}
