from typing import Dict, List, Literal
from uuid import UUID

from pydantic import BaseModel


class JWTHeaderEntra(BaseModel):
    typ: Literal["JWT"]
    alg: str
    # x5t: str
    kid: str


class JWTHeaderLocal(BaseModel):
    typ: Literal["JWT"]
    alg: str


class JWKSKey(BaseModel):
    kty: Literal["RSA"]  # Key Type – muss "RSA" sein
    use: Literal["sig"]  # Verwendung – muss "sig" sein
    kid: str  # Key ID
    x5t: str  # X.509 Thumbprint
    n: str  # Modulus (Base64-URL)
    e: str  # Exponent
    x5c: List[str]  # X.509 Certificate Chain
    #    cloud_instance_name: str                      # Zusatzinfo von Microsoft
    issuer: str  # URL der ausstellenden Stelle


# getToken gibt ein Dict von Keys zurück damit diese per lookup geholt werden können
class JWKSKeyList(BaseModel):
    keys: Dict[str, JWKSKey]


# Base token, valid for Entra and local token
class JWTTokenBase(BaseModel):
    aud: str
    # sub: str
    exp: int  # Expiration Time (timestamp)
    iss: str
    oid: UUID  # Object ID (typically a GUID)

    preferred_username: str
    name: str  # Full Name

    # only present in Entra access tokens (scp: delegated, roles: application),
    # used to tell them apart from ID tokens
    scp: str | None = None
    roles: list[str] | None = None
