# Observable Android Owner Status Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans inline. User explicitly requested autonomous execution without further process questions.

**Goal:** Make the existing owner's heartbeat status observable without implying package transfer or Mama access.

**Architecture:** A dependency-free status evaluator supplies the existing Android activity and foreground notification. Existing heartbeat transport, enrollment and owner opt-in remain the execution boundary.

**Tech Stack:** Java 17, Android SDK 35, existing Gradle configuration; no new runtime libraries.

**Spec:** docs/superpowers/specs/2026-11-01-owner-status-design.md

## Global Constraints

- Preserve package ID, key alias/enrollment, receiver, TLS/signature protocol, permissions, owner opt-in and read-only scope.
- No device install, key replacement, live Mama modification, new shell or import endpoint.
- Compile acceptance is separate from device and Mama acceptance.

## Review Focus

- An earlier HTTP 200 must not hide a newer failed attempt.
- Time changes, zero times and expired results must not appear fresh.
- Stop/restart must not recreate an upload or an accepted claim.
- A delayed network result after stop must not recreate the notification.
- New APK signing does not by itself establish an in-place update path.

## Task 1: Actual state and existing app integration

- [ ] Add and run failing HeartbeatStatusSelfTest against the missing behavior.
- [ ] Implement evaluate(enabled, running, result, attemptWall, acceptedWall, attemptElapsed, acceptedElapsed, nowElapsed) and its immutable phase snapshot, backed by a current-process HeartbeatSession.
- [ ] Wire persisted attempt/result/success state to a static notification and resumed activity; preserve private keys and transport.
- [ ] Run Java behavior tests, inspect stop/result ordering, compile the complete APK in isolated private CI and inspect signer metadata.
- [ ] Save reviewed source and private build evidence on a separate research branch; do not install or promote.

## Execution record

Ruling: Work in a fresh isolated partial checkout on a new research branch, preserving untouched remote files through a base-tree commit. The runtime has Java's compiler module although no javac command; invoke com.sun.tools.javac.Main for local behavior tests. Full Android compilation remains in private CI. No additional approvals are needed for these already-authorized reversible preparations.

Review fix pass: replaced persisted liveness with a current-process session, switched freshness to monotonic elapsed time, and set explicit Bash so failed Java tests propagate through tee. Added process-recreation, late-result and wall-clock-independent session checks. Device rendering, signing compatibility and live Mama activation remain unverified target operations; existing transport/enrollment is preserved rather than expanded.
