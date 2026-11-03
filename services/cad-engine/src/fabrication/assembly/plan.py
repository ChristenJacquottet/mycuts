"""Compiles authored steps into the assembly-plan contract and checks it against the joints."""

from collections import defaultdict
from typing import Any

from fabrication.composition import Composition
from fabrication.hardware import total
from fabrication.joints.butt_corner_brace import Contribution


def compile_plan(
    comp: Composition, contributions: list[Contribution], hardware_lines: list[dict[str, Any]]
) -> tuple[dict[str, Any], list[str], list[str]]:
    """Returns the plan, graph issues, and hardware reconciliation issues."""
    by_joint: dict[str, list[Contribution]] = defaultdict(list)
    extra: dict[str, list[Contribution]] = defaultdict(list)
    joint_ids = {j.joint_id for j in comp.joints}
    for c in contributions:
        (by_joint[c.joint_id] if c.joint_id in joint_ids else extra[c.hardware_id]).append(c)

    steps: list[dict[str, Any]] = []
    plan_issues: list[str] = []
    step_ids = [s.step_id for s in comp.steps]
    seen: set[str] = set()
    joint_use: dict[str, int] = defaultdict(int)
    used_instances: set[str] = set()
    for s in comp.steps:
        for prerequisite in s.prerequisites:
            if prerequisite not in seen:
                plan_issues.append(
                    f"{s.step_id} depends on {prerequisite}, which is not an earlier step"
                )
        seen.add(s.step_id)
        quantities: dict[str, list[int | None]] = defaultdict(list)
        for joint_id in s.joint_ids:
            joint_use[joint_id] += 1
            for c in by_joint.get(joint_id, []):
                quantities[c.hardware_id].append(c.quantity)
        for hardware_id in s.extra_hardware:
            for c in extra.get(hardware_id, []):
                quantities[hardware_id].append(c.quantity)
        used_instances.update(s.part_instance_ids)
        steps.append(
            {
                "stepId": s.step_id,
                "action": s.action,
                "partInstanceIds": list(s.part_instance_ids),
                "jointIds": list(s.joint_ids),
                "hardware": [
                    {"hardwareId": h, "quantity": total(q), "bagId": None}
                    for h, q in sorted(quantities.items())
                ],
                "tools": list(s.tools),
                "orientation": s.orientation,
                "prerequisites": list(s.prerequisites),
                "verificationCue": s.verification_cue,
                "illustration": None,
                "notes": list(s.notes),
            }
        )
    if len(set(step_ids)) != len(step_ids):
        plan_issues.append("Step IDs are not unique")
    for joint_id in sorted(joint_ids):
        if joint_use[joint_id] != 1:
            plan_issues.append(f"{joint_id} is assembled {joint_use[joint_id]} times, not once")
    instances = {i.instance_id for p in comp.parts for i in p.instances}
    for missing in sorted(instances - used_instances):
        plan_issues.append(f"Part instance {missing} is never used")
    for unknown in sorted(used_instances - instances):
        plan_issues.append(f"Step references unknown part instance {unknown}")

    reconcile_issues = []
    planned: dict[str, list[int | None]] = defaultdict(list)
    for step in steps:
        for h in step["hardware"]:
            planned[h["hardwareId"]].append(h["quantity"])
    for line in hardware_lines:
        if line["hardwareId"] not in planned:
            reconcile_issues.append(f"{line['hardwareId']} is required but no step uses it")
            continue
        in_plan = total(planned.pop(line["hardwareId"]))
        if in_plan != line["requiredQuantity"]:
            reconcile_issues.append(
                f"{line['hardwareId']}: plan uses {in_plan}, hardware list requires {line['requiredQuantity']}"
            )
    for orphan in sorted(planned):
        reconcile_issues.append(f"{orphan} appears in the plan but not in the hardware list")

    plan = {
        "schemaVersion": "0.1.0",
        "status": "authored-untested",
        "statusNote": "Authored from the source's assembly sequence and never observed with an unfamiliar assembler (SPEC §12.4 step 6). No assembly time is claimed.",
        "peopleRequired": comp.people_required,
        "steps": steps,
    }
    return plan, plan_issues, reconcile_issues
