package it.pagopa.pn.interop.cucumber.steps.voucher;

import com.nimbusds.jwt.JWTClaimsSet;
import com.nimbusds.jwt.SignedJWT;
import it.pagopa.interop.authorization.enums.KmsKeyRole;
import it.pagopa.interop.authorization.service.utils.KmsKeyResolver;
import java.text.ParseException;
import java.util.Base64;
import software.amazon.awssdk.core.SdkBytes;
import software.amazon.awssdk.core.exception.SdkException;
import software.amazon.awssdk.services.kms.KmsClient;
import software.amazon.awssdk.services.kms.model.KmsInvalidSignatureException;
import software.amazon.awssdk.services.kms.model.MessageType;
import software.amazon.awssdk.services.kms.model.VerifyRequest;
import software.amazon.awssdk.services.kms.model.VerifyResponse;

/** Verifies an issued voucher against the key selected independently of the JWT header. */
record KmsVoucherSignatureVerifier(KmsClient kmsClient, KmsKeyResolver keyResolver) {

    JWTClaimsSet verify(String accessToken, KmsKeyRole role, String environment) {
        if (accessToken == null || accessToken.isBlank()) {
            throw new AssertionError("La risposta non contiene un access_token");
        }

        SignedJWT jwt;
        JWTClaimsSet claims;
        byte[] signature;
        try {
            jwt = SignedJWT.parse(accessToken);
            claims = jwt.getJWTClaimsSet();
            signature = Base64.getUrlDecoder().decode(jwt.getSignature().toString());
        } catch (ParseException | IllegalArgumentException e) {
            throw new AssertionError("L'access_token non e' un JWT firmato valido");
        }
        if (signature.length == 0) {
            throw new AssertionError("La firma dell'access_token e' assente");
        }

        var key = keyResolver.resolve(role, environment);
        if (!key.jwtAlgorithm().equals(jwt.getHeader().getAlgorithm().getName())) {
            throw new AssertionError("L'algoritmo dell'access_token deve essere " + key.jwtAlgorithm());
        }
        String invalidSignature = "La firma dell'access_token non corrisponde alla chiave " + key.alias();
        VerifyResponse response;
        try {
            response = kmsClient.verify(VerifyRequest.builder()
                    .keyId(key.kmsKeyId())
                    .signingAlgorithm(key.kmsAlgorithm())
                    .messageType(MessageType.RAW)
                    .message(SdkBytes.fromByteArray(jwt.getSigningInput()))
                    .signature(SdkBytes.fromByteArray(signature))
                    .build());
        } catch (KmsInvalidSignatureException e) {
            throw new AssertionError(invalidSignature);
        } catch (SdkException e) {
            throw new IllegalStateException("kms:Verify non riuscito per " + key.alias(), e);
        }
        if (response == null || response.signatureValid() == null) {
            throw new IllegalStateException("kms:Verify non ha restituito un esito per " + key.alias());
        }
        if (!response.signatureValid()) {
            throw new AssertionError(invalidSignature);
        }
        return claims;
    }
}
