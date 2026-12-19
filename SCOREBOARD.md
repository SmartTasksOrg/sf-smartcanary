# SmartCanary scoreboard

Backend: fpylll  |  secure passed 2/2  |  weak flagged 3/3

| construction | expected | weakness | b1_out | spike | r | verdict |
| --- | --- | --- | --- | --- | --- | --- |
| qary secure (ML-KEM style, bits=20) | secure | 0.39 | -0.5 | 41 | 0.52 | **pass** |
| qary secure (bits=30) | secure | 0.46 | +0.6 | 35 | 0.53 | **pass** |
| NTRU normal q=257 | ref | 22.52 | +67.6 | 41 | 0.57 | **FLAG** |
| NTRU overstretched q=2^14 | weak | 47.21 | +141.6 | 234 | 0.56 | **FLAG** |
| uSVP large gap (planted) | weak | 407.93 | +1223.8 | 1 | degen | **FLAG** |
| uSVP sparse secret | weak | 363.91 | +1091.7 | 1 | degen | **FLAG** |

A *pass* means no exploitable structure was found; it is NOT a proof of security. A *FLAG* means the instance deviates from rigidity (overstretched parameters, a structured or sparse secret, a biased RNG, or a planted shortcut) and should be investigated.
