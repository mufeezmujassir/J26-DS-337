# WANDARAYA Component 2 – Sri Lankan Transit Data Sources Assessment

| Provider | Domain | Official Public Open API? | Auth / Format / Frequency | Coverage | Integration Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Lanka Metro Transit / LMT-GO** (`lankametro.lk`) | Metro Bus | No public open developer API documented | Requires formal API agreement / token | Western / Metro corridors | **BLOCKED_BY_API_ACCESS** (adapter ready; activates when authorized URL/key configured) |
| **Central Province Bus Live** (`tsa.cp.gov.lk/live_tracking/`) | Provincial Bus | No documented public REST/GTFS-RT API | Web portal only; scraping restricted endpoints prohibited | Central Province | **BLOCKED_BY_API_ACCESS** (adapter ready) |
| **Southern Province Bus (SP Bus)** | Provincial Bus | No public open API | Requires provincial transport authority authorization | Southern Province | **BLOCKED_BY_API_ACCESS** (adapter ready) |
| **National Transport Commission (NTC)** | National Inter-Provincial Bus | No public live GPS API (static fare PDF/CSV available) | Requires NTC institutional data-sharing agreement | Island-wide | **BLOCKED_BY_API_ACCESS** (adapter ready; static fares integrated via `bus_fares_clean.csv`) |
| **Sri Lanka Railways** (`eservices.railway.gov.lk`) | National Rail | No public real-time train GPS API | Seat-booking portal only; requires SLR feed authorization | Island-wide rail corridors | **BLOCKED_BY_API_ACCESS** (adapter ready; static corridors/fares integrated) |
| **RDMNS** (`rdmns.lk`) | Community Train Status | No public authorized REST API | Community web/app platform; requires explicit permission | Major rail lines | **BLOCKED_BY_API_ACCESS** (adapter ready) |

> **Zero-Fabrication Policy:** None of the restricted portals are scraped or reverse-engineered. Each adapter implements `TransitProviderInterface` and reports `BLOCKED_BY_API_ACCESS` until an authorized endpoint/API key is configured via environment variables (or a verified test/demo feed is supplied).
