# Phase 9F: HTTP Request Audit and Transport Retry Control

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Host:** Raspberry Pi (`pi@192.168.1.76`, `Linux pi 6.18.34+rpt-rpi-v8 aarch64`)  
**Project Working Directory:** `/home/pi/SciFair2026-27`  
**Execution Timestamp:** 2026-10-13T05:15:00Z (UTC)  
**Deliverable Path:** `audit/phase9f_transport_safety/http_request_and_retry_audit.md`  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Verdict:** **REQUEST HIERARCHY RESOLVED & TRANSPORT-LAYER POLICIES FORMALIZED**

---

## 1. Executive Summary

In Phase 9D and early Phase 9E reports, the prospective metadata collector was described as issuing *"at most one GET request per configured backend"* and *"exactly three total GET requests"*. 

An exhaustive offline inspection of `data/collect_prospective_metadata.py` and the installed `qiskit_ibm_runtime` SDK (v0.47.0) on the Raspberry Pi host reveals that this description **conflated high-level application operations with low-level HTTP transport requests**.

### Key Technical Findings:
1. **Actual HTTP Request Count Per Cycle:** A single execution cycle across three backends (`ibm_marrakesh`, `ibm_kingston`, `ibm_fez`) generates approximately **10 to 11 discrete HTTP requests**, not 3.
2. **Breakdown of HTTP Calls:**
   - Account / instance resolution during `QiskitRuntimeService()` initialization: $\sim 1\text{--}2$ HTTP requests.
   - For *each* configured backend ($3 \times$):
     - `service.backend(name)`: fetches backend configuration (`GET /backends/{name}/configuration`) = 1 request.
     - `backend.status()`: fetches operational status (`GET /backends/{name}/status`) = 1 request.
     - `backend.properties(refresh=True)`: fetches calibration data (`GET /backends/{name}/properties`) = 1 request.
3. **Transport-Layer Retry Behavior:** The underlying SDK transport class (`qiskit_ibm_runtime.api.session.RetrySession`) mounts an `HTTPAdapter` with `urllib3` retry defaults: `retries_total = 5`, `retries_connect = 3`, `backoff_factor = 0.5`, and `status_forcelist = (500, 502, 503, 504, 520, 521, 522, 524)`.
4. **SDK Configuration Limits:** There is **no public, documented parameter** in `QiskitRuntimeService` or `ClientParameters` to disable transport retries. Disabling retries requires private monkey-patching of `_session._initialize_retry(0, 0, 0.0)`.
5. **Architectural Recommendation:** Retain the default transport retries for resilience against transient Raspberry Pi Wi-Fi/network drops, but formally replace all claims of "3 HTTP requests" with transparent, hierarchical request accounting.

---

## 2. Task 1: Detailed Deconstruction of HTTP Requests

### 2.1 The Operation vs. Request Discrepancy

In Phase 9D, the manifest recorded 3 rows, corresponding to the 3 target backends. This led to the shorthand claim of "3 GET requests". We now establish the exact mapping between Python SDK calls and network wire calls:

```
[Application Level]
  1. QiskitRuntimeService()
       └── GET /instances (Account discovery and hub/group/project CRN lookup)
  2. for backend_name in ["ibm_marrakesh", "ibm_kingston", "ibm_fez"]:
       ├── backend = service.backend(backend_name)
       │     └── GET /backends/{name}/configuration
       ├── status = backend.status()
       │     └── GET /backends/{name}/status
       └── props = backend.properties(refresh=True)
             └── GET /backends/{name}/properties
```

### 2.2 Deep-Dive into SDK Source Code

#### A. `service.backend(backend_name)`
Source: `qiskit_ibm_runtime/qiskit_runtime_service.py` -> `_create_backend_obj`:
```python
config = configuration_from_server_data(
    raw_config=self._active_api_client.backend_configuration(
        backend_name=backend_name, calibration_id=calibration_id
    ),
    instance=instance,
    use_fractional_gates=use_fractional_gates,
)
```
- **Finding:** Unless a cached configuration matching fractional gate flags already exists in `self._backend_configs`, `service.backend()` performs a network call to `backend_configuration()`. Because a new `QiskitRuntimeService` instance is created per single-cycle script invocation, this cache starts empty.
- **Network Impact:** Exactly 1 HTTP GET request per backend ($3 \text{ requests total}$).

#### B. `backend.status()`
Source: `qiskit_ibm_runtime/ibm_backend.py` -> `IBMBackend.status`:
```python
def status(self) -> BackendStatus:
    api_status = self._api_client.backend_status(self.name)
    return BackendStatus.from_dict(api_status)
```
- **Finding:** `backend.status()` unconditionally issues an API call to `self._api_client.backend_status(self.name)`. It is not cached.
- **Network Impact:** Exactly 1 HTTP GET request per backend ($3 \text{ requests total}$).

#### C. `backend.properties(refresh=True)`
Source: `qiskit_ibm_runtime/ibm_backend.py` -> `IBMBackend.properties`:
```python
if datetime or refresh or self._properties is None:
    api_properties = self._api_client.backend_properties(
        self.name, datetime=datetime, calibration_id=self.calibration_id
    )
    self._properties = backend_properties
return self._properties
```
- **Finding:** When `refresh=True` is specified, `backend.properties` forces an unconditional network call to `backend_properties(self.name)`.
- **Network Impact:** Exactly 1 HTTP GET request per backend ($3 \text{ requests total}$).

#### D. Service Initialization
Source: `qiskit_ibm_runtime/qiskit_runtime_service.py` -> `__init__`:
When `instance` is not explicitly hardcoded in `~/.qiskit/qiskit-ibm.json` or `.env`, `_resolve_cloud_instances(instance)` calls `self.instances()`, querying available cloud service CRNs.
- **Network Impact:** 1 to 2 HTTP GET requests during script initialization.

### 2.3 Synthesis of Actual Network Volume

| Operation Scope | Nominal HTTP Requests per Backend | Nominal Requests (3 Backends) | With Transient Retries (Max) |
| :--- | :---: | :---: | :---: |
| **Service Auth & Hub Discovery** | N/A (Global) | 1–2 | 6–10 |
| **Backend Configuration Fetch** | 1 | 3 | 15 |
| **Backend Status Check** | 1 | 3 | 15 |
| **Backend Properties Refresh** | 1 | 3 | 15 |
| **Total per Collection Cycle** | **3 requests / backend** | **10–11 requests total** | **Up to 55 requests (worst-case)** |

**Formal Reconciliation:** The Phase 9D manifest recorded **3 application-level calibration snapshots** across 3 backends. The underlying network transmission comprised **10 to 11 discrete HTTP requests**. All documentation must explicitly reflect this distinction.

---

## 3. Task 2: Transport-Layer Retry Audit and Control

### 3.1 Transport Implementation Analysis
The transport layer in `qiskit_ibm_runtime` is managed by `RetrySession` (`qiskit_ibm_runtime/api/session.py`), a subclass of `requests.Session`:
```python
def _initialize_retry(self, retries_total: int, retries_connect: int, backoff_factor: float) -> None:
    retry = PostForcelistRetry(
        total=retries_total,
        connect=retries_connect,
        backoff_factor=backoff_factor,
        status_forcelist=STATUS_FORCELIST,
    )
    retry_adapter = HTTPAdapter(max_retries=retry)
    self.mount("http://", retry_adapter)
    self.mount("https://", retry_adapter)
```
- **Default Parameters:**
  - `retries_total = 5`
  - `retries_connect = 3`
  - `backoff_factor = 0.5`
  - `status_forcelist = (500, 502, 503, 504, 520, 521, 522, 524)`
- **Behavior:** On connection drops (TCP reset, DNS failure, dropped Wi-Fi packet) or transient server-side HTTP 5xx errors, `urllib3` automatically backs off and retries up to 5 times per request before raising a Python exception.

### 3.2 Evaluation: Can Retries Be Disabled via Documented APIs?
We audited `QiskitRuntimeService` and `ClientParameters`:
- `ClientParameters.__init__`: Accepts `(channel, token, url, instance, proxies, verify, private_endpoint, url_resolver)`. **Does not accept `retries` or `max_retries`.**
- `RuntimeClient.__init__`: Hardcodes instantiation of `RetrySession` with default parameters.
- **Finding:** There is **no public, documented API** in the Qiskit IBM Runtime SDK to disable transport retries.

### 3.3 Offline Verification of Private Session Modification
We tested whether private session modification can reliably set `retries = 0` without side effects:
```python
session = RetrySession(base_url="https://test.example.com")
session._initialize_retry(retries_total=0, retries_connect=0, backoff_factor=0.0)
```
- **Offline Inspection Output:**
  - Before: `total=5, connect=3, status_forcelist=(500, ...)`
  - After: `total=0, connect=0`
- **Result:** Mechanically possible via private attribute manipulation on `service._active_api_client._session`.

### 3.4 Engineering Trade-off & Proposed Policy

| Option | Implementation | Pros | Cons | Recommendation |
| :--- | :--- | :--- | :--- | :--- |
| **Option A: Force Retries to 0** | Patch `_session._initialize_retry(0, 0, 0.0)` | Enforces strict single-attempt HTTP transport. | Fragile private API hack; any transient Wi-Fi jitter on the Raspberry Pi causes an immediate dropped poll. | **REJECTED** |
| **Option B: Retain & Disclose (Recommended)** | Keep SDK defaults (`total=5, connect=3`), define explicit vocabulary. | Resilient against real-world embedded network jitter; uses stable public SDK paths. | Requires acknowledging that network attempts may exceed 10 under poor connectivity. | **ADOPTED** |

### 3.5 Formal Operational Vocabulary
To prevent future ambiguity in scientific audits:
1. **Application Operation:** A top-level Python routine (e.g., `collector.execute_single_cycle()`, which performs exactly 1 query sequence across target QPUs).
2. **HTTP Request:** A single logical HTTP transaction initiated by the SDK (`GET /backends/{name}/properties`).
3. **Connection Attempt:** A low-level TCP/TLS packet exchange performed by `urllib3`. In the absence of network errors, 1 HTTP Request = 1 Connection Attempt. Under connection failure, 1 HTTP Request $\le$ 4 Connection Attempts.
4. **Successful Response:** An HTTP 200 payload received and parsed into JSON.

---

## 4. Verification Checklist

- [x] Verified actual HTTP requests per backend: 3 requests (`configuration`, `status`, `properties`).
- [x] Verified global HTTP requests at initialization: 1–2 requests (`instances`).
- [x] Identified SDK retry defaults: `retries_total=5, connect=3, backoff=0.5`.
- [x] Verified absence of public SDK retry configuration parameters.
- [x] Validated private retry manipulation mechanics offline.
- [x] Formalized hierarchical request vocabulary in project audit records.
