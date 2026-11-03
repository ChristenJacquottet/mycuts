import type { Ports } from "../ports.ts";

export function listTemplates(ports: Pick<Ports, "catalog">) {
  return ports.catalog.templateIds().flatMap((id) =>
    ports.catalog.templateVersions(id).map((version) => {
      const t = ports.catalog.template(id, version);
      return {
        id: t.id,
        version: t.version,
        name: t.name,
        summary: t.summary,
        qualification: t.qualification.status,
        orderable: false as const,
        knownLimitations: t.knownLimitations,
      };
    }),
  );
}

export function getTemplateSchema(
  ports: Pick<Ports, "catalog">,
  input: { templateId: string; version?: string },
) {
  const t = ports.catalog.template(input.templateId, input.version);
  return {
    id: t.id,
    version: t.version,
    parameterSchema: t.parameterSchema,
    parameterDefaults: t.parameterDefaults,
    parameterProvenance: t.parameterProvenance,
    compatibleMaterials: t.compatibleMaterials,
    finishes: t.finishes,
    requiredUnknowns: t.requiredUnknowns,
    qualification: t.qualification,
    note: "Parameter bounds are the generation domain: the compiler produces consistent geometry inside them. They are not an orderable or qualified domain.",
  };
}
