import { z } from "zod";

const DateTime = z.string();

const FileRecordSchema = z.object({
  relative_path: z.string(),
  sha256: z.string(),
  size: z.number().int().nonnegative(),
});

const RevisionSchema = z.object({
  revision_id: z.string(),
  project_id: z.string(),
  parent_revision_id: z.string().nullable(),
  model_file: z.string(),
  files: z.array(FileRecordSchema),
  toolchain: z.record(z.string(), z.string()),
  created_at: DateTime,
  origin_operation_id: z.string().nullable(),
});

const ProjectSchema = z.object({
  project_id: z.string(),
  name: z.string(),
  current_revision_id: z.string().nullable(),
  created_at: DateTime,
});

const ChangeStatusSchema = z.enum(["awaiting_approval", "approved", "applied", "failed"]);

const CheckSchema = z.object({
  name: z.string(),
  passed: z.boolean(),
  detail: z.string(),
});

const ChangeSchema = z.object({
  operation_id: z.string(),
  project_id: z.string(),
  base_revision_id: z.string(),
  target: z.string(),
  parameter: z.string(),
  value: z.string(),
  status: ChangeStatusSchema,
  revision_id: z.string().nullable(),
  error: z.string().nullable(),
  checks: z.array(CheckSchema),
  created_at: DateTime,
  updated_at: DateTime,
});

const ArtifactSchema = z.object({
  role: z.string(),
  media_type: z.string(),
  sha256: z.string(),
  size: z.number().int().nonnegative(),
});

const EvidenceSchema = z.object({
  evidence_id: z.string(),
  request_id: z.string(),
  revision_id: z.string(),
  passed: z.boolean(),
  checks: z.array(CheckSchema),
  outputs: z.array(ArtifactSchema),
  environment: z.record(z.string(), z.string()),
  started_at: DateTime,
  finished_at: DateTime,
});

const PromotionKindSchema = z.enum(["promote", "rollback"]);

const PromotionSchema = z.object({
  promotion_id: z.string(),
  project_id: z.string(),
  revision_id: z.string(),
  previous_revision_id: z.string().nullable(),
  kind: PromotionKindSchema,
  created_at: DateTime,
});

const AppStateSchema = z.object({
  schema_version: z.literal(1),
  projects: z.record(z.string(), ProjectSchema),
  revisions: z.record(z.string(), RevisionSchema),
  changes: z.record(z.string(), ChangeSchema),
  evidence: z.record(z.string(), EvidenceSchema),
  evidence_by_request: z.record(z.string(), z.string()),
  promotions: z.record(z.string(), PromotionSchema),
});

const JobStatusSchema = z.enum(["queued", "running", "passed", "failed", "interrupted"]);

const JobSchema = z.object({
  job_id: z.string(),
  request_id: z.string(),
  revision_id: z.string(),
  status: JobStatusSchema,
  evidence_id: z.string().nullable(),
  error: z.string().nullable(),
  created_at: DateTime,
  updated_at: DateTime,
});

const MetaSchema = z.object({
  product_name: z.string(),
  product_version: z.string(),
  backend_mode: z.enum(["fake", "matlab"]),
  backend_label: z.string(),
});

const SnapshotSchema = z.object({
  state: AppStateSchema,
  jobs: z.array(JobSchema),
  meta: MetaSchema,
});

const ProjectCreatedSchema = z.object({
  project: ProjectSchema,
  revision: RevisionSchema,
});

const ChangeAppliedSchema = z.object({
  change: ChangeSchema,
  revision: RevisionSchema,
});

const InspectionSchema = z.object({
  revision_id: z.string(),
  backend: z.string(),
  summary: z.string(),
  data: z.record(z.string(), z.unknown()),
});

const PromotionResponseSchema = PromotionSchema;

const DirectorySelectionSchema = z.object({
  path: z.string().nullable(),
});

export type Project = z.infer<typeof ProjectSchema>;
export type Revision = z.infer<typeof RevisionSchema>;
export type ParameterChange = z.infer<typeof ChangeSchema>;
export type Evidence = z.infer<typeof EvidenceSchema>;
export type Promotion = z.infer<typeof PromotionSchema>;
export type VerificationJob = z.infer<typeof JobSchema>;
export type WorkbenchSnapshot = z.infer<typeof SnapshotSchema>;
export type ProjectCreated = z.infer<typeof ProjectCreatedSchema>;
export type ChangeApplied = z.infer<typeof ChangeAppliedSchema>;
export type Inspection = z.infer<typeof InspectionSchema>;

async function request<T>(path: string, schema: z.ZodType<T>, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers);
  if (init?.body !== undefined) {
    headers.set("Content-Type", "application/json");
  }
  const response = await fetch(path, { ...init, headers });
  const payload: unknown = await response.json();
  if (!response.ok) {
    const detail =
      typeof payload === "object" &&
      payload !== null &&
      "detail" in payload &&
      typeof payload.detail === "string"
        ? payload.detail
        : `请求失败，HTTP ${response.status}`;
    throw new Error(detail);
  }
  const parsed = schema.safeParse(payload);
  if (!parsed.success) {
    throw new Error(`服务返回了无法识别的数据：${parsed.error.message}`);
  }
  return parsed.data;
}

function post<T>(path: string, schema: z.ZodType<T>, body?: unknown): Promise<T> {
  return request(path, schema, {
    method: "POST",
    body: body === undefined ? undefined : JSON.stringify(body),
  });
}

export const api = {
  snapshot(): Promise<WorkbenchSnapshot> {
    return request("/api/state", SnapshotSchema);
  },
  createProject(input: {
    source_directory: string;
    model_file: string;
    name: string;
  }): Promise<ProjectCreated> {
    return post("/api/projects", ProjectCreatedSchema, input);
  },
  createDemoProject(): Promise<ProjectCreated> {
    return post("/api/demo/project", ProjectCreatedSchema);
  },
  selectDirectory(): Promise<string | null> {
    return post("/api/dialog/directory", DirectorySelectionSchema).then(
      (selection) => selection.path,
    );
  },
  inspect(revisionId: string): Promise<Inspection> {
    return post(`/api/revisions/${encodeURIComponent(revisionId)}/inspect`, InspectionSchema);
  },
  commitChange(
    projectId: string,
    input: {
      request_id: string;
      base_revision_id: string;
      target: string;
      parameter: string;
      value: string;
    },
  ): Promise<ChangeApplied> {
    return post(`/api/projects/${encodeURIComponent(projectId)}/changes`, ChangeAppliedSchema, input);
  },
  startVerification(revisionId: string, requestId: string): Promise<VerificationJob> {
    return post(
      `/api/revisions/${encodeURIComponent(revisionId)}/verifications`,
      JobSchema,
      { request_id: requestId },
    );
  },
  retryVerification(jobId: string): Promise<VerificationJob> {
    return post(
      `/api/jobs/${encodeURIComponent(jobId)}/retry`,
      JobSchema,
    );
  },
  promote(revisionId: string): Promise<Promotion> {
    return post(`/api/revisions/${encodeURIComponent(revisionId)}/promote`, PromotionResponseSchema);
  },
  rollback(projectId: string, revisionId: string): Promise<Promotion> {
    return post(`/api/projects/${encodeURIComponent(projectId)}/rollback`, PromotionResponseSchema, {
      to_revision_id: revisionId,
    });
  },
  artifactUrl(sha256: string): string {
    return `/api/artifacts/${sha256}`;
  },
};
