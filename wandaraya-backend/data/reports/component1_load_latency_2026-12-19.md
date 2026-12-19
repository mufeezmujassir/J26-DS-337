# Component 1 Load and Latency Check

Date: 2026-12-19  
Endpoint: `POST /api/v1/recommendations/content-based`  
Requests: 20 sequential valid requests

## Result

- Successful responses: **20/20 (`200 OK`)**
- Recommendation count verified: **5**
- Approximate mean latency: **106 ms**
- Approximate p95 latency: **114 ms**
- Maximum observed latency: **201 ms** (first request after warm-up)
- Subsequent requests were approximately **86–114 ms**.

The BAAI/bge-large-en-v1.5 model was repaired and loaded successfully at 1,024 dimensions before this test.
