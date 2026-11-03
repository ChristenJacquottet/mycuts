# ADR-009: Partner-invoiced complete-kit pilot

- **Status:** Accepted
- **Date:** 2026-11-02
- **Relates to:** SPEC.md §18.5, §25.5, §25.7, sources [S14], [S15]

## Context

Becoming the merchant of record pulls in seller liability, tax handling, refunds, warranty
scope, and insurance before there is any evidence that customers will buy. The pilot needs to
learn fulfillment economics, not to build settlement infrastructure.

## Decision

For the first paid pilot the fulfillment partner is the seller and invoices the customer
through its existing process. The platform records the approved order, the invoice reference,
confirmed payment status, and production acceptance. Platform revenue is an agreed referral or
service arrangement.

## Consequences

- No payment integration, payout logic, or merchant obligation is needed to take the first order.
- Platform revenue is fee income, not order value; SPEC.md §25.6 shows how little that can be.
- This model may not fund the business. Whether the venture must become the merchant of record
  is a commercial decision that should be examined before, not after, Phase 4 commits to it.
- If no partner will deliver the complete kit, the merchant model must be resolved before any
  paid order. Several uncoordinated purchases must not be presented as a managed kit.

## Revisit when

Partner economics are measured, or no partner will take the complete-kit seller role.
