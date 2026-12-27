import java.security.cert.CertificateFactory;
import java.util.Base64;

// Read only the public X.509 certificate. Never open the signing store.
class ExportPublic {
    public static void main(String[] args) throws Exception {
        var cert = CertificateFactory.getInstance("X.509").generateCertificate(System.in);
        var encoder = Base64.getMimeEncoder(64, new byte[]{10});
        System.out.print("-----BEGIN PUBLIC KEY-----\n"
            + encoder.encodeToString(cert.getPublicKey().getEncoded())
            + "\n-----END PUBLIC KEY-----\n");
    }
}
