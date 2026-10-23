"""Sign and verify document bytes using ECDSA with SHA-256 and DER signatures."""

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec


def sign_bytes(
    private_key: ec.EllipticCurvePrivateKey, document_bytes: bytes
) -> bytes:
    """Sign the bytes and return a DER-encoded ECDSA signature.
    """
    if not isinstance(private_key, ec.EllipticCurvePrivateKey):
        raise TypeError("Private key must be an ECDSA private key.")
    if not isinstance(document_bytes, bytes):
        raise TypeError("Document must be bytes.")
    return private_key.sign(document_bytes, ec.ECDSA(hashes.SHA256()))


def verify_bytes(
    public_key: ec.EllipticCurvePublicKey,
    document_bytes: bytes,
    signature: bytes,
) -> bool:
    """Return False for invalid signatures, including malformed DER.
    """
    if not isinstance(public_key, ec.EllipticCurvePublicKey):
        raise TypeError("Public key must be an ECDSA public key.")
    if not isinstance(document_bytes, bytes):
        raise TypeError("Document must be bytes.")
    if not isinstance(signature, bytes):
        raise TypeError("Signature must be bytes.")
    try:
        public_key.verify(signature, document_bytes, ec.ECDSA(hashes.SHA256()))
    except InvalidSignature:
        return False
    return True
