import re

# lines of "show crypto pki trustpoints | inc Trustpoint": "Trustpoint opnp:"
RE_TRUSTPOINT = re.compile(r"^\s*Trustpoint\s+(\S+?):\s*$", re.MULTILINE)


def parse_trustpoints(text: str) -> list[str]:
    """
    Names of the trustpoints in the output of 'show crypto pki trustpoints'.
    Switch#show crypto pki trustpoints | inc Trustpoint
    Trustpoint CISCO_IDEVID_SUDI:
    Trustpoint CISCO_IDEVID_SUDI0:
    Trustpoint TP-self-signed-977988545:
    Trustpoint SLA-TrustPoint:
    Trustpoint opnp:
    Switch#

    """
    return RE_TRUSTPOINT.findall(text)
