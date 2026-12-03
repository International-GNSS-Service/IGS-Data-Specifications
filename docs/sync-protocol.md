# GNSS Data Synchronization Protocol

**Version:** 0.1.0 (draft)

**Domain:** Distributed Systems & Network Operations

## 1. Overview

This document defines the normative mechanism for comparing and synchronizing GNSS data across the federated IGS network. It leverages the pre-aggregated metrics defined in the [Availability Schema](schemas/observations/v1/availability-spec.md) including the [Integrity Hash](schemas/observations/v1/integrity-hash.md) to detect discrepancies efficiently.

## 2. Network Topology & Authority

The IGS network operates as a **Decentralized / Active-Active Federation**. In this topology, there is no single "Primary Data Center" that acts as the unquestionable source of truth.

- **Blind Overwrites Forbidden:** Automated synchronization agents MUST NOT blindly overwrite local data with remote data to resolve a conflict.
- **Authority & Ground Truth:** The instrument receiver's raw telemetry file (e.g., T0x, SBF, raw RINEX) is the ultimate ground truth. If two data centers disagree, automated resolution is halted. Remediation requires an explicit operational decision: either re-ingest the raw file to reconstruct the data from the source, or execute a configured policy to explicitly trust and mirror a specific peer's holdings.

## 3. The Synchronization Primitive

A time bin is only considered successfully synchronized if **both** the integrity hash and the observation count match perfectly:

1. `node_a.integrity_hash == node_b.integrity_hash`
2. `node_a.observation_count == node_b.observation_count`

Agents MUST evaluate both fields. Evaluating the hash without the observation count exposes the network to undetected duplicate-row ingestion (see `ADR-001`).

## 4. The Drill-Down Workflow

To synchronize historical periods, agents perform an $O(\log N)$ search to localize discrepancies. A sync agent retrieves the remote state via the IGS Web Services (e.g., `GET /observations/v1/station-availability`). To retrieve its local state, the agent MAY natively query its local database or execute a symmetrical HTTP request against its own `.../station-availability` endpoint.

### 4.1 The Recursive Resolution Loop

Because the availability schema supports roll-ups over any interval, the sync agent is not restricted to specific time boundaries. Agents SHOULD use a recursive subdivision strategy for any arbitrary timespan.

**Step 1: The Root Verification (Arbitrary Timespan)**
The agent compares the `BIT_XOR(integrity_hash)` and `SUM(observation_count)` for the entire requested temporal window (e.g., a year, a month, or a day) against the remote peer.

- _If match:_ The entire timespan is in sync. Stop.
- _If mismatch:_ Proceed to Step 2.

**Step 2: Recursive Subdivision**
The agent divides the mismatched timespan(s) into smaller bins (e.g., splitting a month into days, or a day into hours) and queries availability. It compares the aggregates to isolate which specific bin(s) contain the mismatch. The agent repeats this subdivision recursively on any failing block until reaching the shortest bin duration both peers hold.

**Step 3: Localize the Base Leaves**
The recursion terminates at the shortest bin duration both peers can produce (`5m`, `1h`, or `1d`; see [Availability Schema §10](schemas/observations/v1/availability-spec.md#10-synchronization)). The agent evaluates these base bins to pinpoint the exact, minimal temporal window(s) containing the corruption.

Within a mismatched base bin, the agent MAY narrow the discrepancy further by comparing the same two fields at the finer grains, in turn: `constellation_availability`, then `satellite_availability` or `signal_availability`, then `satellite_signal_availability`, at the same bin duration. Narrowing stops at the finest grain both peers hold. Each step restricts the next query to the mismatched rows, so the agent can isolate the affected satellite signals before any observations are transferred.

**Step 4: Remediation**
The agent flags the mismatched base bin(s) as corrupted. Because automated blind overwrites are forbidden across the federation, remediation requires an explicit operational policy. Administrators or automated pipelines resolve the conflict via one of two approved paths:

- **Path A (Absolute Ground Truth):** The node re-downloads and re-parses the raw receiver telemetry file (e.g., T0x, SBF, raw RINEX) covering that specific time window to reconstruct the data from the instrument source.
- **Path B (Explicit Peer Trust):** If the node operator has configured a policy to explicitly trust the remote peer for this station or conflict, the agent retrieves the corrected data directly from the peer's primary product endpoint (e.g., `GET /observations/v1`). To maximize recovery speed and eliminate parsing overhead, this transfer SHOULD negotiate a columnar binary representation (e.g., Apache Arrow) to directly overwrite the corrupted local bin.

## 5. Discrepancy Diagnostics

When an `integrity_hash` conflict is localized, agents SHOULD utilize the required intrinsic fields within the [Availability Schema](schemas/observations/v1/availability-spec.md) to diagnose the root cause:

- **`observation_count` Mismatch:** Indicates structural data loss (e.g., dropped epochs, filtered rows, or failed parsing).
- **`observation_count` Matches:** Indicates value corruption (e.g., floating-point truncation, incorrect scaling) rather than missing telemetry.
- **Missing or extra rows at a finer grain, or `tracked_constellations`, `tracked_satellites`, or `tracked_signals` list differences:** Indicate issues on one node handling specific constellation(s), satellite(s), or signal(s).
- **Presence count mismatch (`code_count`, `phase_count`):** Indicates one node dropped or nulled code or phase observations, e.g., by handling missing-value markers differently.
- **`first_epoch` or `last_epoch` Mismatch:** Indicates one node is missing data at the start or end of the bin (e.g., a truncated file or a late arrival not yet ingested).
- **`loss_of_lock_count` Mismatch:** Indicates a divergence in interpreting receiver health flags or RINEX Loss-of-Lock Indicator (LLI) bits.
