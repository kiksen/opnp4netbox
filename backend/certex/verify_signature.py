"""Beispiel: Prüfung der PnP device-auth challenge-response gegen das SUDI-Zertifikat.

Das Gerät signiert die gesendete <challenge-request> mit seinem SUDI-Private-Key
(encryption-method=RSA, hashing-method=SHA256 -> RSA PKCS#1 v1.5 mit SHA-256).
Wir prüfen die Signatur mit dem Public Key aus dem mitgelieferten SUDI-Zertifikat.
"""

import base64

from cryptography import x509
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding

# Challenge, die im device_auth Request gesendet wurde (work_rendering.py: jinja_data["challange"])
CHALLENGE = "TestMessage"

# <challenge-response> (Base64 der RSA-Signatur)
CHALLENGE_RESPONSE = (
    "mWs+9awwzlCQgEUvKjgquMKXsXwC2Cpo7y5w0zgqIMz5NBHoELtxNFQ2i6KHMrKiq1bBbCAj6UcNdNWB8CSXedjjqOaq6KumNW3zLLji3uAo19JqT6K+YmL8IS8u8fg06b7u03X9wMIL/sJ1B/FDMcJ/vzUQUz2mSBwHocWPjmdnaqa/DPoiGVqmZLSohFWHZRfESKLnRl8gYJOCQl8pE+EdzBjQHZTMQSMLrZJ/SGHLiELuIT5bttU4g088HcQB+xve0wtU2tJnsW+UE04m36wobaFuujLswiSWgP5VVthB71Sgp+k0gqoiWVsEWyLgA3xaAxfOYdihFUZe7gbnJw=="
)

# <sudi-cert> (Base64 eines PEM-Zertifikats -> doppelt kodiert)
SUDI_CERT = (
    "LS0tLS1CRUdJTiBDRVJUSUZJQ0FURS0tLS0tCk1JSUR6ekNDQXJlZ0F3SUJBZ0lLQjBZSllJbDRGd01USmpBTkJna3Foa2lHOXcwQkFRc0ZBREFuTVE0d0RBWUQKVlFRS0V3VkRhWE5qYnpFVk1CTUdBMVVFQXhNTVFVTlVNaUJUVlVSSklFTkJNQjRYRFRJeE1ESXhPVEl6TlRFMQpOVm9YRFRJNU1EVXhOREl3TWpVME1Wb3djekVzTUNvR0ExVUVCUk1qVUVsRU9sZFRMVU15T1RZd1ExZ3RPRkJECkxVd2dVMDQ2Ums5RE1qVXdPRXhIT1ZjeERqQU1CZ05WQkFvVEJVTnBjMk52TVJnd0ZnWURWUVFMRXc5QlExUXQKTWlCTWFYUmxJRk5WUkVreEdUQVhCZ05WQkFNVEVGZFRMVU15T1RZd1ExZ3RPRkJETFV3d2dnRWlNQTBHQ1NxRwpTSWIzRFFFQkFRVUFBNElCRHdBd2dnRUtBb0lCQVFDZThGejN5NS9wTE5tbU9hdUQ0NmVvSEhDdllrdzArMGI0ClkvUHRtVmlwbFdtTlNIa3h0M1ZuUDhKNjY2dW9VdmNjdHBhQUh3OCtvUTNkM1BtZkY1TEg2TXBlTGJxRFNrMDAKNlVuZDRCTmhNcmJFQld1RHZWWWtJUm50cWdPaUdWMk0wNXc5QjBTcW9FTnhnUHo0bzRlQzhta0p2VU85R1JDNQpTMzEwTHo4U01lRHhzUENvNW1sWmJRWTN4ZytEanpLMEUzTU5VUGFyUjl5Q1hieFYvVE9tdldKMFNuVCtoR2EwClB3RXdxN1Vva2xtYUxZUDJPYjJ4cFNwOTZoRjFxQnNMdjBseXdNL280Q3BYY1p3R2tEeURyUmlGZzlYSEJwT0gKaEhBR25obmhwdmttbEJuTUdHNnpQaytBeEx3alBqdVRUdDFxMXFwNjcvZEd5c1dDZlI2M0FnTUJBQUdqZ2JBdwpnYTB3RGdZRFZSMFBBUUgvQkFRREFnWGdNQXdHQTFVZEV3RUIvd1FDTUFBd0h3WURWUjBqQkJnd0ZvQVVTTmp4CjhjSncxVnU3ZkhNSms2KzR1REFEK0g4d1RRWURWUjBSQkVZd1JLQkNCZ2tyQmdFRUFRa1ZBZ09nTlJNelEyaHAKY0VsRVBWVlpTbE5UYkdNMFFWRldZMVpIYURGSlJrNXNZME5CWjAxNVFYaE9hbTk0VDFSdk1FNURRMk0xVm04OQpNQjBHQTFVZERnUVdCQlRGNERsalBFNUw5SWwzYm5vZFhkL2FnWGttV0RBTkJna3Foa2lHOXcwQkFRc0ZBQU9DCkFRRUFFZm5adE9STm5peUpieUdrM3dYMkRKRm5XNFdLTCtaMlpJZjhYQVN5NFRZMDA2TFdBQzBlSGI4emFFRksKL3JwaXowcmM2ZUJIYXRBUlp6TWtmSzNTU2wwY0t2cUp1RUFxTVJwem1yekkwSGJuNjNTNDFuS2dvekZDWDM2QQpiM0hZRUY2b2VGZUIwNlE1TlFpT1JSbUdFMzQzenZRN1U4SVVWR1h6cSs0VVFoOGIraEs1UVNVLy91am0zc3hDCjhmVWRUK1NiLzhFMG9jRXNYWWh3L0IwejloQmFOY1BFSUpZVGEvbUdLMGJkUUdPZy9GdHdhTkRobW1TcWQ1VFQKaEE1T3ZNYUkxSS8yNkxpWERmeDlkSVhZVStjbmhZS1VoaXlEMUdCZzZDdnFLNll0YzRNeVhSUlloVm1UU0pSeAo3RXhZbWJGelFTbnZFZHpqTFc4NmhCN0s1Zz09Ci0tLS0tRU5EIENFUlRJRklDQVRFLS0tLS0K"
)


def verify_challenge_response(challenge: str, challenge_response_b64: str, sudi_cert_b64: str) -> bool:
    cert_pem = base64.b64decode(sudi_cert_b64)
    cert = x509.load_pem_x509_certificate(cert_pem)
    signature = base64.b64decode(challenge_response_b64)

    print(f"Subject: {cert.subject.rfc4514_string()}")
    print(f"Issuer:  {cert.issuer.rfc4514_string()}")
    print(f"Gültig:  {cert.not_valid_before_utc} - {cert.not_valid_after_utc}")

    try:
        cert.public_key().verify(
            signature,
            challenge.encode(),
            padding.PKCS1v15(),
            hashes.SHA256(),
        )
    except InvalidSignature:
        return False
    return True


if __name__ == "__main__":
    ok = verify_challenge_response(CHALLENGE, CHALLENGE_RESPONSE, SUDI_CERT)
    print("Signatur gültig" if ok else "Signatur UNGÜLTIG")

    # Gegenprobe mit falscher Challenge
    bad = verify_challenge_response("FalscheMessage", CHALLENGE_RESPONSE, SUDI_CERT)
    print("Gegenprobe:", "gültig (?!)" if bad else "ungültig (erwartet)")
