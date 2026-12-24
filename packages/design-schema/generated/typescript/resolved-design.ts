// Generated from packages/design-schema/schemas by scripts/generate-contracts.ts. Do not edit.

/**
 * Rigid 4x4 transform, row-major, millimetres, from part-local to assembly coordinates.
 *
 * @minItems 16
 * @maxItems 16
 */
export type Transform = [
  number,
  number,
  number,
  number,
  number,
  number,
  number,
  number,
  number,
  number,
  number,
  number,
  number,
  number,
  number,
  number
];

/**
 * Parts, operations, joints, hardware, and assembly dependencies produced by a pinned compiler from one revision (SPEC §9.4).
 */
export interface ResolvedDesign {
  schemaVersion: "0.1.0";
  identity: {
    /**
     * Generated record identifier with a type prefix, for example rev_… or bld_….
     */
    projectId: string;
    /**
     * Generated record identifier with a type prefix, for example rev_… or bld_….
     */
    revisionId: string;
    /**
     * Generated record identifier with a type prefix, for example rev_… or bld_….
     */
    buildId: string;
    buildKey: string;
    specSha256: string;
  };
  template: PinnedRef;
  qualification: Qualification;
  units: "mm";
  coordinateSystem: "right-handed-z-up";
  /**
   * Every resolved and derived value, with where it came from.
   */
  parameters: {
    [k: string]: ResolvedParameter;
  };
  /**
   * @minItems 1
   */
  parts: [Part, ...Part[]];
  operations: Operation[];
  joints: Joint[];
  hardware: HardwareLine[];
  nesting?: Nesting;
  assemblyPlan: AssemblyPlan;
  /**
   * Deferred to the phase with a physical kit (SPEC §29.2).
   */
  packingPlan: null;
  checks: CheckResult[];
  provenance: Provenance;
}
export interface PinnedRef {
  /**
   * Stable semantic identifier. Array position is never identity.
   */
  id: string;
  version: string;
  sha256: string;
}
export interface Qualification {
  /**
   * Physical qualification. Software never sets anything but unqualified (ADR-012).
   */
  status: "unqualified";
  orderable: false;
  /**
   * Empty until physical evidence defines it (SPEC §4.3).
   */
  orderableParameterDomain: {};
  statement: string;
}
export interface ResolvedParameter {
  value: number | string | boolean | null;
  unit: string | null;
  basis: "specified" | "template-default" | "derived" | "nominal" | "measured" | "unknown";
  note: string;
}
/**
 * A unique part definition; instances place it in the assembly. One file set per definition (SPEC §14.2).
 */
export interface Part {
  /**
   * Stable semantic identifier. Array position is never identity.
   */
  partId: string;
  name: string;
  role: string;
  process: "sheet-cnc" | "supplier-cut-stock";
  material: VersionedRef;
  /**
   * Part-local extents: length along x, width along y, thickness along z.
   */
  nominalSizeMm: {
    length: number;
    width: number;
    thickness: number;
  };
  thicknessBasis: "nominal" | "measured" | "stock-section";
  /**
   * Face A is part-local +z, face B is part-local z=0.
   */
  manufacturingFace: "A" | "B";
  /**
   * Null where the source design does not state one.
   */
  grainDirection: ("length" | "width") | null;
  /**
   * Null while the finish is unselected.
   */
  edgeTreatment: string | null;
  quantity: number;
  /**
   * @minItems 1
   */
  instances: [
    {
      /**
       * Stable semantic identifier. Array position is never identity.
       */
      instanceId: string;
      transform: Transform;
    },
    ...{
      /**
       * Stable semantic identifier. Array position is never identity.
       */
      instanceId: string;
      transform: Transform;
    }[]
  ];
  geometry: {
    volumeMm3: number;
    areaMm2: number;
    /**
     * @minItems 6
     * @maxItems 6
     */
    boundingBoxMm: [number, number, number, number, number, number];
    /**
     * Hash of quantized semantic geometry, not of file bytes (SPEC §9.6).
     */
    geometryHash: string;
  };
  files: {
    step: string;
    dxf: string | null;
    svg?: string | null;
    shaperSvg?: string | null;
  };
  massEstimate: {
    kg: number | null;
    basis: string;
  };
}
export interface VersionedRef {
  /**
   * Stable semantic identifier. Array position is never identity.
   */
  id: string;
  version: string;
}
export interface Operation {
  /**
   * Stable semantic identifier. Array position is never identity.
   */
  operationId: string;
  /**
   * Stable semantic identifier. Array position is never identity.
   */
  partId: string;
  type: "profile-cut" | "profile-inside" | "pocket" | "drill";
  face: "A" | "B";
  through: boolean;
  /**
   * Null for through operations.
   */
  depthMm: number | null;
  diameterMm: number | null;
  centerMm: [number, number] | null;
  sizeMm?: [number, number] | null;
  dogboneDiameterMm?: number | null;
  dxfLayer: string;
  tolerance: {
    status: "unknown" | "agreed";
    note: string;
  };
  source: {
    kind: "outline" | "template-feature" | "joint";
    id: string;
  };
}
export interface Joint {
  /**
   * Stable semantic identifier. Array position is never identity.
   */
  jointId: string;
  module: VersionedRef;
  /**
   * @minItems 2
   */
  partInstanceIds: [string, string, ...string[]];
  matingDescription: string;
  fittings: {
    /**
     * Stable semantic identifier. Array position is never identity.
     */
    hardwareId: string;
    quantity: number | null;
    placement: "specified" | "marked-at-assembly" | "cnc-machined" | "unknown";
    /**
     * Assembly-frame positions where the source specifies them.
     */
    positionsMm: [number, number, number][];
    note: string;
  }[];
  fit: {
    kind: "butt-contact" | "running-gap" | "tab-and-slot" | "threaded-insert";
    clearanceMm: number;
    note: string;
  };
  assemblyAction: string;
  /**
   * Physical qualification. Software never sets anything but unqualified (ADR-012).
   */
  qualification: "unqualified";
}
export interface HardwareLine {
  /**
   * Stable semantic identifier. Array position is never identity.
   */
  hardwareId: string;
  profileVersion: string;
  description: string;
  requiredQuantity: number | null;
  quantityStatus: "known" | "unknown";
  unit: "each" | "set" | "consumable";
  suppliedState: "loose" | "installed";
  selectionStatus: "specified" | "candidate-unverified" | "unselected";
  /**
   * @maxItems 0
   */
  approvedSubstitutions: [];
  derivedFrom: string[];
}
/**
 * Suggested sheet layout for the design's bit. Absent when no part is cut from sheet stock and in packages before DXF convention 0.3.0. Origin is the sheet's lower-left corner, y up, face grain along the length.
 */
export interface Nesting {
  sheetLabel: string;
  sheetSizeMm: {
    length: number;
    width: number;
  };
  sheetCount: number;
  cutterDiameterMm: number;
  /**
   * Smallest gap between two part outlines: the bit plus toolClearanceMm.
   */
  partSpacingMm: number;
  edgeMarginMm: number;
  /**
   * Share of the sheet inside part bounding boxes. Not a material yield.
   */
  boundingBoxCoveragePct: number;
  files: {
    path: string;
    sheetNumber: number;
    purpose: "parts" | "fit-coupon";
    /**
     * @minItems 1
     *
     * Items: Stable semantic identifier. Array position is never identity.
     */
    instanceIds: [string, ...string[]];
  }[];
  placements: {
    /**
     * Stable semantic identifier. Array position is never identity.
     */
    instanceId: string;
    /**
     * Stable semantic identifier. Array position is never identity.
     */
    partId: string;
    sheetNumber: number;
    xMm: number;
    yMm: number;
    /**
     * Turned 90 degrees counter-clockwise; never mirrored.
     */
    rotated: boolean;
  }[];
  /**
   * Pieces that do not fit the stock with safe spacing. They are on no sheet file.
   *
   * Items: Stable semantic identifier. Array position is never identity.
   */
  unplacedInstanceIds: string[];
}
/**
 * Authored assembly dependency graph with compiler-filled part IDs and hardware counts (SPEC §13.1, §13.2). Torque values and assembly times are never invented.
 */
export interface AssemblyPlan {
  schemaVersion: "0.1.0";
  status: "authored-untested";
  statusNote: string;
  peopleRequired: number | null;
  /**
   * @minItems 1
   */
  steps: [
    {
      /**
       * Stable semantic identifier. Array position is never identity.
       */
      stepId: string;
      action: string;
      partInstanceIds: string[];
      jointIds: string[];
      hardware: {
        /**
         * Stable semantic identifier. Array position is never identity.
         */
        hardwareId: string;
        /**
         * Null when the count depends on a required unknown.
         */
        quantity: number | null;
        bagId: string | null;
      }[];
      tools: string[];
      orientation: string;
      prerequisites: string[];
      verificationCue: string;
      /**
       * Deferred to the phase with a physical kit (SPEC §29.2).
       */
      illustration: null;
      notes: string[];
    },
    ...{
      /**
       * Stable semantic identifier. Array position is never identity.
       */
      stepId: string;
      action: string;
      partInstanceIds: string[];
      jointIds: string[];
      hardware: {
        /**
         * Stable semantic identifier. Array position is never identity.
         */
        hardwareId: string;
        /**
         * Null when the count depends on a required unknown.
         */
        quantity: number | null;
        bagId: string | null;
      }[];
      tools: string[];
      orientation: string;
      prerequisites: string[];
      verificationCue: string;
      /**
       * Deferred to the phase with a physical kit (SPEC §29.2).
       */
      illustration: null;
      notes: string[];
    }[]
  ];
}
/**
 * One structured check result (SPEC §12.2). Statuses are never flattened into one badge, and a software pass is never evidence of structural safety (ADR-012).
 */
export interface CheckResult {
  /**
   * Stable semantic identifier. Array position is never identity.
   */
  checkId: string;
  ruleVersion: string;
  /**
   * Validation layer from SPEC §12.1.
   */
  layer:
    | "schema"
    | "parametric"
    | "geometry"
    | "machining"
    | "fit"
    | "assembly"
    | "structural"
    | "physical"
    | "supplier"
    | "export";
  status: "pass" | "fail" | "unknown" | "not_applicable" | "review_required";
  severity: "info" | "warning" | "error" | "blocker";
  scope: "configuration" | "part" | "operation" | "joint" | "hardware" | "assembly" | "artifact";
  affectedIds: string[];
  /**
   * Observed value where one exists; null when unknown or not applicable.
   */
  observed: number | string | boolean | null;
  expected: string;
  evidenceRef: string | null;
  explanation: string;
  /**
   * Gates this result blocks while it is not pass: manufacturing, order, or none.
   */
  blocksGates: ("manufacturing" | "order")[];
}
/**
 * Schema, template, catalog, rule-set, compiler, and kernel versions behind one build (SPEC §9.4, §9.6).
 */
export interface Provenance {
  schemaVersion: "0.1.0";
  /**
   * Generated record identifier with a type prefix, for example rev_… or bld_….
   */
  projectId: string;
  /**
   * Generated record identifier with a type prefix, for example rev_… or bld_….
   */
  revisionId: string;
  /**
   * Generated record identifier with a type prefix, for example rev_… or bld_….
   */
  buildId: string;
  buildKey: string;
  inputSha256: string;
  specSha256: string;
  template: PinnedRef;
  catalog: {
    kind: "template" | "material" | "hardware";
    /**
     * Stable semantic identifier. Array position is never identity.
     */
    id: string;
    version: string;
    sha256: string;
  }[];
  jointModules: VersionedRef[];
  ruleSetVersion: string;
  toolchain: Toolchain;
  exportSettings: ExportSettings;
}
export interface Toolchain {
  compiler: "mycuts-cad-engine";
  compilerVersion: string;
  python: string;
  /**
   * Exact installed versions of the geometry and export dependencies.
   */
  packages: {
    [k: string]: string;
  };
  platform: string;
  /**
   * Container image digest; null for a native local run.
   */
  imageDigest: string | null;
}
export interface ExportSettings {
  lengthUnit: "mm";
  /**
   * Fixed STEP header timestamp so identical inputs give identical bytes; build time lives in the build record.
   */
  stepTimestamp: string;
  dxfVersion: string;
  dxfConvention: VersionedRef;
  cutterCompensation: "none-applied";
  /**
   * How contours are drawn, from DXF convention 0.3.0 on. Absent in older packages.
   */
  dxfContours?: "closed-lwpolyline-with-bulge-arcs";
  /**
   * Room left on nested sheets beyond the bit itself. Absent before DXF convention 0.3.0.
   */
  nesting?: {
    toolClearanceMm: number;
    minimumEdgeMarginMm: number;
  };
  gltf: {
    unit: "m";
    upAxis: "+Y";
    transform: string;
    linearDeflectionMm: number;
    angularDeflectionRad: number;
  };
}
