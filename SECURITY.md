# Security policy

## What this tool is
SmartCanary is a **weakness canary / distinguisher**. It flags lattice instances that deviate from rigidity
(overstretched parameters, structured/sparse secrets, biased RNG, planted shortcuts). It does **not** break
secure schemes, and a passing score is **not** a proof of security.

## Responsible disclosure
If SmartCanary helps you find a real weakness in a deployed or standardized scheme, please disclose responsibly:
notify the scheme's designers, and for NIST PQC schemes coordinate with the NIST PQC mailing list, before public
release. Do not publish a working exploit against third-party systems.

## Reporting issues in SmartCanary itself
Open a private security advisory on the repository, or email the maintainers. Please do not file public issues for
vulnerabilities in the tool.
