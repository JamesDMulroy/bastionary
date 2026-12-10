**MULTI-REGION Setup**
================

### Region Map

* **Regions**: `us`, `eu`, `au`
* **Region Names**: `us => 'US'`, `eu => 'EU'`, `au => 'AU'`

### Latency Targets

| Region | Target |
| --- | --- |
| us | 50 |
| eu | 100 |
| au | 150 |

### Replication

| Source Region | Dest Region |
| --- | --- |
| us -> eu | eu |
| eu -> us | us |
| us -> au | au |
| au -> us | us |
| eu -> au | au |
| au -> eu | eu |

### Failover

| Source Region | Dest Region | Failover Priority |
| --- | --- | --- |
| us -> eu | eu | 1 |
| eu -> us | us | 1 |
| us -> au | au | 1 |
| au -> us | us | 1 |
| eu -> au | au | 1 |
| au -> eu | eu | 1 |

### Regulatory Residency

| Region | Residency Type |
| --- | --- |
| us | us-residency |
| eu | eu-residency |
| au | au-residency |

Note: The residency types are placeholders and should be replaced with actual residency types as per your requirements.
