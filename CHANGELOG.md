# Changelog

Notable changes to mycuts. Entries describe user-visible impact, not every internal edit.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project
will follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html) from its first release.

Software releases do not qualify physical designs. A template's qualification status changes
only through the evidence process in `SPEC.md` §12, never through a change recorded here.

## [Unreleased]

### Added

- Architecture decision records for the twelve baseline decisions in `SPEC.md` §28.2.
- An autonomous implementation scope, a Phase 1 scope freeze, a verification convention, and a
  founder decision record in `SPEC.md` §29, so implementation work can proceed unsupervised
  within stated limits.

### Decided

- The software license is Apache-2.0.
- The hosted MVP includes the conversational agent, built on Pi Durable (ADR-013).
- The authorized unattended run ends at the Phase 1 gate.
- The reference family derives from the founder's existing transformer-desk FreeCAD design
  (ADR-014), superseding the earlier decision to let the agent propose a joint strategy. The
  joint is ported, behind a swappable module, and still subject to founder and professional
  review before anything physical is committed.
- The first physical build is the static carcass. The transforming mechanism is deferred as a
  custom lifting mechanism under §3.3 and a safety-critical assembly under §2.4.
- Support is a declared interface rather than a fixed assumption: the source design has no legs
  and mounts to a purchased frame. Phase 2 builds the frame-mounted variant; a self-supporting
  variant is new design work. Phase 2 starts with fit coupons, then the desk.

### Added

- Reference material under `docs/reference/transformer-desk/`: the parameter contract, cut list,
  bill of materials, sheet layout, verification record, and assembly sequence, with provenance
  and hashes. Inputs only; nothing in the build consumes or executes them.

Nothing is implemented yet. No template is qualified, and no configuration is orderable.
