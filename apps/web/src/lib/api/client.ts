import type {
  ApiEnvelope,
  AiProvider,
  AiBenchmarkSummary,
  AiFeedback,
  AiFeedbackPage,
  AiProvidersResult,
  AiPromptQuality,
  AiProviderComparison,
  AiQualitySummary,
  AiRunsPage,
  AiModelsResult,
  AiSettings,
  AiSettingsPayload,
  AiSettingsStatus,
  AiSettingsTestPayload,
  AiSettingsTestResult,
  ApplicationActionPlan,
  ApplicationKit,
  ApplicationKitItem,
  ApplicationLabAnalyzeResult,
  ApplicationLabDetail,
  ApplicationLabJobsResult,
  JobComparison,
  ApplicationLabSessionsResult,
  ApplicationSuggestion,
  AtsReview,
  AuthenticatedBrowserCollectResult,
  AuthenticatedBrowserStatus,
  DataArchive,
  DataArchivesResult,
  DataHealth,
  DataRestorePayload,
  DataRestoreResult,
  ExtensionCapturesResult,
  ExtensionCapturePatchResult,
  ExtensionAddToProfileResult,
  ExtensionContextResult,
  ExtensionHandshake,
  ExtensionImportGithubResult,
  ExtensionImportJobResult,
  ExtensionImportPublicExamResult,
  ExtensionImportTrackerResult,
  ExtensionProfileCandidatesResult,
  ExtensionStatus,
  GithubAnalyzeResult,
  GithubReport,
  Health,
  IngestedDocument,
  ImportBatch,
  JobExtractResult,
  JobPosting,
  JobWishlist,
  LattesConfirmResult,
  LattesImportResult,
  LocalNotification,
  LocalAiHealth,
  LocalAiProviderId,
  MatchAnalysis,
  MatchAnalyzeResult,
  MatchRequirement,
  NotificationBulkResult,
  NotificationResult,
  NotificationsResult,
  OutcomeSummary,
  ProfessionalAsset,
  ProfessionalAssetsResult,
  ProfessionalAssetStatus,
  ProfileDeduplicateResult,
  ProfileImportResult,
  ProfileItem,
  ProfileItemResult,
  ProfileResult,
  PublicExamAnalyzeResult,
  PublicExamConfirmResult,
  PublicExamImportResult,
  PublicExamListResult,
  PublicExamStudyPlanResult,
  RadarAlert,
  RadarAlertResult,
  RadarAlertsResult,
  RadarResult,
  RadarResultEnvelope,
  RadarResultsResult,
  RadarSchedule,
  RadarScheduleResult,
  RadarSchedulesResult,
  RadarScheduledRun,
  RadarScheduledRunResult,
  RadarScheduledRunsResult,
  RadarSchedulerStatus,
  RadarRun,
  RadarRunResult,
  RadarRunsResult,
  RadarSaveInboxResult,
  RadarSaveTrackerResult,
  RadarSource,
  RadarSourceResult,
  RadarSourcesResult,
  RadarStats,
  WishlistDraftResult,
  RadarWishlistResult,
  RadarWishlistsResult,
  ResumeExtractResult,
  ResumeExportFormat,
  ResumeExportResult,
  ResumeFileReading,
  ResumeIngestionResult,
  MasterResume,
  ProfileUpdatesResult,
  ResumeProfile,
  ResumeTailor,
  ResumeTailorResult,
  ResumeTemplate,
  ResumeVariant,
  ResumeVariantsResult,
  SourceCaptureImportJobResult,
  SourceCaptureResult,
  SourceCaptureSaveTrackerResult,
  SourceDirectoryResult,
  SourceDedupeResult,
  SourceExportResult,
  SourceImportResult,
  SourceImportsResult,
  SourceStats,
  TrackerFunnel,
  NewTrackerJob,
  RequiredCount,
  TrackerJob,
  TrackerJobsResult,
  TrackerMetrics,
  TrackerRequirements,
  TrackerSources,
} from "./types";
import { isLocalServer } from "./provider-name";
import {
  mockAiSettings,
  mockAts,
  mockReadability,
  mockFunnel,
  mockGithub,
  mockHealth,
  mockJob,
  mockJobs,
  mockMatch,
  mockMetrics,
  mockRequirements,
  mockResume,
  mockSources,
  mockTailor,
} from "@/mocks/data";
import {
  mockAiQualitySummary,
  mockAiRuns,
  mockBenchmarks,
  mockFeedback,
  mockOutcomeSummary,
  mockPromptQuality,
  mockProviderComparison,
} from "@/mocks/ai-quality";
import {
  mockAnalysisBundle,
  mockKit,
  mockLabAnalyze,
  mockLabDetail,
  mockComparedJobs,
  mockLabJobs,
  mockLabSession,
  mockMasterResume,
  mockPlan,
  mockSuggestions,
  mockTemplates,
  mockVariant,
} from "@/mocks/application-lab";
import { SAMPLE_RESUME } from "@/mocks/samples";
import type { ApiMode } from "./mode";
import { getActiveDemoPersona } from "@/mocks/personas";
import { pairedApiFetch } from "@/features/local-security/api-pairing";
import { translateAnswer, tx } from "@/lib/i18n/tx";

/** An HTTP error from the local API; ``status`` lets screens tell "not created yet" from failures. */
export class ApiHttpError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message);
    this.name = "ApiHttpError";
  }
}

export function isNotFound(error: unknown): boolean {
  return error instanceof ApiHttpError && error.status === 404;
}

type JsonRecord = Record<string, unknown>;

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

async function call<T>(
  mode: ApiMode,
  baseUrl: string,
  path: string,
  init: RequestInit | undefined,
  mockValue: T,
  normalize: (value: unknown) => T = (value) => value as T,
): Promise<T> {
  if (mode === "demo") {
    await sleep(400 + Math.random() * 400);
    return mockValue;
  }

  const res = await pairedApiFetch(baseUrl, path, {
    ...init,
    headers: {
      "content-type": "application/json",
      ...(init?.headers ?? {}),
    },
  });

  if (!res.ok) throw await refusal(res, path);

  const json = translateAnswer((await res.json()) as ApiEnvelope<unknown>);
  if (!json.ok || json.data === undefined) {
    throw new Error(json.error?.message ?? tx("Resposta inválida da API."));
  }
  return normalize(withEnvelopeMetadata(json.data, json));
}

async function refusal(res: Response, path: string): Promise<ApiHttpError> {
  let detail = "";
  try {
    const j = translateAnswer((await res.json()) as ApiEnvelope<unknown>);
    detail = j.error?.message ?? "";
  } catch {
    /* API may return an empty body for transport-level failures. */
  }
  return new ApiHttpError(res.status, detail || tx`Erro HTTP ${res.status} ao chamar ${path}`);
}

function withEnvelopeMetadata(value: unknown, envelope: ApiEnvelope<unknown>): unknown {
  if (!value || typeof value !== "object" || Array.isArray(value)) return value;
  const raw = value as JsonRecord;
  const warnings = Array.from(new Set([...stringList(raw.warnings), ...(envelope.warnings ?? [])]));
  return {
    ...raw,
    warnings,
    request_id: asString(raw.request_id) || envelope.request_id || "",
  };
}

export function makeApi(mode: ApiMode, baseUrl: string) {
  return {
    health: () => call<Health>(mode, baseUrl, "/health", undefined, mockHealth, normalizeHealth),

    dataHealth: () =>
      call<DataHealth>(
        mode,
        baseUrl,
        "/data/health",
        undefined,
        mockDataHealth(),
        normalizeDataHealth,
      ),

    dataArchives: () =>
      call<DataArchivesResult>(
        mode,
        baseUrl,
        "/data/backups",
        undefined,
        { archives: [mockDataArchive("backup"), mockDataArchive("export")] },
        normalizeDataArchives,
      ),

    dataCreateArchive: (kind: DataArchive["kind"]) =>
      call<DataArchive>(
        mode,
        baseUrl,
        "/data/backups",
        { method: "POST", body: JSON.stringify({ kind }) },
        mockDataArchive(kind),
        normalizeDataArchive,
      ),

    dataRestore: (payload: DataRestorePayload) =>
      call<DataRestoreResult>(
        mode,
        baseUrl,
        "/data/restore",
        { method: "POST", body: JSON.stringify(payload) },
        mockDataRestore(payload),
        normalizeDataRestore,
      ),

    /* Fetched, not opened in a tab: a plain visit carries no origin, and the API refuses it. */
    dataArchive: async (archiveName: string): Promise<Blob> => {
      const path = `/data/backups/${encodeURIComponent(archiveName)}`;
      const res = await pairedApiFetch(baseUrl, path);
      if (!res.ok) throw await refusal(res, path);
      return res.blob();
    },

    profile: () =>
      call<ProfileResult>(
        mode,
        baseUrl,
        "/profile",
        undefined,
        mockProfileResult(),
        normalizeProfileResult,
      ),

    /** Fields left out keep what is stored; `expected` is what each changed one replaces. */
    profileSave: (
      payload: Partial<ProfileResult["profile"]> & {
        expected?: Record<string, string | string[] | null>;
      },
    ) =>
      call<ProfileResult>(
        mode,
        baseUrl,
        "/profile",
        { method: "PUT", body: JSON.stringify(payload) },
        mockSavedProfile(payload),
        normalizeProfileResult,
      ),

    profileAddItem: (payload: Partial<ProfileItem>) =>
      call<ProfileItemResult>(
        mode,
        baseUrl,
        "/profile/items",
        // An import draft item carries item_id, confirmed_by_user and timestamps, which the API
        // contract forbids: "Adicionar ao perfil" answered 422 in API mode (contract test).
        { method: "POST", body: JSON.stringify(profileItemBody(payload)) },
        {
          item: normalizeProfileItem({ ...payload, confirmed_by_user: true }),
          message: tx("Demo"),
        },
        normalizeProfileItemResult,
      ),

    profilePatchItem: (itemId: string, payload: Partial<ProfileItem>) =>
      call<ProfileItemResult>(
        mode,
        baseUrl,
        `/profile/items/${encodeURIComponent(itemId)}`,
        { method: "PATCH", body: JSON.stringify(payload) },
        { item: normalizeProfileItem({ ...payload, item_id: itemId, confirmed_by_user: true }) },
        normalizeProfileItemResult,
      ),

    profileDeleteItem: (itemId: string) =>
      call<ProfileResult>(
        mode,
        baseUrl,
        `/profile/items/${encodeURIComponent(itemId)}`,
        { method: "DELETE" },
        mockProfileResult(),
        normalizeProfileResult,
      ),

    profileImportText: (payload: {
      text: string;
      source_type: string;
      use_ai: boolean;
      language?: string;
    }) =>
      call<ProfileImportResult>(
        mode,
        baseUrl,
        "/profile/import-text",
        { method: "POST", body: JSON.stringify(payload) },
        mockProfileImport(payload.text, payload.source_type, payload.use_ai),
        normalizeProfileImportResult,
      ),

    profileImportLattes: (payload: {
      text: string;
      source_url?: string;
      lattes_id?: string;
      orcid?: string;
      use_ai: boolean;
      language?: string;
    }) =>
      call<LattesImportResult>(
        mode,
        baseUrl,
        "/profile/lattes/draft",
        { method: "POST", body: JSON.stringify(payload) },
        mockLattesImport(payload),
        normalizeLattesImportResult,
      ),

    profileConfirmLattes: (items: ProfileItem[]) =>
      call<LattesConfirmResult>(
        mode,
        baseUrl,
        "/profile/lattes/confirm",
        { method: "POST", body: JSON.stringify({ items }) },
        {
          saved: items.map((item) => normalizeProfileItem({ ...item, confirmed_by_user: true })),
          skipped_duplicates: [],
          message: tx("Modo Demo: itens acadêmicos adicionados ao Perfil."),
        },
        normalizeLattesConfirmResult,
      ),

    publicExamImport: (payload: {
      text: string;
      source_url?: string;
      source_name?: string;
      use_ai: boolean;
      language?: string;
    }) =>
      call<PublicExamImportResult>(
        mode,
        baseUrl,
        "/public-exams/import",
        { method: "POST", body: JSON.stringify(payload) },
        mockPublicExamImport(payload),
        normalizePublicExamImportResult,
      ),

    publicExamList: (query = "") =>
      call<PublicExamListResult>(
        mode,
        baseUrl,
        `/public-exams${query ? `?query=${encodeURIComponent(query)}` : ""}`,
        undefined,
        { notices: [mockPublicExamNotice()] },
        normalizePublicExamListResult,
      ),

    publicExamConfirm: (noticeId: string, notice: PublicExamImportResult["notice"]) =>
      call<PublicExamConfirmResult>(
        mode,
        baseUrl,
        `/public-exams/${encodeURIComponent(noticeId)}/confirm`,
        { method: "POST", body: JSON.stringify({ notice }) },
        {
          notice: normalizeExamNotice({ ...notice, notice_id: noticeId, status: "confirmed" }),
          message: tx("Modo Demo: edital revisado salvo localmente. Nenhuma inscrição foi feita."),
        },
        normalizePublicExamConfirmResult,
      ),

    publicExamAnalyze: (noticeId: string, role_id = "") =>
      call<PublicExamAnalyzeResult>(
        mode,
        baseUrl,
        `/public-exams/${encodeURIComponent(noticeId)}/analyze`,
        { method: "POST", body: JSON.stringify({ role_id }) },
        mockPublicExamAnalyze(role_id),
        normalizePublicExamAnalyzeResult,
      ),

    publicExamStudyPlan: (noticeId: string, payload: { role_id?: string; weekly_hours: number }) =>
      call<PublicExamStudyPlanResult>(
        mode,
        baseUrl,
        `/public-exams/${encodeURIComponent(noticeId)}/study-plan`,
        { method: "POST", body: JSON.stringify(payload) },
        mockPublicExamStudyPlan(payload.weekly_hours),
        normalizePublicExamStudyPlanResult,
      ),

    profileDeduplicate: () =>
      call<ProfileDeduplicateResult>(
        mode,
        baseUrl,
        "/profile/deduplicate",
        { method: "POST" },
        { suggestions: [], message: tx("Sem duplicidades no modo demo.") },
        normalizeProfileDeduplicateResult,
      ),

    aiSettings: () =>
      call<AiSettings>(
        mode,
        baseUrl,
        "/settings/ai",
        undefined,
        mockAiSettings,
        normalizeAiSettings,
      ),

    aiSettingsStatus: () =>
      call<AiSettings>(
        mode,
        baseUrl,
        "/settings/ai/status",
        undefined,
        mockAiSettings,
        normalizeAiSettings,
      ),

    aiProviders: () =>
      call<AiProvidersResult>(
        mode,
        baseUrl,
        "/settings/ai/providers",
        undefined,
        mockAiProviders(),
        normalizeAiProviders,
      ),

    aiModels: (provider: AiProvider) =>
      call<AiModelsResult>(
        mode,
        baseUrl,
        `/settings/ai/models?provider=${encodeURIComponent(provider)}`,
        undefined,
        mockAiModels(provider),
        normalizeAiModels,
      ),

    aiModelsRefresh: (provider: "gemini" | "openai" | "anthropic") =>
      call<AiModelsResult>(
        mode,
        baseUrl,
        "/settings/ai/models/refresh",
        { method: "POST", body: JSON.stringify({ provider }) },
        { ...mockAiModels(provider), source: "provider_api" },
        normalizeAiModels,
      ),

    aiSettingsSave: (payload: AiSettingsPayload) =>
      call<AiSettings>(
        mode,
        baseUrl,
        "/settings/ai",
        { method: "POST", body: JSON.stringify(payload) },
        mockSavedAiSettings(payload),
        normalizeAiSettings,
      ),

    aiSettingsTest: (payload: AiSettingsTestPayload = {}) =>
      call<AiSettingsTestResult>(
        mode,
        baseUrl,
        "/settings/ai/test",
        { method: "POST", body: JSON.stringify(payload) },
        mockAiSettingsTest(payload),
        normalizeAiSettingsTest,
      ),

    aiSettingsDelete: (provider: AiSettings["provider"]) =>
      call<AiSettings>(
        mode,
        baseUrl,
        `/settings/ai?provider=${encodeURIComponent(provider)}`,
        { method: "DELETE" },
        {
          ...mockAiSettings,
          provider: "gemini",
          model: "gemini-2.5-flash",
          configured: false,
          status: "not_configured",
        },
        normalizeAiSettings,
      ),

    localAiHealth: (payload: {
      provider: LocalAiProviderId;
      endpoint: string;
      advanced_remote_opt_in?: boolean;
      api_key?: string;
    }) =>
      call<LocalAiHealth>(
        mode,
        baseUrl,
        "/ai/local/health",
        { method: "POST", body: JSON.stringify(payload) },
        {
          provider: payload.provider,
          endpoint: payload.endpoint,
          status: "offline",
          latency_ms: null,
          models: [],
          capabilities: ["explicit_endpoint_only"],
          checked_at: new Date().toISOString(),
          message: tx("Modo demo não consulta servidores locais."),
        },
      ),

    resumeExtract: (resume_text: string) =>
      call<ResumeExtractResult>(
        mode,
        baseUrl,
        "/resume/extract",
        {
          method: "POST",
          body: JSON.stringify({ resume_text, source_type: "text", include_raw_text: false }),
        },
        {
          profile: { ...mockResume },
          confidence: 0.84,
          provider_used: "local",
          requested_provider: "local",
          analysis_mode: "local",
          fallback_used: false,
        },
        normalizeResumeExtract,
      ),

    jobExtract: (job_text: string, source_url?: string) =>
      call<JobExtractResult>(
        mode,
        baseUrl,
        "/job/extract",
        { method: "POST", body: JSON.stringify({ job_text, source_url, include_raw_text: false }) },
        {
          job: { ...mockJob },
          confidence: 0.8,
          provider_used: "local",
          requested_provider: "local",
          analysis_mode: "local",
          fallback_used: false,
        },
        normalizeJobExtract,
      ),

    matchAnalyze: (payload: { resume_text: string; job_text: string }) =>
      call<MatchAnalyzeResult>(
        mode,
        baseUrl,
        "/match/analyze",
        { method: "POST", body: JSON.stringify(payload) },
        {
          provider_used: "local",
          requested_provider: "local",
          analysis_mode: "local",
          fallback_used: false,
          local_first: true,
          analysis: { ...mockMatch },
        },
        normalizeMatchEnvelope,
      ),

    atsAnalyze: (payload: { resume_text: string; job_text: string; job_keywords?: string[] }) =>
      call<AtsReview>(
        mode,
        baseUrl,
        "/ats/analyze",
        { method: "POST", body: JSON.stringify(payload) },
        mockAts,
        normalizeAts,
      ),

    /** Reads a file for review; the API stores nothing. */
    resumeReadFile: (fileName: string, contentBase64: string) =>
      call<ResumeFileReading>(
        mode,
        baseUrl,
        "/resume/read-file",
        {
          method: "POST",
          body: JSON.stringify({ file_name: fileName, content_base64: contentBase64 }),
        },
        {
          file_name: fileName,
          document_type: demoDocumentType(fileName),
          status: "accepted",
          pages: [{ number: 1, text: SAMPLE_RESUME }],
          section_titles: [],
          readability: mockReadability,
        },
      ),

    resumeTailor: (payload: {
      target_role: string;
      target_company?: string;
      job_text?: string;
      evidence_text?: string;
    }) =>
      call<ResumeTailorResult>(
        mode,
        baseUrl,
        "/resume/tailor",
        { method: "POST", body: JSON.stringify(payload) },
        {
          safe_to_export: true,
          tailor: { ...mockTailor },
          provider_used: "local",
          requested_provider: "local",
          analysis_mode: "local",
          fallback_used: false,
          ai_suggestions: [],
          confirmed_facts_used: 0,
          confirmed_facts_total: 0,
        },
        normalizeTailorEnvelope,
      ),

    githubAnalyze: (payload: { repo_url: string; target_role?: string }) =>
      call<GithubAnalyzeResult>(
        mode,
        baseUrl,
        "/github/repo/analyze",
        { method: "POST", body: JSON.stringify({ mode: "full", ...payload }) },
        {
          report: { ...mockGithub },
          provider_used: "local",
          requested_provider: "local",
          analysis_mode: "local",
          fallback_used: false,
        },
        normalizeGithubEnvelope,
      ),

    trackerJobs: () =>
      call<TrackerJobsResult>(
        mode,
        baseUrl,
        "/tracker/jobs",
        undefined,
        {
          jobs: demoTrackerJobs(),
          context_summary: "",
          job_contexts: {},
        },
        normalizeTrackerJobs,
      ),

    trackerCreate: (payload: NewTrackerJob) =>
      call<{ job: TrackerJob }>(
        mode,
        baseUrl,
        "/tracker/jobs",
        {
          method: "POST",
          // The API contract forbids unknown fields; the frontend's `source` is the API's
          // `source_url` (read back as `source` by normalizeTrackerJob). Sending the frontend
          // object as-is answered 422 for every manual application in API Real mode.
          body: JSON.stringify(trackerCreateBody(payload)),
        },
        {
          job: rememberDemoJob(mode, {
            id: `job_${Math.random().toString(36).slice(2, 8)}`,
            title: payload.title ?? tx("Nova vaga"),
            company: payload.company ?? "-",
            source: payload.source,
            status: payload.status ?? "found",
            match_score: payload.match_score,
            ats_score: payload.ats_score,
            created_at: new Date().toISOString().slice(0, 10),
            updated_at: new Date().toISOString().slice(0, 10),
            notes: payload.notes,
          }),
        },
        normalizeTrackerJobEnvelope,
      ),

    trackerUpdate: (id: string, patch: Partial<TrackerJob>) =>
      call<{ job: TrackerJob }>(
        mode,
        baseUrl,
        `/tracker/jobs/${id}`,
        { method: "PATCH", body: JSON.stringify(patch) },
        {
          job: demoUpdatedJob(mode, id, patch),
        },
        normalizeTrackerJobEnvelope,
      ),

    trackerMetrics: () =>
      call<TrackerMetrics>(
        mode,
        baseUrl,
        "/tracker/metrics",
        undefined,
        mockMetrics,
        normalizeTrackerMetrics,
      ),
    trackerRequirements: () =>
      call<TrackerRequirements>(
        mode,
        baseUrl,
        "/tracker/requirements",
        undefined,
        mockRequirements,
        normalizeTrackerRequirements,
      ),
    trackerFunnel: () =>
      call<TrackerFunnel>(
        mode,
        baseUrl,
        "/tracker/funnel",
        undefined,
        mockFunnel,
        normalizeTrackerFunnel,
      ),
    trackerSources: () =>
      call<TrackerSources>(
        mode,
        baseUrl,
        "/tracker/sources",
        undefined,
        mockSources,
        normalizeTrackerSources,
      ),

    applicationLabJobs: (selected = "") =>
      call<ApplicationLabJobsResult>(
        mode,
        baseUrl,
        `/application-lab/jobs?selected=${encodeURIComponent(selected)}`,
        undefined,
        { items: mockLabJobs },
      ),
    compareJobs: (jobSnapshotIds: string[]) =>
      call<JobComparison>(
        mode,
        baseUrl,
        "/application-lab/jobs/compare",
        { method: "POST", body: JSON.stringify({ job_snapshot_ids: jobSnapshotIds }) },
        {
          resume_title: mockMasterResume.title,
          jobs: mockComparedJobs.filter((job) => jobSnapshotIds.includes(job.job_snapshot_id)),
        },
      ),
    applicationLabSessions: (limit = 25, offset = 0) =>
      call<ApplicationLabSessionsResult>(
        mode,
        baseUrl,
        `/application-lab/sessions?limit=${limit}&offset=${offset}`,
        undefined,
        {
          items: [mockLabSession],
          jobs: mockLabJobs,
          pagination: { limit, offset, total: 1, has_more: false },
        },
      ),
    applicationLabSession: (sessionId: string) =>
      call<ApplicationLabDetail>(
        mode,
        baseUrl,
        `/application-lab/sessions/${encodeURIComponent(sessionId)}`,
        undefined,
        mockLabDetail,
      ),
    applicationLabCreate: (payload: {
      profile_id?: string;
      master_resume_id?: string;
      job_id?: string;
      job_snapshot_id?: string;
      selected_context_refs?: string[];
    }) =>
      call<ApplicationLabDetail>(
        mode,
        baseUrl,
        "/application-lab/sessions",
        { method: "POST", body: JSON.stringify(payload) },
        {
          ...mockLabDetail,
          session: {
            ...mockLabSession,
            ...payload,
            status: payload.master_resume_id && payload.job_snapshot_id ? "ready" : "draft",
          },
        },
      ),
    applicationLabUpdate: (
      sessionId: string,
      payload: Partial<{
        profile_id: string;
        master_resume_id: string;
        job_id: string;
        job_snapshot_id: string;
        current_step: number;
        status: import("./types").ApplicationLabStatus;
        selected_context_refs: string[];
      }>,
    ) =>
      call<ApplicationLabDetail>(
        mode,
        baseUrl,
        `/application-lab/sessions/${encodeURIComponent(sessionId)}`,
        { method: "PATCH", body: JSON.stringify(payload) },
        {
          ...mockLabDetail,
          session: {
            ...mockLabSession,
            ...payload,
            invalidated_steps:
              payload.job_snapshot_id && payload.job_snapshot_id !== mockLabSession.job_snapshot_id
                ? [5, 6, 7, 8, 9, 10]
                : mockLabSession.invalidated_steps,
          },
          analysis_bundle:
            payload.job_snapshot_id && payload.job_snapshot_id !== mockLabSession.job_snapshot_id
              ? {
                  ...mockAnalysisBundle,
                  status: "stale",
                  stale_reason: "job_snapshot_changed",
                }
              : mockAnalysisBundle,
        },
      ),
    applicationLabCancel: (sessionId: string) =>
      call<ApplicationLabDetail>(
        mode,
        baseUrl,
        `/application-lab/sessions/${encodeURIComponent(sessionId)}/cancel`,
        { method: "POST", body: "{}" },
        { ...mockLabDetail, session: { ...mockLabSession, status: "cancelled" } },
      ),
    applicationLabAnalyze: (sessionId: string, useAi = false) =>
      call<ApplicationLabAnalyzeResult>(
        mode,
        baseUrl,
        `/application-lab/sessions/${encodeURIComponent(sessionId)}/analyze`,
        { method: "POST", body: JSON.stringify({ use_ai: useAi }) },
        mockLabAnalyze,
      ),
    applicationLabReviewSuggestion: (
      sessionId: string,
      suggestionId: string,
      action: "accept" | "edit" | "reject" | "undo",
      editedValue = "",
    ) => {
      const status = {
        accept: "accepted",
        edit: "edited",
        reject: "rejected",
        undo: "pending",
      }[action] as ApplicationSuggestion["status"];
      const suggestion =
        mockSuggestions.find((item) => item.suggestion_id === suggestionId) ?? mockSuggestions[0]!;
      return call<ApplicationSuggestion>(
        mode,
        baseUrl,
        `/application-lab/sessions/${encodeURIComponent(sessionId)}/suggestions/${encodeURIComponent(suggestionId)}/${action}`,
        {
          method: "POST",
          body: JSON.stringify(action === "edit" ? { edited_value: editedValue } : {}),
        },
        { ...suggestion, status, edited_value: editedValue },
      );
    },
    applicationLabCreateVariant: (sessionId: string, title = "") =>
      call<ResumeVariant>(
        mode,
        baseUrl,
        `/application-lab/sessions/${encodeURIComponent(sessionId)}/variant`,
        { method: "POST", body: JSON.stringify({ title }) },
        { ...mockVariant, title: title || mockVariant.title },
      ),
    applicationLabCreateKit: (sessionId: string) =>
      call<{ kit: ApplicationKit; snapshot_id: string }>(
        mode,
        baseUrl,
        `/application-lab/sessions/${encodeURIComponent(sessionId)}/kit`,
        { method: "POST", body: "{}" },
        { kit: mockKit, snapshot_id: "kit-snapshot-demo" },
      ),
    applicationLabReviewKitItem: (
      sessionId: string,
      itemId: string,
      status: ApplicationKitItem["status"],
      editedContent = "",
    ) => {
      const item =
        mockKit.items.find((candidate) => candidate.item_id === itemId) ?? mockKit.items[0]!;
      return call<{ item: ApplicationKitItem }>(
        mode,
        baseUrl,
        `/application-lab/sessions/${encodeURIComponent(sessionId)}/kit/items/${encodeURIComponent(itemId)}/review`,
        {
          method: "POST",
          body: JSON.stringify({ status, edited_content: editedContent }),
        },
        { item: { ...item, status, edited_content: editedContent } },
      );
    },
    applicationLabExportKit: (sessionId: string) =>
      call<{ application_kit_id: string; items: Record<string, string> }>(
        mode,
        baseUrl,
        `/application-lab/sessions/${encodeURIComponent(sessionId)}/kit/export`,
        undefined,
        {
          application_kit_id: mockKit.application_kit_id,
          items: Object.fromEntries(
            mockKit.items
              .filter((item) => item.status === "accepted" || item.status === "edited")
              .map((item) => [item.type, item.edited_content || item.content]),
          ),
        },
      ),
    applicationLabCreatePlan: (sessionId: string, periodDays: 7 | 14 | 30) =>
      call<ApplicationActionPlan>(
        mode,
        baseUrl,
        `/application-lab/sessions/${encodeURIComponent(sessionId)}/action-plan`,
        { method: "POST", body: JSON.stringify({ period_days: periodDays }) },
        { ...mockPlan, period_days: periodDays },
      ),
    applicationLabSaveTracker: (
      sessionId: string,
      payload: { privacy_acknowledged: boolean; source_capture_id?: string },
    ) =>
      call<{ tracker_application_id: string; session: typeof mockLabSession }>(
        mode,
        baseUrl,
        `/application-lab/sessions/${encodeURIComponent(sessionId)}/tracker`,
        { method: "POST", body: JSON.stringify(payload) },
        {
          tracker_application_id: "tracker-demo",
          session: {
            ...mockLabSession,
            status: "completed",
            current_step: 10,
            tracker_application_id: "tracker-demo",
          },
        },
      ),

    resumeStudioMaster: () =>
      call<{ resume: MasterResume }>(mode, baseUrl, "/resume-studio/master", undefined, {
        resume: mockMasterResume,
      }),
    resumeStudioMasterFromProfile: () =>
      call<{ resume: MasterResume }>(
        mode,
        baseUrl,
        "/resume-studio/master/from-profile",
        { method: "POST", body: JSON.stringify({}) },
        { resume: mockMasterResume },
      ),
    resumeStudioProfileUpdates: () =>
      call<ProfileUpdatesResult>(
        mode,
        baseUrl,
        "/resume-studio/master/profile-updates",
        undefined,
        {
          master_resume_id: mockMasterResume.master_resume_id,
          items: [
            {
              item_id: "profile-demo-language",
              item_type: "language",
              title: tx("Inglês intermediário (DEMO)"),
              subtitle: "",
              section_title: tx("Idiomas"),
            },
          ],
          changed: [
            {
              item_id: "profile-demo-project",
              item_type: "project",
              title: tx("Projeto de extensão (DEMO)"),
              section_title: tx("Projetos"),
              changes: [
                {
                  field: "content",
                  in_master: tx("Projeto acadêmico de extensão."),
                  in_profile: tx(
                    "Projeto de extensão com 120 pessoas atendidas (exemplo fictício).",
                  ),
                },
              ],
            },
          ],
        },
      ),
    resumeStudioRefreshProfileFacts: (itemIds: string[]) =>
      call<{ resume: MasterResume }>(
        mode,
        baseUrl,
        "/resume-studio/master/profile-refresh",
        { method: "POST", body: JSON.stringify({ item_ids: itemIds }) },
        { resume: mockMasterResume },
      ),
    resumeStudioApplyProfileUpdates: (itemIds: string[]) =>
      call<{ resume: MasterResume }>(
        mode,
        baseUrl,
        "/resume-studio/master/profile-updates",
        { method: "POST", body: JSON.stringify({ item_ids: itemIds }) },
        { resume: mockMasterResume },
      ),
    resumeStudioSaveMaster: (
      resume: MasterResume,
      // replacing: the Master the person saw and confirmed replacing with this resume
      replacing?: Pick<MasterResume, "updated_at">,
    ) =>
      call<{ resume: MasterResume }>(
        mode,
        baseUrl,
        "/resume-studio/master",
        {
          method: "PUT",
          body: JSON.stringify(
            replacing
              ? { resume, replace_existing: true, expected_updated_at: replacing.updated_at }
              : { resume },
          ),
        },
        { resume },
      ),
    resumeStudioIngest: (fileName: string, contentBase64: string) =>
      call<ResumeIngestionResult>(
        mode,
        baseUrl,
        "/resume-studio/ingest",
        {
          method: "POST",
          body: JSON.stringify({ file_name: fileName, content_base64: contentBase64 }),
        },
        {
          document: {
            document_id: "document-demo",
            document_type: demoDocumentType(fileName),
            media_type: demoDocumentMediaType(fileName),
            byte_size: Math.floor((contentBase64.length * 3) / 4),
            status: "needs_review",
            text_blocks: [tx("Conteúdo fictício para demonstrar a revisão da importação.")],
            pages: [{ number: 1, text: tx("Conteúdo fictício do modo DEMO.") }],
            sections: [],
            structured_data: {},
            source_hash: "demo-source-hash",
            warnings: [tx("DEMO: o arquivo não foi enviado nem persistido.")],
            provenance: [
              {
                source: "local_upload",
                source_ref: `fixture://document/${fileName}`,
                extraction_method: demoDocumentType(fileName) === "pdf" ? "pdfium" : "local_parser",
                location: { file_name: fileName, page: 1 },
              },
            ],
            readability: mockReadability,
          },
          master_resume_draft: {
            ...mockMasterResume,
            title: tx`Rascunho DEMO · ${fileName}`,
            source_type: demoResumeSourceType(fileName),
            source_refs: ["fixture://resume-import/demo"],
          },
        },
      ),
    resumeStudioVariants: (masterResumeId = "", limit = 25, offset = 0) =>
      call<ResumeVariantsResult>(
        mode,
        baseUrl,
        `/resume-studio/variants?master_resume_id=${encodeURIComponent(masterResumeId)}&limit=${limit}&offset=${offset}`,
        undefined,
        {
          items: [mockVariant],
          pagination: { limit, offset, total: 1, has_more: false },
        },
      ),
    resumeStudioVariant: (variantId: string) =>
      call<{ variant: ResumeVariant }>(
        mode,
        baseUrl,
        `/resume-studio/variants/${encodeURIComponent(variantId)}`,
        undefined,
        { variant: mockVariant },
      ),
    resumeStudioSaveVariant: (variant: ResumeVariant) =>
      call<{ variant: ResumeVariant }>(
        mode,
        baseUrl,
        "/resume-studio/variants",
        { method: "POST", body: JSON.stringify({ variant }) },
        { variant },
      ),
    /** With expectedUpdatedAt the API answers 409 if the variant was saved elsewhere since. */
    resumeStudioUpdateVariant: (
      variantId: string,
      patch: Partial<ResumeVariant>,
      expectedUpdatedAt?: string,
    ) =>
      call<{ variant: ResumeVariant }>(
        mode,
        baseUrl,
        `/resume-studio/variants/${encodeURIComponent(variantId)}`,
        {
          method: "PATCH",
          body: JSON.stringify(
            expectedUpdatedAt ? { ...patch, expected_updated_at: expectedUpdatedAt } : patch,
          ),
        },
        { variant: { ...mockVariant, ...patch, updated_at: new Date().toISOString() } },
      ),
    resumeStudioTemplates: () =>
      call<{ items: ResumeTemplate[] }>(mode, baseUrl, "/resume-studio/templates", undefined, {
        items: mockTemplates,
      }),
    resumeStudioExport: (
      variantId: string,
      format: ResumeExportFormat,
      templateId: string,
      pageSize: "A4" | "Letter" = "A4",
    ) =>
      call<ResumeExportResult>(
        mode,
        baseUrl,
        `/resume-studio/variants/${encodeURIComponent(variantId)}/export`,
        {
          method: "POST",
          body: JSON.stringify({ format, template_id: templateId, page_size: pageSize }),
        },
        {
          export: {
            export_id: `export-demo-${format}`,
            master_resume_id: mockMasterResume.master_resume_id,
            resume_variant_id: variantId,
            template_id: templateId,
            format,
            status: "ready",
            file_name:
              format === "json_resume" ? "curriculo-demo.resume.json" : `curriculo-demo.${format}`,
            content_hash: `demo-content-hash-${format}`,
            warnings: [
              tx("DEMO: artefato fictício; nenhum documento real foi lido ou persistido."),
            ],
            created_at: new Date().toISOString(),
          },
          payload:
            format === "json_resume"
              ? {
                  basics: {
                    label: mockMasterResume.target_role,
                    summary: mockMasterResume.summary,
                  },
                  work: [
                    {
                      name: tx("Projeto de qualidade"),
                      summary: mockMasterResume.sections[0]?.entries[0]?.content,
                    },
                  ],
                }
              : {
                  content_base64:
                    format === "pdf"
                      ? "JVBERi0xLjQKJSBTb3R1SGlyZSBkZW1vIGZpY3RpY2lvCiUlRU9GCg=="
                      : "UEsDBAoAAAAAAFNvdHVIaXJlIGRlbW8gZmljdGljaW8=",
                  media_type:
                    format === "pdf"
                      ? "application/pdf"
                      : "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                  byte_size: 34,
                  page_size: pageSize,
                  canonical_content_hash: "demo-canonical-content-hash",
                },
        },
      ),

    professionalAssets: (assetType = "", sessionId = "", limit = 50, offset = 0) =>
      call<ProfessionalAssetsResult>(
        mode,
        baseUrl,
        `/professional-assets?asset_type=${encodeURIComponent(assetType)}&session_id=${encodeURIComponent(sessionId)}&limit=${limit}&offset=${offset}`,
        undefined,
        {
          items: mockProfessionalAssets().filter(
            (asset) =>
              (!assetType || asset.asset_type === assetType) &&
              (!sessionId || asset.application_lab_session_id === sessionId),
          ),
          limit,
          offset,
        },
      ),
    professionalAssetCreate: (asset: ProfessionalAsset) =>
      call<{ asset: ProfessionalAsset }>(
        mode,
        baseUrl,
        "/professional-assets",
        { method: "POST", body: JSON.stringify({ asset }) },
        { asset },
      ),
    professionalAssetUpdate: (assetId: string, patch: { title?: string; content?: string }) => {
      const asset =
        mockProfessionalAssets().find((item) => item.asset_id === assetId) ??
        mockProfessionalAssets()[0]!;
      return call<{ asset: ProfessionalAsset }>(
        mode,
        baseUrl,
        `/professional-assets/${encodeURIComponent(assetId)}`,
        { method: "PATCH", body: JSON.stringify(patch) },
        { asset: { ...asset, ...patch, updated_at: new Date().toISOString() } },
      );
    },
    professionalAssetChangeStatus: (
      assetId: string,
      status: ProfessionalAssetStatus,
      content?: string,
    ) => {
      const asset =
        mockProfessionalAssets().find((item) => item.asset_id === assetId) ??
        mockProfessionalAssets()[0]!;
      return call<{ asset: ProfessionalAsset }>(
        mode,
        baseUrl,
        `/professional-assets/${encodeURIComponent(assetId)}/status`,
        { method: "POST", body: JSON.stringify({ status, content }) },
        {
          asset: {
            ...asset,
            status,
            content: content ?? asset.content,
            updated_at: new Date().toISOString(),
          },
        },
      );
    },

    aiQualitySummary: () =>
      call<AiQualitySummary>(mode, baseUrl, "/ai/quality/summary", undefined, mockAiQualitySummary),
    aiQualityRuns: () => call<AiRunsPage>(mode, baseUrl, "/ai/quality/runs", undefined, mockAiRuns),
    aiQualityProviders: () =>
      call<{ items: AiProviderComparison[] }>(mode, baseUrl, "/ai/quality/providers", undefined, {
        items: mockProviderComparison,
      }),
    aiQualityPrompts: () =>
      call<{ items: AiPromptQuality[] }>(mode, baseUrl, "/ai/quality/prompts", undefined, {
        items: mockPromptQuality,
      }),
    aiQualityBenchmarks: () =>
      call<{ items: AiBenchmarkSummary[] }>(mode, baseUrl, "/ai/quality/benchmarks", undefined, {
        items: mockBenchmarks,
      }),
    aiFeedback: () => call<AiFeedbackPage>(mode, baseUrl, "/ai/feedback", undefined, mockFeedback),
    aiFeedbackCreate: (payload: {
      run_id: string;
      task_id: string;
      rating: AiFeedback["rating"];
      decision: AiFeedback["decision"];
      edited: boolean;
      unsupported_claim: boolean;
      comment: string;
    }) =>
      call<AiFeedback>(
        mode,
        baseUrl,
        "/ai/feedback",
        { method: "POST", body: JSON.stringify(payload) },
        {
          feedback_id: `demo-feedback-${Date.now()}`,
          ...payload,
          created_at: new Date().toISOString(),
        },
      ),
    aiFeedbackDelete: (feedbackId: string) =>
      call<{ deleted: boolean }>(
        mode,
        baseUrl,
        `/ai/feedback/${encodeURIComponent(feedbackId)}`,
        { method: "DELETE" },
        { deleted: true },
      ),
    outcomesSummary: () =>
      call<OutcomeSummary>(mode, baseUrl, "/outcomes/summary", undefined, mockOutcomeSummary),

    authenticatedBrowserStatus: (browser_cdp_url = "http://127.0.0.1:9222") =>
      call<AuthenticatedBrowserStatus>(
        mode,
        baseUrl,
        `/sources/authenticated-browser/status?browser_cdp_url=${encodeURIComponent(browser_cdp_url)}`,
        undefined,
        {
          available: false,
          endpoint: browser_cdp_url,
          browser: "Demo",
          message: tx("Modo Demo: nenhum navegador real foi aberto."),
        },
        normalizeAuthenticatedBrowserStatus,
      ),

    authenticatedBrowserLaunch: (payload: { start_url: string; browser_cdp_url: string }) =>
      call<AuthenticatedBrowserStatus>(
        mode,
        baseUrl,
        "/sources/authenticated-browser/launch",
        { method: "POST", body: JSON.stringify(payload) },
        {
          available: true,
          endpoint: payload.browser_cdp_url,
          browser: tx("Chromium Demo"),
          message: tx("Modo Demo: navegador autenticado simulado."),
        },
        normalizeAuthenticatedBrowserStatus,
      ),

    authenticatedBrowserCollect: (payload: {
      name: string;
      url: string;
      browser_cdp_url: string;
      max_items: number;
      max_pages: number;
      authorized_use: boolean;
      authorization_reference: string;
    }) =>
      call<AuthenticatedBrowserCollectResult>(
        mode,
        baseUrl,
        "/sources/authenticated-browser/collect",
        { method: "POST", body: JSON.stringify(payload) },
        {
          new_count: 2,
          duplicate_count: 0,
          updated_count: 0,
          failures: [],
          opportunities: [
            {
              title: tx("Backend Developer Python"),
              company: tx("Empresa Demo"),
              source_url: payload.url,
              confidence: 0.86,
            },
            {
              title: tx("Data Analyst Júnior"),
              company: tx("Startup Demo"),
              source_url: payload.url,
              confidence: 0.79,
            },
          ],
        },
        normalizeAuthenticatedBrowserCollect,
      ),

    extensionStatus: () =>
      call<ExtensionStatus>(
        mode,
        baseUrl,
        "/extension/status",
        undefined,
        {
          available: true,
          companion_url: "http://127.0.0.1:8765",
          capture_count: 3,
          last_capture_at: new Date().toISOString(),
          message: tx("Modo Demo: capturas fictícias da extensão local."),
          profile_available: true,
          profile_summary: tx("Resumo seguro demo do Perfil Universal."),
          enabled_flows: ["job", "public_exam", "github", "profile_evidence"],
          ai_provider_status: "local",
          extension_version: "0.12.1",
          companion_version: "2.4.1",
          api_version: "v1",
          compatible: true,
          capabilities: ["capture.snapshot", "queue.retry", "jobposting.jsonld"],
        },
        normalizeExtensionStatus,
      ),

    extensionHandshake: (extension_version = "0.12.1") =>
      call<ExtensionHandshake>(
        mode,
        baseUrl,
        "/extension/handshake",
        { method: "POST", body: JSON.stringify({ extension_version }) },
        {
          extension_version,
          companion_version: "2.4.1",
          api_version: "v1",
          app_version: "2.4.1",
          capabilities: ["capture.snapshot", "queue.retry", "jobposting.jsonld"],
          compatible: true,
          warnings: [],
          min_supported_extension_version: "0.9.1",
          max_tested_extension_version: "0.12.1",
          min_supported_companion_version: "1.9.5",
        },
        normalizeExtensionHandshake,
      ),

    extensionCaptures: () =>
      call<ExtensionCapturesResult>(
        mode,
        baseUrl,
        "/extension/captures",
        undefined,
        {
          captures: [
            {
              id: "demo-capture-1",
              title: tx("Backend Python Demo"),
              company: tx("Empresa Demo"),
              url: "https://example.invalid/jobs/backend",
              domain: "example.invalid",
              kind: "job",
              source: tx("Extensão local demo"),
              status: "captured",
              profile_candidate_count: 2,
              context_signal: tx("Vaga pode atualizar objetivos, preferências ou gaps revisáveis."),
              snapshot_id: "job-snapshot-demo",
              captured_at: new Date().toISOString(),
              updated_at: new Date().toISOString(),
            },
            {
              id: "demo-capture-public-exam",
              title: tx("Edital 01/2026 - Analista Administrativo"),
              company: "",
              url: "https://example.invalid/editais/edital-01-2026",
              domain: "example.invalid",
              kind: "public_exam",
              source: tx("Extensão local demo"),
              status: "captured",
              profile_candidate_count: 0,
              context_signal: tx(
                "Edital/concurso capturado para importação revisável; não altera o Perfil automaticamente.",
              ),
              captured_at: new Date().toISOString(),
              updated_at: new Date().toISOString(),
            },
            {
              id: "demo-capture-2",
              title: "fictitious-api-lab",
              company: "GitHub",
              url: "https://github.com/example/fictitious-api-lab",
              domain: "github.com",
              kind: "github_repo",
              source: tx("Extensão local demo"),
              status: "analyzed",
              profile_candidate_count: 2,
              context_signal: tx("Projeto pode gerar evidências revisáveis para o Perfil."),
              captured_at: new Date().toISOString(),
              updated_at: new Date().toISOString(),
            },
          ],
        },
        normalizeExtensionCaptures,
      ),

    extensionContext: () =>
      call<ExtensionContextResult>(
        mode,
        baseUrl,
        "/extension/context",
        undefined,
        {
          context_summary: tx("Demo: objetivos, capturas e projetos locais a revisar."),
          message: tx("Modo Demo: contexto da extensão pronto."),
        },
        normalizeExtensionContext,
      ),

    extensionCaptureProfileCandidates: (capture_id: string) =>
      call<ExtensionProfileCandidatesResult>(
        mode,
        baseUrl,
        `/extension/captures/${capture_id}/profile-candidates`,
        { method: "POST" },
        mockExtensionProfileCandidates(capture_id),
        normalizeExtensionProfileCandidates,
      ),

    extensionCaptureAddToProfile: (capture_id: string, candidate_ids: string[]) =>
      call<ExtensionAddToProfileResult>(
        mode,
        baseUrl,
        `/extension/captures/${capture_id}/add-to-profile`,
        {
          method: "POST",
          body: JSON.stringify({ candidate_ids, privacy_acknowledged: true }),
        },
        {
          capture_id,
          added: mockExtensionProfileCandidates(capture_id).candidates.filter(
            (item) => candidate_ids.length === 0 || candidate_ids.includes(item.item_id),
          ),
          skipped: [],
          message: tx("Modo Demo: itens selecionados adicionados ao Perfil."),
        },
        normalizeExtensionAddToProfile,
      ),

    extensionProjectProfileCandidates: (project_id: string) =>
      call<ExtensionProfileCandidatesResult>(
        mode,
        baseUrl,
        `/extension/projects/${project_id}/profile-candidates`,
        { method: "POST" },
        { ...mockExtensionProfileCandidates(project_id), project_id },
        normalizeExtensionProfileCandidates,
      ),

    extensionProjectAddToProfile: (project_id: string, candidate_ids: string[]) =>
      call<ExtensionAddToProfileResult>(
        mode,
        baseUrl,
        `/extension/projects/${project_id}/add-to-profile`,
        {
          method: "POST",
          body: JSON.stringify({ candidate_ids, privacy_acknowledged: true }),
        },
        {
          project_id,
          added: mockExtensionProfileCandidates(project_id).candidates.filter(
            (item) => candidate_ids.length === 0 || candidate_ids.includes(item.item_id),
          ),
          skipped: [],
          message: tx("Modo Demo: projeto adicionado ao Perfil."),
        },
        normalizeExtensionAddToProfile,
      ),

    extensionImportJob: (capture_id: string) =>
      call<ExtensionImportJobResult>(
        mode,
        baseUrl,
        "/extension/import/job",
        { method: "POST", body: JSON.stringify({ capture_id }) },
        { capture_id, job: { ...mockJob }, message: tx("Modo Demo: captura enviada para Vaga.") },
        normalizeExtensionImportJob,
      ),

    extensionImportTracker: (capture_id: string) =>
      call<ExtensionImportTrackerResult>(
        mode,
        baseUrl,
        "/extension/import/tracker",
        { method: "POST", body: JSON.stringify({ capture_id, privacy_acknowledged: true }) },
        {
          capture_id,
          tracker_id: `job_${Math.random().toString(36).slice(2, 8)}`,
          message: tx("Modo Demo: captura salva em Candidaturas."),
          provider: "local",
        },
        normalizeExtensionImportTracker,
      ),

    extensionImportGithub: (capture_id: string) =>
      call<ExtensionImportGithubResult>(
        mode,
        baseUrl,
        "/extension/import/github",
        { method: "POST", body: JSON.stringify({ capture_id }) },
        {
          capture_id,
          report: { ...mockGithub },
          message: tx("Modo Demo: captura enviada para Análise de GitHub."),
        },
        normalizeExtensionImportGithub,
      ),

    extensionImportPublicExam: (capture_id: string, use_ai = false) =>
      call<ExtensionImportPublicExamResult>(
        mode,
        baseUrl,
        "/extension/import/public-exam",
        { method: "POST", body: JSON.stringify({ capture_id, use_ai }) },
        {
          capture_id,
          draft: mockPublicExamImport({ text: tx("Cargo: Analista Administrativo"), use_ai }),
          message: tx("Modo Demo: captura enviada para Editais/Concursos."),
        },
        normalizeExtensionImportPublicExam,
      ),

    extensionPatchCapture: (capture_id: string, status: string) =>
      call<ExtensionCapturePatchResult>(
        mode,
        baseUrl,
        `/extension/captures/${capture_id}`,
        { method: "PATCH", body: JSON.stringify({ status }) },
        {
          capture: {
            ...(mockSourceImports().items[2]
              ? {
                  id: "demo-capture-1",
                  title: tx("Backend Python Demo"),
                  company: tx("Empresa Demo"),
                  url: "https://example.invalid/jobs/backend",
                  domain: "example.invalid",
                  kind: "job",
                  source: tx("Extensão local demo"),
                  status,
                }
              : {}),
          } as ExtensionCapturePatchResult["capture"],
          message: tx("Modo Demo: captura atualizada."),
        },
        normalizeExtensionPatchCapture,
      ),

    sourceImports: () =>
      call<SourceImportsResult>(
        mode,
        baseUrl,
        "/sources/imports",
        undefined,
        mockSourceImports(),
        normalizeSourceImports,
      ),

    sourceImportText: (payload: {
      text: string;
      url?: string;
      company?: string;
      title?: string;
      source_name?: string;
      notes?: string;
      use_ai?: boolean;
    }) =>
      call<SourceImportResult>(
        mode,
        baseUrl,
        "/sources/imports/text",
        { method: "POST", body: JSON.stringify(payload) },
        mockSourceImport(payload, "manual_text"),
        normalizeSourceImport,
      ),

    sourceImportUrl: (payload: {
      url: string;
      source_name?: string;
      notes?: string;
      use_ai?: boolean;
    }) =>
      call<SourceImportResult>(
        mode,
        baseUrl,
        "/sources/imports/url",
        { method: "POST", body: JSON.stringify(payload) },
        mockSourceImport(
          {
            text: tx(
              "Cargo: Backend Python Demo\nEmpresa: Empresa Demo\nRequisitos: Python e APIs.",
            ),
            url: payload.url,
            title: tx("Backend Python Demo"),
            company: tx("Empresa Demo"),
            source_name: payload.source_name || tx("Link manual demo"),
            notes: payload.notes,
          },
          "manual_url",
        ),
        normalizeSourceImport,
      ),

    sourceImportCsv: (payload: { csv_text: string; source_name?: string; use_ai?: boolean }) =>
      call<SourceImportResult>(
        mode,
        baseUrl,
        "/sources/imports/csv",
        { method: "POST", body: JSON.stringify(payload) },
        mockBatchImport("csv_import", payload.source_name || tx("CSV Manual")),
        normalizeSourceImport,
      ),

    sourceImportJson: (payload: {
      items?: Record<string, unknown>[];
      json_text?: string;
      source_name?: string;
      use_ai?: boolean;
    }) =>
      call<SourceImportResult>(
        mode,
        baseUrl,
        "/sources/imports/json",
        { method: "POST", body: JSON.stringify(payload) },
        mockBatchImport("json_import", payload.source_name || tx("JSON Manual")),
        normalizeSourceImport,
      ),

    sourcePatchCapture: (
      id: string,
      payload: { status?: string; notes?: string; duplicate_of?: string },
    ) =>
      call<SourceCaptureResult>(
        mode,
        baseUrl,
        `/sources/captures/${id}`,
        { method: "PATCH", body: JSON.stringify(payload) },
        {
          capture: {
            ...(mockSourceImports().items.find((item) => item.id === id) ??
              mockSourceImports().items[0]!),
            status: (payload.status as SourceCaptureResult["capture"]["status"]) || "reviewed",
            notes: payload.notes,
            duplicate_of: payload.duplicate_of,
          },
          message: tx("Modo Demo: item atualizado."),
        },
        normalizeSourceCaptureResult,
      ),

    sourceMergeCapture: (id: string, payload: { duplicate_of: string; notes?: string }) =>
      call<SourceCaptureResult>(
        mode,
        baseUrl,
        `/sources/captures/${id}/merge`,
        { method: "POST", body: JSON.stringify(payload) },
        {
          capture: {
            ...(mockSourceImports().items.find((item) => item.id === id) ??
              mockSourceImports().items[1]!),
            status: "archived",
            duplicate_of: payload.duplicate_of,
            notes: payload.notes || tx("Modo Demo: duplicata mesclada com histórico preservado."),
          },
          message: tx("Modo Demo: duplicata mesclada com histórico preservado."),
        },
        normalizeSourceCaptureResult,
      ),

    sourceImportCaptureJob: (id: string) =>
      call<SourceCaptureImportJobResult>(
        mode,
        baseUrl,
        `/sources/captures/${id}/import-job`,
        { method: "POST" },
        {
          capture: mockSourceImports().items[0]!,
          job: { ...mockJob },
          message: tx("Modo Demo: item importado para Vaga."),
        },
        normalizeSourceCaptureImportJob,
      ),

    sourceSaveCaptureTracker: (id: string) =>
      call<SourceCaptureSaveTrackerResult>(
        mode,
        baseUrl,
        `/sources/captures/${id}/save-tracker`,
        { method: "POST" },
        {
          capture: { ...mockSourceImports().items[0]!, status: "saved_to_tracker" },
          tracker_id: `job_${Math.random().toString(36).slice(2, 8)}`,
          message: tx("Modo Demo: item salvo em Candidaturas."),
        },
        normalizeSourceCaptureSaveTracker,
      ),

    sourceDedupe: () =>
      call<SourceDedupeResult>(
        mode,
        baseUrl,
        "/sources/dedupe",
        { method: "POST" },
        {
          duplicates: [
            {
              item_id: "source-demo-duplicate",
              duplicate_of: "source-demo-text",
              decision: "possible_duplicate",
              reason: tx("URL normalizada igual."),
              confidence: 0.92,
            },
          ],
        },
        normalizeSourceDedupe,
      ),

    sourceDirectory: (query = "") =>
      call<SourceDirectoryResult>(
        mode,
        baseUrl,
        `/sources/directory${query ? `?query=${encodeURIComponent(query)}` : ""}`,
        undefined,
        mockSourceDirectory(query),
        normalizeSourceDirectory,
      ),

    sourceExport: (payload: { format: "csv" | "json"; item_ids?: string[] }) =>
      call<SourceExportResult>(
        mode,
        baseUrl,
        "/sources/export",
        { method: "POST", body: JSON.stringify(payload) },
        mockSourceExport(payload.format, payload.item_ids),
        normalizeSourceExport,
      ),

    sourceStats: () =>
      call<SourceStats>(
        mode,
        baseUrl,
        "/sources/stats",
        undefined,
        {
          total: 4,
          duplicates: 1,
          errors: 0,
          saved_to_tracker: 1,
          by_status: { new: 2, duplicate: 1, saved_to_tracker: 1 },
          by_origin: { manual_text: 1, csv_import: 1, extension_capture: 1, public_feed: 1 },
        },
        normalizeSourceStats,
      ),

    radarWishlists: () =>
      call<RadarWishlistsResult>(
        mode,
        baseUrl,
        "/radar/wishlists",
        undefined,
        mockRadarWishlists(),
        normalizeRadarWishlists,
      ),

    radarCreateWishlist: (payload: Partial<JobWishlist>) =>
      call<RadarWishlistResult>(
        mode,
        baseUrl,
        "/radar/wishlists",
        { method: "POST", body: JSON.stringify(payload) },
        {
          wishlist: { ...mockRadarWishlists().wishlists[0]!, ...payload },
          message: tx("Modo Demo: wishlist criada."),
        },
        normalizeRadarWishlistResult,
      ),

    radarDraftWishlist: (payload: {
      free_text: string;
      use_profile_context?: boolean;
      language?: string;
    }) =>
      call<WishlistDraftResult>(
        mode,
        baseUrl,
        "/radar/wishlists/draft",
        { method: "POST", body: JSON.stringify(payload) },
        mockWishlistDraft(payload.free_text),
        normalizeWishlistDraft,
      ),

    radarSources: () =>
      call<RadarSourcesResult>(
        mode,
        baseUrl,
        "/radar/sources",
        undefined,
        mockRadarSources(),
        normalizeRadarSources,
      ),

    radarCreateSource: (payload: Partial<RadarSource>) =>
      call<RadarSourceResult>(
        mode,
        baseUrl,
        "/radar/sources",
        { method: "POST", body: JSON.stringify(payload) },
        {
          source: { ...mockRadarSources().sources[0]!, ...payload },
          message: tx("Modo Demo: fonte criada."),
        },
        normalizeRadarSourceResult,
      ),

    radarRun: (payload: {
      source_ids?: string[];
      wishlist_id?: string;
      resume_text?: string;
      keywords?: string[];
      use_ai?: boolean;
    }) =>
      call<RadarRunResult>(
        mode,
        baseUrl,
        "/radar/run",
        { method: "POST", body: JSON.stringify(payload) },
        mockRadarRun(payload),
        normalizeRadarRunResult,
      ),

    radarRuns: () =>
      call<RadarRunsResult>(
        mode,
        baseUrl,
        "/radar/runs",
        undefined,
        mockRadarRuns(),
        normalizeRadarRuns,
      ),

    radarSchedules: () =>
      call<RadarSchedulesResult>(
        mode,
        baseUrl,
        "/radar/schedules",
        undefined,
        mockRadarSchedules(),
        normalizeRadarSchedules,
      ),

    radarCreateSchedule: (payload: Partial<RadarSchedule>) =>
      call<RadarScheduleResult>(
        mode,
        baseUrl,
        "/radar/schedules",
        { method: "POST", body: JSON.stringify(payload) },
        {
          schedule: { ...mockRadarSchedules().schedules[0]!, ...payload },
          message: tx("Modo Demo: agendamento criado."),
        },
        normalizeRadarScheduleResult,
      ),

    radarPatchSchedule: (id: string, payload: Partial<RadarSchedule>) =>
      call<RadarScheduleResult>(
        mode,
        baseUrl,
        `/radar/schedules/${id}`,
        { method: "PATCH", body: JSON.stringify(payload) },
        {
          schedule: { ...mockRadarSchedules().schedules[0]!, schedule_id: id, ...payload },
          message: tx("Modo Demo: agendamento atualizado."),
        },
        normalizeRadarScheduleResult,
      ),

    radarDeleteSchedule: (id: string) =>
      call<RadarScheduleResult>(
        mode,
        baseUrl,
        `/radar/schedules/${id}`,
        { method: "DELETE" },
        {
          schedule: { ...mockRadarSchedules().schedules[0]!, schedule_id: id, enabled: false },
          message: tx("Modo Demo: agendamento pausado."),
        },
        normalizeRadarScheduleResult,
      ),

    radarRunScheduleNow: (id: string) =>
      call<RadarScheduledRunResult>(
        mode,
        baseUrl,
        `/radar/schedules/${id}/run-now`,
        { method: "POST" },
        mockRadarScheduledRun(id),
        normalizeRadarScheduledRunResult,
      ),

    radarScheduledRuns: () =>
      call<RadarScheduledRunsResult>(
        mode,
        baseUrl,
        "/radar/scheduled-runs",
        undefined,
        { scheduled_runs: [mockRadarScheduledRun("schedule-demo").scheduled_run] },
        normalizeRadarScheduledRuns,
      ),

    radarSchedulerStatus: () =>
      call<RadarSchedulerStatus>(
        mode,
        baseUrl,
        "/radar/scheduler/status",
        undefined,
        mockRadarSchedulerStatus(),
        normalizeRadarSchedulerStatus,
      ),

    radarSchedulerStart: () =>
      call<RadarSchedulerStatus>(
        mode,
        baseUrl,
        "/radar/scheduler/start",
        { method: "POST" },
        { ...mockRadarSchedulerStatus(), running: true },
        normalizeRadarSchedulerStatus,
      ),

    radarSchedulerStop: () =>
      call<RadarSchedulerStatus>(
        mode,
        baseUrl,
        "/radar/scheduler/stop",
        { method: "POST" },
        { ...mockRadarSchedulerStatus(), running: false },
        normalizeRadarSchedulerStatus,
      ),

    radarResults: () =>
      call<RadarResultsResult>(
        mode,
        baseUrl,
        "/radar/results",
        undefined,
        mockRadarResults(),
        normalizeRadarResults,
      ),

    radarPatchResult: (id: string, payload: { status?: string }) =>
      call<RadarResultEnvelope>(
        mode,
        baseUrl,
        `/radar/results/${id}`,
        { method: "PATCH", body: JSON.stringify(payload) },
        {
          result: {
            ...(mockRadarResults().results.find((item) => item.id === id) ??
              mockRadarResults().results[0]!),
            radar_status: (payload.status as RadarResult["radar_status"]) || "ignored",
          },
          message: tx("Modo Demo: resultado atualizado."),
        },
        normalizeRadarResultEnvelope,
      ),

    radarSaveInbox: (id: string) =>
      call<RadarSaveInboxResult>(
        mode,
        baseUrl,
        `/radar/results/${id}/save-inbox`,
        { method: "POST" },
        {
          result: { ...mockRadarResults().results[0]!, radar_status: "saved_to_inbox" },
          inbox_item: {
            ...mockSourceImports().items[0]!,
            source_name: tx("Radar - Feed público"),
            origin: "public_feed",
            metadata: { source_flow: "job_radar", radar_result_id: id },
          },
          message: tx("Modo Demo: resultado salvo na Caixa de Entrada."),
        },
        normalizeRadarSaveInbox,
      ),

    radarSaveTracker: (id: string) =>
      call<RadarSaveTrackerResult>(
        mode,
        baseUrl,
        `/radar/results/${id}/save-tracker`,
        { method: "POST" },
        {
          result: { ...mockRadarResults().results[0]!, radar_status: "saved_to_tracker" },
          tracker_id: `job_${Math.random().toString(36).slice(2, 8)}`,
          message: tx("Modo Demo: resultado salvo em Candidaturas."),
        },
        normalizeRadarSaveTracker,
      ),

    radarAlerts: () =>
      call<RadarAlertsResult>(
        mode,
        baseUrl,
        "/radar/alerts",
        undefined,
        mockRadarAlerts(),
        normalizeRadarAlerts,
      ),

    radarPatchAlert: (id: string, payload: { status?: string }) =>
      call<RadarAlertResult>(
        mode,
        baseUrl,
        `/radar/alerts/${id}`,
        { method: "PATCH", body: JSON.stringify(payload) },
        {
          alert: {
            ...(mockRadarAlerts().alerts.find((item) => item.id === id) ??
              mockRadarAlerts().alerts[0]!),
            status: (payload.status as RadarAlert["status"]) || "read",
          },
          message: tx("Modo Demo: alerta atualizado."),
        },
        normalizeRadarAlertResult,
      ),

    radarStats: () =>
      call<RadarStats>(
        mode,
        baseUrl,
        "/radar/stats",
        undefined,
        mockRadarStats(),
        normalizeRadarStats,
      ),

    notifications: () =>
      call<NotificationsResult>(
        mode,
        baseUrl,
        "/notifications",
        undefined,
        mockNotifications(),
        normalizeNotifications,
      ),

    notificationPatch: (id: string, payload: { read?: boolean; dismissed?: boolean }) =>
      call<NotificationResult>(
        mode,
        baseUrl,
        `/notifications/${id}`,
        { method: "PATCH", body: JSON.stringify(payload) },
        {
          notification: {
            ...(mockNotifications().notifications.find((item) => item.notification_id === id) ??
              mockNotifications().notifications[0]!),
            read_at: payload.read ? new Date().toISOString() : null,
            dismissed_at: payload.dismissed ? new Date().toISOString() : null,
          },
          message: tx("Modo Demo: notificação atualizada."),
        },
        normalizeNotificationResult,
      ),

    notificationsMarkAllRead: () =>
      call<NotificationBulkResult>(
        mode,
        baseUrl,
        "/notifications/mark-all-read",
        { method: "POST" },
        { count: 1, message: tx("Modo Demo: notificações lidas.") },
        normalizeNotificationBulk,
      ),

    notificationsDeleteRead: () =>
      call<NotificationBulkResult>(
        mode,
        baseUrl,
        "/notifications/read",
        { method: "DELETE" },
        { count: 1, message: tx("Modo Demo: notificações removidas.") },
        normalizeNotificationBulk,
      ),
  };
}

function mockSourceImports(): SourceImportsResult {
  const now = new Date().toISOString();
  return {
    items: [
      {
        id: "source-demo-text",
        title: tx("Analista de Dados Demo"),
        company: tx("Empresa Exemplo"),
        source_type: "manual_text",
        source_name: tx("Texto manual"),
        source_url: "https://example.com/jobs/123",
        origin: "manual_text",
        captured_at: now,
        imported_at: now,
        status: "new",
        raw_text: tx(
          "Cargo: Analista de Dados\nEmpresa: Empresa Exemplo\nRequisitos: Python e SQL.",
        ),
        job_url: "https://example.com/jobs/123",
        location: tx("Remoto"),
        work_model: "remote",
        seniority: "junior",
        domain: "example.com",
        tags: ["Python", "SQL", "dashboards"],
        source_confidence: 0.82,
        notes: tx("vaga fictícia"),
        metadata: {
          analysis_mode: "local",
          summary: tx("Vaga fictícia para demonstração de importação."),
          priority: "media",
        },
      },
      {
        id: "source-demo-duplicate",
        title: tx("Analista de Dados"),
        company: tx("Empresa Exemplo"),
        source_type: "csv_import",
        source_name: tx("CSV Manual"),
        source_url: "https://example.com/jobs/123?utm=demo",
        origin: "csv_import",
        captured_at: now,
        imported_at: now,
        status: "duplicate",
        raw_text: tx("Python, SQL e dashboards."),
        job_url: "https://example.com/jobs/123?utm=demo",
        location: tx("Remoto"),
        domain: "example.com",
        tags: ["Python", "SQL"],
        source_confidence: 0.72,
        duplicate_of: "source-demo-text",
        notes: tx("possível duplicata fictícia"),
        metadata: {
          analysis_mode: "local",
          duplicate_explanation: tx("URL normalizada igual ao item de texto manual."),
          priority: "media",
        },
      },
      {
        id: "source-demo-extension",
        title: tx("Backend Python Demo"),
        company: tx("Empresa Demo"),
        source_type: "extension_capture",
        source_name: tx("Extensão Local"),
        source_url: "https://example.invalid/jobs/backend",
        origin: "extension_capture",
        captured_at: now,
        imported_at: now,
        status: "saved_to_tracker",
        raw_text: tx("Cargo: Backend Python\nRequisitos: FastAPI e testes."),
        job_url: "https://example.invalid/jobs/backend",
        location: tx("Híbrido"),
        domain: "example.invalid",
        tags: ["Python", "FastAPI", "testes"],
        source_confidence: 0.8,
        notes: tx("captura fictícia"),
        metadata: {
          analysis_mode: "local",
          summary: tx("Captura fictícia da extensão local."),
          priority: "media",
        },
      },
      {
        id: "source-demo-radar",
        title: tx("Desenvolvedor Backend Python"),
        company: tx("Empresa Radar Demo"),
        source_type: "public_feed",
        source_name: tx("Radar - Feed público"),
        source_url: "https://example.com/jobs/radar-1",
        origin: "public_feed",
        captured_at: now,
        imported_at: now,
        status: "new",
        raw_text: tx("Cargo: Desenvolvedor Backend Python\nRequisitos: Python, FastAPI e SQL."),
        job_url: "https://example.com/jobs/radar-1",
        location: tx("Remoto"),
        work_model: "remote",
        domain: "example.com",
        tags: ["Python", "FastAPI", "Radar"],
        source_confidence: 0.82,
        match_score: 82,
        ats_score: 76,
        notes: tx("resultado fictício do Radar"),
        metadata: {
          source_flow: "job_radar",
          radar_score: 82,
          analysis_mode: "local",
        },
      },
    ],
    batches: [
      {
        id: "batch-demo",
        origin: "manual_text",
        source_name: "Demo",
        created_at: now,
        total: 4,
        imported: 4,
        errors: 0,
        duplicates: 1,
        warnings: [],
        item_ids: [
          "source-demo-text",
          "source-demo-duplicate",
          "source-demo-extension",
          "source-demo-radar",
        ],
      },
    ],
  };
}

function mockSourceImport(
  payload: {
    text?: string;
    url?: string;
    title?: string;
    company?: string;
    source_name?: string;
    notes?: string;
  },
  origin: SourceImportsResult["items"][number]["origin"],
): SourceImportResult {
  const now = new Date().toISOString();
  const item = {
    id: `source_${Math.random().toString(36).slice(2, 8)}`,
    title: payload.title || tx("Vaga importada demo"),
    company: payload.company || tx("Empresa Exemplo"),
    source_type: origin,
    source_name: payload.source_name || tx("Importação demo"),
    source_url: payload.url || "",
    origin,
    captured_at: now,
    imported_at: now,
    status: "new" as const,
    raw_text: payload.text || "",
    job_url: payload.url || "",
    location: tx("Remoto"),
    work_model: "remote",
    tags: ["Python", "SQL"],
    source_confidence: 0.76,
    notes: payload.notes || "",
    metadata: {
      analysis_mode: "local",
      summary: tx("Importação fictícia do modo Demo."),
      priority: "media",
    },
  };
  return {
    batch: {
      id: `batch_${Math.random().toString(36).slice(2, 8)}`,
      origin,
      source_name: item.source_name,
      source_url: item.source_url,
      created_at: now,
      total: 1,
      imported: 1,
      errors: 0,
      duplicates: 0,
      warnings: [],
      item_ids: [item.id],
    },
    items: [item],
    message: tx("Modo Demo: importação concluída."),
  };
}

function mockBatchImport(
  origin: SourceImportsResult["items"][number]["origin"],
  sourceName: string,
): SourceImportResult {
  const first = mockSourceImport(
    {
      title: origin === "csv_import" ? tx("Analista de Dados") : tx("Desenvolvedor Backend"),
      company: origin === "csv_import" ? tx("Empresa Exemplo") : tx("Tech Exemplo"),
      url:
        origin === "csv_import" ? "https://example.com/jobs/123" : "https://example.com/jobs/456",
      source_name: sourceName,
      text: tx("Python, SQL, APIs e testes."),
    },
    origin,
  );
  return {
    ...first,
    batch: { ...first.batch, total: 2, imported: 2, duplicates: 1 },
    message: tx("Modo Demo: importação concluída: 2 itens, 1 duplicado."),
  };
}

function mockSourceDirectory(query: string): SourceDirectoryResult {
  const sources: SourceDirectoryResult["sources"] = [
    {
      id: "open-career-pages",
      name: tx("Páginas de carreira abertas"),
      kind: "public_career_page",
      status: "planned",
      observation: tx("Leitura pública simples futura, sempre com revisão manual."),
      requires_manual_review: true,
    },
    {
      id: "public-rss-feeds",
      name: tx("Feeds RSS públicos"),
      kind: "public_feed",
      status: "available",
      observation: tx("RSS/Atom público disponível no Radar de Vagas com refresh manual."),
      requires_manual_review: true,
    },
    {
      id: "official-apis",
      name: tx("APIs oficiais"),
      kind: "official_api",
      status: "future",
      observation: tx("Somente APIs documentadas, com chave do usuário quando aplicável."),
      requires_manual_review: true,
    },
    {
      id: "recurring-csv-json",
      name: tx("CSV/JSON recorrente"),
      kind: "recurring_csv_json",
      status: "available",
      observation: tx("Importação manual, com conferência antes de entrar."),
      requires_manual_review: true,
    },
    {
      id: "manual-links",
      name: tx("Links manuais"),
      kind: "manual_link",
      status: "available",
      observation: tx("Links adicionados pelo usuário e revisados na Caixa de Entrada."),
      requires_manual_review: true,
    },
  ];
  const normalizedQuery = query.trim().toLowerCase();
  return {
    sources: normalizedQuery
      ? sources.filter((source) =>
          [source.name, source.kind, source.status, source.observation]
            .join(" ")
            .toLowerCase()
            .includes(normalizedQuery),
        )
      : sources,
    query,
    warnings: [
      tx("Modo Demo: diretório seguro, sem login automático, bypass de CAPTCHA ou auto-apply."),
    ],
  };
}

function mockSourceExport(format: "csv" | "json", itemIds?: string[]): SourceExportResult {
  const items = mockSourceImports().items.filter(
    (item) => !itemIds?.length || itemIds.includes(item.id),
  );
  if (format === "json") {
    return {
      format,
      filename: "sotuhire-opportunities-demo.json",
      content: JSON.stringify(items, null, 2),
      item_count: items.length,
    };
  }
  const header = "cargo,empresa,link,origem,status,data,score,ats_score,tags,notas";
  const rows = items.map((item) =>
    [
      item.title,
      item.company || "",
      item.job_url || item.source_url || "",
      item.origin,
      item.status,
      item.imported_at || item.captured_at || "",
      item.match_score ?? "",
      item.ats_score ?? "",
      item.tags.join("; "),
      item.notes || "",
    ]
      .map((cell) => `"${String(cell).replaceAll('"', '""')}"`)
      .join(","),
  );
  return {
    format,
    filename: "sotuhire-opportunities-demo.csv",
    content: [header, ...rows].join("\n"),
    item_count: items.length,
  };
}

function mockWishlistDraft(freeText: string): WishlistDraftResult {
  const normalized = freeText.toLowerCase();
  const isHealth = /enferm|coren|hospital|saúde|saude/.test(normalized);
  const isLaw = /direito|juríd|jurid|oab|advoc/.test(normalized);
  const isArt = /design|arte|ilustra|portfólio|portfolio/.test(normalized);
  const isResearch = /pesquisa|lattes|laborat|congresso/.test(normalized);
  const domain = isHealth
    ? tx("Saúde")
    : isLaw
      ? tx("Direito")
      : isArt
        ? tx("Artes e Design")
        : isResearch
          ? tx("Pesquisa e Laboratório")
          : tx("Engenharia e Operações");
  const title = isHealth
    ? tx("Enfermeiro")
    : isLaw
      ? tx("Advogado Júnior")
      : isArt
        ? "Designer"
        : isResearch
          ? tx("Assistente de Pesquisa")
          : tx("Estágio em Engenharia");
  const skills = isHealth
    ? ["COREN", "triagem", tx("prontuário")]
    : isLaw
      ? ["OAB", tx("petições"), tx("pesquisa jurídica")]
      : isArt
        ? [tx("portfólio"), tx("identidade visual"), tx("ilustração")]
        : isResearch
          ? ["Lattes", "metodologia", tx("relatório")]
          : ["Excel", tx("relatórios técnicos"), "qualidade"];
  return {
    wishlist: {
      name: tx`Wishlist sugerida - ${domain}`,
      target_titles: [title],
      target_domains: [domain],
      target_seniority:
        normalized.includes("estágio") || normalized.includes("estagio")
          ? [tx("estágio")]
          : [tx("júnior")],
      required_skills: skills,
      desired_skills: [tx("comunicação"), tx("organização")],
      excluded_terms: normalized.includes("pj") ? ["PJ"] : [],
      locations: normalized.includes("remoto") ? [tx("Remoto"), "Brasil"] : ["Brasil"],
      remote_preferences: normalized.includes("remoto") ? ["remoto"] : [],
      work_model: normalized.includes("remoto") ? "remoto" : "",
      employment_type: normalized.includes("clt") ? "CLT" : "",
      salary_currency: "BRL",
      contract_types: normalized.includes("clt") ? ["CLT"] : [],
      industries: [domain],
      companies_include: [],
      companies_exclude: [],
      source_types: ["public_feed", "manual_url", "manual_public_page"],
      min_match_score: 70,
      min_ats_score: 60,
      notify_on_new_matches: true,
      is_active: true,
      notes: tx("Modo Demo: rascunho fictício. Revise antes de salvar."),
    },
    confidence: 0.74,
    detected_domains: [domain],
    detected_career_moments:
      normalized.includes("estágio") || normalized.includes("estagio")
        ? [tx("estágio")]
        : [tx("júnior")],
    assumptions: [tx("Usei apenas sinais do texto digitado.")],
    questions_to_confirm: [
      tx("Quais cargos você realmente aceita?"),
      tx("Há termos que devem ser excluídos?"),
    ],
    warnings: [tx("A wishlist não foi salva automaticamente.")],
    needs_user_review: true,
    provider_used: "local",
    analysis_mode: "local",
  };
}

function mockRadarWishlists(): RadarWishlistsResult {
  const now = new Date().toISOString();
  const persona = getActiveDemoPersona();
  return {
    wishlists: [
      {
        id: "radar-wishlist-demo",
        name: persona.wishlist.name,
        target_titles: persona.targetRoles,
        target_domains: persona.domains,
        target_seniority: persona.seniority,
        required_skills: persona.wishlist.skills,
        desired_skills: persona.evidence.flatMap((item) => item.skills).slice(0, 5),
        excluded_terms: [],
        locations: persona.locations,
        remote_preferences: persona.workModels,
        work_model: persona.workModels[0] || "",
        employment_type: persona.contractTypes[0] || "",
        salary_currency: "BRL",
        contract_types: persona.contractTypes,
        industries: persona.domains,
        companies_include: [],
        companies_exclude: [],
        source_types: ["public_feed", "manual_url"],
        min_match_score: 70,
        min_ats_score: 40,
        notify_on_new_matches: true,
        notes: tx`${persona.context} Modo Demo: revise antes de salvar.`,
        created_at: now,
        updated_at: now,
        is_active: true,
      },
    ],
  };
}
function mockRadarSources(): RadarSourcesResult {
  const now = new Date().toISOString();
  return {
    sources: [
      {
        id: "radar-source-feed-demo",
        name: tx("Feed público fictício"),
        source_type: "public_feed",
        url: "https://example.com/jobs.xml",
        status: "available",
        is_active: true,
        requires_api_key: false,
        api_key_configured: false,
        max_results: 20,
        timeout_seconds: 6,
        rate_limit_seconds: 1,
        last_checked_at: now,
        notes: tx("RSS público fictício para modo Demo."),
        created_at: now,
        updated_at: now,
      },
      {
        id: "radar-source-api-demo",
        name: tx("API oficial planejada"),
        source_type: "official_api",
        url: "https://api.example.com/jobs",
        docs_url: "https://example.com/docs",
        status: "requires_official_api",
        is_active: true,
        requires_api_key: false,
        api_key_configured: false,
        max_results: 20,
        timeout_seconds: 6,
        rate_limit_seconds: 1,
        notes: tx("Estrutura preparada; conector real depende de API documentada."),
        created_at: now,
        updated_at: now,
      },
      {
        id: "radar-source-assisted-demo",
        name: tx("Captura assistida revisável"),
        source_type: "authenticated_assisted_capture",
        url: "https://example.invalid/authenticated/job",
        status: "available",
        is_active: true,
        requires_api_key: false,
        api_key_configured: false,
        max_results: 1,
        timeout_seconds: 6,
        rate_limit_seconds: 1,
        notes: tx("Agendamento cria lembrete local; captura depende de ação e revisão do usuário."),
        created_at: now,
        updated_at: now,
      },
    ],
    adapters: [
      {
        source_type: "public_feed",
        adapter_name: tx("RSS/Atom público"),
        supported: true,
        notes: tx("Refresh manual e revisão humana."),
      },
      {
        source_type: "official_api",
        adapter_name: tx("API oficial planejada"),
        supported: false,
        notes: tx("Requer contrato oficial documentado."),
      },
      {
        source_type: "authenticated_assisted_capture",
        adapter_name: tx("Captura assistida autenticada"),
        supported: true,
        notes: tx("Agendável como lembrete revisável; sem cookies, tokens ou sessão."),
      },
    ],
  };
}

function mockRadarResults(): RadarResultsResult {
  const now = new Date().toISOString();
  return {
    results: [
      {
        id: "radar-result-demo-1",
        run_id: "radar-run-demo",
        source_id: "radar-source-feed-demo",
        source_name: tx("Feed público fictício"),
        source_type: "public_feed",
        wishlist_id: "radar-wishlist-demo",
        title: tx("Desenvolvedor Backend Python"),
        company: tx("Empresa Exemplo"),
        url: "https://example.com/jobs/radar-1",
        location: tx("Remoto"),
        work_model: "remote",
        employment_type: "CLT",
        description: tx("Vaga fictícia com Python, FastAPI, SQL e testes."),
        captured_at: now,
        dedupe_key: "url:https://example.com/jobs/radar-1",
        match_score: 84,
        ats_score: 76,
        wishlist_score: 82,
        radar_score: 82,
        radar_status: "matched",
        already_in_inbox: false,
        already_in_tracker: false,
        warnings: [],
        reasons: [tx("Cargo desejado encontrado."), tx("Habilidades obrigatórias encontradas.")],
        evidence: [tx("Fonte cita Python, FastAPI e SQL."), tx("Modelo remoto aceito.")],
        gaps: [tx("Validar se Docker e Pytest são exigidos.")],
        next_actions: [
          tx("Salvar na Caixa de Entrada."),
          tx("Rodar compatibilidade com currículo antes de aplicar."),
        ],
        analysis_mode: "local",
        provider_used: "local",
        metadata: { tags: ["Python", "FastAPI"], source_flow: "job_radar" },
      },
      {
        id: "radar-result-demo-2",
        run_id: "radar-run-demo",
        source_id: "radar-source-feed-demo",
        source_name: tx("Feed público fictício"),
        source_type: "public_feed",
        wishlist_id: "radar-wishlist-demo",
        title: tx("Analista de Dados"),
        company: tx("Empresa Exemplo"),
        url: "https://example.com/jobs/radar-2",
        location: tx("Híbrido"),
        description: tx("Vaga fictícia com SQL e dashboards."),
        captured_at: now,
        dedupe_key: "url:https://example.com/jobs/radar-2",
        match_score: 58,
        ats_score: 52,
        wishlist_score: 55,
        radar_score: 55,
        radar_status: "new",
        already_in_inbox: false,
        already_in_tracker: false,
        warnings: [tx("Sinais abaixo do mínimo da wishlist.")],
        reasons: [tx("Tem SQL, mas cargo diferente.")],
        evidence: [tx("Fonte cita SQL e dashboards.")],
        gaps: [tx("Não cita FastAPI."), tx("Modelo híbrido precisa revisão.")],
        next_actions: [tx("Revisar manualmente antes de salvar.")],
        analysis_mode: "local",
        provider_used: "local",
        metadata: { tags: ["SQL"], source_flow: "job_radar" },
      },
    ],
  };
}

function mockRadarRun(payload: {
  source_ids?: string[];
  wishlist_id?: string;
  use_ai?: boolean;
}): RadarRunResult {
  const now = new Date().toISOString();
  const results = mockRadarResults().results.map((result) =>
    payload.use_ai
      ? {
          ...result,
          analysis_mode: "ai" as const,
          provider_used: "gemini",
          next_actions: [...result.next_actions, tx("Revisar explicação da IA antes de agir.")],
        }
      : result,
  );
  const alerts = mockRadarAlerts().alerts;
  return {
    run: {
      id: `radar_run_${Math.random().toString(36).slice(2, 8)}`,
      started_at: now,
      finished_at: now,
      source_ids: payload.source_ids?.length ? payload.source_ids : ["radar-source-feed-demo"],
      wishlist_id: payload.wishlist_id || "radar-wishlist-demo",
      resume_used: false,
      total_sources: 1,
      total_found: results.length,
      total_deduped: 0,
      total_alerted: alerts.length,
      total_errors: 0,
      duration_ms: 420,
      warnings: [],
      errors: [],
      metadata: { mode: "demo" },
    },
    results,
    alerts,
    message: tx("Modo Demo: Radar concluído com vagas fictícias."),
  };
}

function mockRadarRuns(): RadarRunsResult {
  return { runs: [mockRadarRun({}).run] };
}

function mockRadarSchedules(): RadarSchedulesResult {
  const now = new Date().toISOString();
  return {
    schedules: [
      {
        schedule_id: "schedule-demo",
        name: tx("Radar diário - Backend remoto"),
        enabled: true,
        wishlist_id: "radar-wishlist-demo",
        source_ids: ["radar-source-feed-demo"],
        keywords: ["Python", "FastAPI"],
        use_ai: false,
        use_profile_context: true,
        frequency: "daily",
        interval_minutes: null,
        timezone: "local",
        quiet_hours_start: "22:00",
        quiet_hours_end: "07:00",
        cooldown_minutes: 720,
        min_match_score: 70,
        min_ats_score: 40,
        notify_on_new_matches: true,
        notify_on_score_threshold: true,
        last_run_at: now,
        next_run_at: new Date(Date.now() + 24 * 60 * 60 * 1000).toISOString(),
        created_at: now,
        updated_at: now,
        metadata: { review_required: true },
      },
    ],
  };
}

function mockRadarScheduledRun(scheduleId: string): RadarScheduledRunResult {
  const now = new Date().toISOString();
  return {
    scheduled_run: {
      run_id: `scheduled_${Math.random().toString(36).slice(2, 8)}`,
      schedule_id: scheduleId,
      started_at: now,
      finished_at: now,
      status: "success",
      total_results: 2,
      new_results: 2,
      alerts_created: 1,
      warnings: [],
      radar_run_id: "radar-run-demo",
      profile_context_used: true,
      manual: true,
      metadata: { review_required: true, auto_apply: false },
    },
    notifications: mockNotifications().notifications,
    message: tx("Modo Demo: agendamento executado."),
  };
}

function mockRadarSchedulerStatus(): RadarSchedulerStatus {
  return {
    running: false,
    enabled_schedules: 1,
    total_schedules: 1,
    next_run_at: new Date(Date.now() + 24 * 60 * 60 * 1000).toISOString(),
    due_schedules: 0,
  };
}

function mockNotifications(): NotificationsResult {
  const now = new Date().toISOString();
  const persona = getActiveDemoPersona();
  return {
    unread_count: 1,
    notifications: [
      {
        notification_id: "notification-demo-1",
        type: "radar_schedule",
        title: tx`${persona.label}: item para revisão`,
        message: persona.notification,
        severity: "success",
        source: "radar",
        related_entity_type: "radar_schedule",
        related_entity_id: "schedule-demo",
        created_at: now,
        read_at: null,
        dismissed_at: null,
        metadata: { schedule_id: "schedule-demo", auto_apply: false, persona_id: persona.id },
      },
    ],
  };
}
function mockRadarAlerts(): RadarAlertsResult {
  const now = new Date().toISOString();
  return {
    alerts: [
      {
        id: "radar-alert-demo-1",
        run_id: "radar-run-demo",
        result_id: "radar-result-demo-1",
        wishlist_id: "radar-wishlist-demo",
        title: tx("Nova vaga com 82% de aderência"),
        message: tx("Desenvolvedor Backend Python em Empresa Exemplo"),
        score: 82,
        status: "unread",
        created_at: now,
        metadata: { source_name: tx("Feed público fictício") },
      },
    ],
  };
}

function mockRadarStats(): RadarStats {
  return {
    active_sources: 1,
    total_sources: 2,
    total_results: 2,
    new_results: 1,
    matched_results: 1,
    unread_alerts: 1,
    duplicates: 0,
    source_errors: 0,
    last_run_at: new Date().toISOString(),
  };
}

function mockProfileResult(): ProfileResult {
  const now = new Date().toISOString();
  const persona = getActiveDemoPersona();
  return {
    profile: {
      profile_id: persona.id,
      display_name: persona.label,
      headline: persona.headline,
      summary: persona.summary,
      primary_domains: persona.domains,
      secondary_domains: [],
      career_moments: persona.careerMoments,
      target_roles: persona.targetRoles,
      target_seniority: persona.seniority,
      preferred_locations: persona.locations,
      preferred_work_models: persona.workModels,
      preferred_contract_types: persona.contractTypes,
      constraints: [],
      items: persona.evidence.map((evidence, index) => ({
        item_id: `${persona.id}-evidence-${index + 1}`,
        type: evidence.type,
        title: evidence.title,
        description: evidence.description,
        area: persona.domains[0] || null,
        domain: persona.domains[0] || null,
        institution: null,
        organization: null,
        status: tx("confirmado na demo"),
        start_date: null,
        end_date: null,
        tags: ["demo", evidence.type],
        skills: evidence.skills,
        evidence: evidence.description,
        source: evidence.source,
        source_ref: evidence.sourceRef || null,
        confidence: "high",
        confirmed_by_user: true,
        sensitive: false,
        created_at: now,
        updated_at: now,
      })),
      source_summaries: [
        {
          source: "demo",
          source_type: "demo",
          item_count: persona.evidence.length,
          last_imported_at: now,
        },
      ],
      created_at: now,
      updated_at: now,
    },
    message: tx`Modo Demo: ${persona.label}.`,
  };
}

// Demo mode only: what a server would keep of the applications created or changed in this page
// session, so that reading the list again (SH-NEW-041) still shows them as the person left them.
const demoCreated = new Map<string, TrackerJob>();
const demoChanged = new Map<string, TrackerJob>();

function demoTrackerJobs(): TrackerJob[] {
  return [...[...demoCreated.values()].reverse(), ...mockPersonaJobs()].map(
    (job) => demoChanged.get(job.id) ?? job,
  );
}

function rememberDemoJob(mode: ApiMode, job: TrackerJob): TrackerJob {
  if (mode === "demo") demoCreated.set(job.id, job);
  return job;
}

function demoUpdatedJob(mode: ApiMode, id: string, patch: Partial<TrackerJob>): TrackerJob {
  const jobs = demoTrackerJobs();
  const changed = { ...(jobs.find((job) => job.id === id) ?? jobs[0]!), ...patch };
  if (mode === "demo") demoChanged.set(changed.id, changed);
  return changed;
}

function mockPersonaJobs(): TrackerJob[] {
  const persona = getActiveDemoPersona();
  return [
    {
      id: `job-${persona.id}`,
      title: persona.opportunity.title,
      company: persona.opportunity.organization,
      source: persona.opportunity.source,
      status: "good_fit",
      required: {
        met: persona.opportunity.met,
        total: persona.opportunity.requirements.length,
      },
      created_at: "2026-07-01",
      updated_at: "2026-07-10",
      requirements: persona.opportunity.requirements,
      notes: persona.context,
    },
    ...mockJobs.slice(1),
  ];
}
function mockExtensionProfileCandidates(captureId: string): ExtensionProfileCandidatesResult {
  const project = captureId.includes("2") || captureId.includes("github");
  const candidates = project
    ? [
        normalizeProfileItem({
          item_id: `${captureId}-project`,
          type: "project",
          title: "fictitious-api-lab",
          description: "",
          evidence: tx("README cita FastAPI, testes e organização de API."),
          source: "github_capture",
          source_ref: captureId,
          confidence: "medium",
          confirmed_by_user: false,
          skills: ["FastAPI", "Pytest"],
          tags: ["project"],
        }),
        normalizeProfileItem({
          item_id: `${captureId}-skill-fastapi`,
          type: "technical_skill",
          title: tx("FastAPI"),
          description: "",
          evidence: tx("README cita FastAPI."),
          source: "github_capture",
          source_ref: captureId,
          confidence: "medium",
          confirmed_by_user: false,
          tags: ["project_skill"],
        }),
      ]
    : [
        normalizeProfileItem({
          item_id: `${captureId}-target-role`,
          type: "target_role",
          title: tx("Backend Python Demo"),
          description: tx("Vaga capturada para revisar objetivo profissional."),
          evidence: tx("Vaga fictícia pede Python e FastAPI."),
          source: "extension_capture",
          source_ref: captureId,
          confidence: "medium",
          confirmed_by_user: false,
          tags: ["job_capture"],
        }),
        normalizeProfileItem({
          item_id: `${captureId}-keyword-python`,
          type: "keyword_to_review",
          title: tx("Python"),
          description: tx("Requisito da vaga; usar como gap/interesse, não habilidade confirmada."),
          evidence: tx("Vaga fictícia pede Python."),
          source: "extension_capture",
          source_ref: captureId,
          confidence: "low",
          confirmed_by_user: false,
          tags: ["gap"],
        }),
      ];
  return {
    capture_id: captureId,
    candidates,
    context_summary: tx("Demo: captura relacionada ao Perfil Universal."),
    warnings: [tx("Revise antes de salvar no Perfil.")],
    message: tx("Modo Demo: candidatos gerados localmente."),
  };
}

function mockSavedProfile(payload: Partial<ProfileResult["profile"]>): ProfileResult {
  const base = mockProfileResult();
  return {
    profile: normalizeProfile({
      ...base.profile,
      ...payload,
      updated_at: new Date().toISOString(),
    }),
    message: tx("Perfil atualizado no modo Demo."),
  };
}

function mockProfileImport(text: string, sourceType: string, useAi: boolean): ProfileImportResult {
  const now = new Date().toISOString();
  const lower = text.toLowerCase();
  const domain = lower.includes("coren")
    ? tx("Saúde")
    : lower.includes("oab")
      ? tx("Direito")
      : lower.includes("portfolio")
        ? tx("Artes e Design")
        : tx("Geral");
  return {
    items: [
      normalizeProfileItem({
        item_id: "profile-import-demo",
        type:
          lower.includes("coren") || lower.includes("oab") ? "professional_registry" : "project",
        title: lower.includes("coren")
          ? "COREN"
          : lower.includes("oab")
            ? "OAB"
            : tx("Item importado"),
        description: text.slice(0, 220),
        area: domain,
        domain,
        source: sourceType,
        evidence: text.slice(0, 220),
        confidence: "medium",
        confirmed_by_user: false,
        created_at: now,
        updated_at: now,
      }),
    ],
    detected_domains: [domain],
    career_moments: lower.includes("estagio") ? ["estagio"] : [],
    warnings: [
      useAi
        ? tx("Modo Demo: IA simulada; revise antes de adicionar.")
        : tx("Modo Demo: extração local simulada."),
    ],
    questions_to_confirm: [tx("Esse item deve entrar como fato confirmado no perfil?")],
    provider_used: useAi ? "gemini-demo" : "local",
    requested_provider: useAi ? "gemini" : "local",
    analysis_mode: useAi ? "ai" : "local",
    needs_user_review: true,
  };
}

function mockLattesImport(payload: {
  text: string;
  source_url?: string;
  lattes_id?: string;
  orcid?: string;
  use_ai: boolean;
}): LattesImportResult {
  const now = new Date().toISOString();
  const text = payload.text || tx("Currículo Lattes fictício");
  const normalized = text.toLowerCase();
  const publication = /artigo|doi|anais|publica/.test(normalized);
  const project = /pesquisa|pibic|projeto|laborat/.test(normalized);
  const teaching = /doc.ncia|monitoria|disciplina|aula/.test(normalized);
  const items = [
    normalizeProfileItem({
      item_id: "lattes-demo-education",
      type: normalized.includes("mestrado") ? "master_degree" : "higher_education",
      title: normalized.includes("mestrado")
        ? tx("Mestrado informado no Lattes")
        : tx("Formação acadêmica informada"),
      description: text.slice(0, 220),
      area: tx("Acadêmico"),
      domain: tx("Pesquisa acadêmica"),
      source: "curriculum_lattes",
      source_ref: payload.lattes_id || payload.source_url || payload.orcid,
      evidence: text.slice(0, 220),
      confidence: "medium",
      confirmed_by_user: false,
      tags: ["Lattes", tx("formação")],
      created_at: now,
      updated_at: now,
    }),
    ...(publication
      ? [
          normalizeProfileItem({
            item_id: "lattes-demo-publication",
            type: "journal_article",
            title: tx("Publicação acadêmica a revisar"),
            description: text.slice(0, 220),
            area: tx("Acadêmico"),
            domain: tx("Produção científica"),
            source: "curriculum_lattes",
            source_ref: payload.lattes_id || payload.source_url || payload.orcid,
            evidence: text.slice(0, 220),
            confidence: "medium",
            confirmed_by_user: false,
            tags: [tx("publicação")],
            created_at: now,
            updated_at: now,
          }),
        ]
      : []),
    ...(project
      ? [
          normalizeProfileItem({
            item_id: "lattes-demo-project",
            type: "research_project",
            title: tx("Projeto de pesquisa a revisar"),
            description: text.slice(0, 220),
            area: tx("Acadêmico"),
            domain: tx("Pesquisa acadêmica"),
            source: "curriculum_lattes",
            source_ref: payload.lattes_id || payload.source_url || payload.orcid,
            evidence: text.slice(0, 220),
            confidence: "medium",
            confirmed_by_user: false,
            tags: ["pesquisa"],
            created_at: now,
            updated_at: now,
          }),
        ]
      : []),
    ...(teaching
      ? [
          normalizeProfileItem({
            item_id: "lattes-demo-teaching",
            type: "teaching_experience",
            title: tx("Experiência docente a revisar"),
            description: text.slice(0, 220),
            area: tx("Acadêmico"),
            domain: tx("Docência"),
            source: "curriculum_lattes",
            source_ref: payload.lattes_id || payload.source_url || payload.orcid,
            evidence: text.slice(0, 220),
            confidence: "medium",
            confirmed_by_user: false,
            tags: [tx("docência")],
            created_at: now,
            updated_at: now,
          }),
        ]
      : []),
  ];
  return {
    items,
    detected_sections: [tx("Formação acadêmica/titulação"), tx("Produções bibliográficas")],
    assumptions: [],
    questions_to_confirm: [tx("Quais itens devem entrar como fatos confirmados no Perfil?")],
    warnings: [
      payload.use_ai
        ? tx("Modo Demo: Gemini simulado; revise antes de adicionar.")
        : tx("Modo Demo: parser local de Lattes simulado."),
      tx("Nada é salvo sem revisão."),
    ],
    confidence: "medium",
    provider_used: payload.use_ai ? "gemini-demo" : "local",
    requested_provider: payload.use_ai ? "gemini" : "local",
    analysis_mode: payload.use_ai ? "ai" : "local",
    needs_user_review: true,
  };
}

function mockPublicExamNotice(): PublicExamImportResult["notice"] {
  const now = new Date().toISOString();
  const requirements = [
    normalizeExamRequirement({
      requirement_id: "exam-req-education",
      kind: "degree",
      description: tx("Graduação concluída em Engenharia Civil."),
      evidence_needed: tx("Diploma ou certificado de conclusão."),
      match_status: "uncertain",
      confidence: "high",
    }),
    normalizeExamRequirement({
      requirement_id: "exam-req-registry",
      kind: "professional_registry",
      description: tx("Registro ativo no CREA."),
      evidence_needed: tx("Certidão ou carteira profissional ativa."),
      match_status: "missing",
      confidence: "high",
    }),
    normalizeExamRequirement({
      requirement_id: "exam-req-doc",
      kind: "document",
      description: tx("Documento de identidade, CPF e comprovante de quitação eleitoral."),
      evidence_needed: tx("Documentos conforme edital oficial."),
      match_status: "uncertain",
      confidence: "medium",
    }),
  ];
  const subjects = [
    normalizeExamSubject({
      name: tx("Língua Portuguesa"),
      topics: [tx("interpretação de texto"), tx("concordância"), tx("pontuação")],
      stage: tx("prova objetiva"),
      priority: "medium",
      source_excerpt: tx("Conteúdo programático: Língua Portuguesa."),
    }),
    normalizeExamSubject({
      name: tx("Conhecimentos Específicos"),
      topics: [
        tx("licitações"),
        tx("obras públicas"),
        tx("fiscalização de contratos"),
        tx("segurança do trabalho"),
      ],
      stage: tx("prova objetiva"),
      priority: "high",
      source_excerpt: tx("Conhecimentos específicos para Engenharia Civil."),
    }),
  ];
  const timeline = normalizeExamTimeline({
    registration_start: "01/08/2026",
    registration_end: "20/08/2026",
    payment_deadline: "21/08/2026",
    exam_date: "13/09/2026",
    result_date: "30/09/2026",
    other_dates: ["01/08/2026", "20/08/2026", "13/09/2026"],
  });
  const role = normalizeExamRole({
    role_id: "exam-role-engenheiro",
    notice_id: "exam-demo-prefeitura",
    title: tx("Engenheiro Civil"),
    area: tx("Engenharia"),
    level: "superior",
    education_level: "superior",
    required_degree: tx("Graduação concluída em Engenharia Civil."),
    required_registry: "CREA",
    salary: "R$ 6.200,00",
    workload: "40h semanais",
    vacancies: "2",
    contract_type: "public_exam",
    employment_regime: tx("estatutário"),
    location: tx("São José dos Campos"),
    requirements,
    subjects,
    stages: [tx("prova objetiva"), tx("prova de títulos")],
  });
  return normalizeExamNotice({
    notice_id: "exam-demo-prefeitura",
    title: tx("Edital nº 01/2026 - Concurso Público Prefeitura Exemplo"),
    raw_text: tx("Edital fictício de demonstração para revisão manual."),
    source_url: "https://example.invalid/edital-01-2026.pdf",
    source_name: tx("Prefeitura Exemplo"),
    organization: tx("Prefeitura Municipal de Exemplo"),
    exam_board: tx("Instituto Exemplo"),
    notice_number: "01/2026",
    publication_date: "10/07/2026",
    registration_fee: "R$ 120,00",
    status: "draft",
    opportunity_type: "public_exam",
    locations: [tx("São José dos Campos")],
    roles: [role],
    timeline,
    documents: [
      tx("Documento de identidade"),
      "CPF",
      tx("Diploma de graduação"),
      tx("Registro profissional no CREA"),
    ],
    general_requirements: requirements,
    subjects,
    warnings: [
      tx(
        "O SotuHire ajuda a organizar e interpretar editais, mas o edital oficial sempre prevalece. Revise manualmente requisitos, datas, taxa, documentos, conteúdo programático e regras da banca.",
      ),
      tx("Modo Demo: edital fictício para validação da interface."),
    ],
    created_at: now,
    updated_at: now,
  });
}

function mockPublicExamImport(payload: {
  text: string;
  source_url?: string;
  source_name?: string;
  use_ai: boolean;
}): PublicExamImportResult {
  const notice = normalizeExamNotice({
    ...mockPublicExamNotice(),
    raw_text: payload.text,
    source_url: payload.source_url || "https://example.invalid/edital-01-2026.pdf",
    source_name: payload.source_name || tx("Fonte demo"),
  });
  return {
    notice,
    roles: notice.roles,
    timeline: notice.timeline,
    subjects: notice.subjects,
    requirements: notice.general_requirements,
    warnings: notice.warnings,
    questions_to_confirm: [
      tx("Os cargos, datas, taxa e requisitos batem com o edital oficial?"),
      tx("Qual cargo você quer comparar com o Perfil Profissional Universal?"),
    ],
    source_excerpts: [
      tx("Cargo: Engenheiro Civil"),
      tx("Inscrições: 01/08/2026 a 20/08/2026"),
      tx("Conteúdo programático: Língua Portuguesa e Conhecimentos Específicos."),
    ],
    needs_user_review: true,
    provider_used: payload.use_ai ? "gemini-demo" : "local",
    requested_provider: payload.use_ai ? "gemini" : "local",
    analysis_mode: payload.use_ai ? "ai" : "local",
  };
}

function mockPublicExamAnalyze(roleId = ""): PublicExamAnalyzeResult {
  const notice = mockPublicExamNotice();
  const role = notice.roles.find((item) => item.role_id === roleId) ?? notice.roles[0] ?? null;
  const matched = [
    normalizeExamRequirement({
      requirement_id: "exam-req-degree-match",
      kind: "degree",
      description: tx("Graduação concluída em Engenharia Civil."),
      evidence_needed: tx("Diploma ou certificado de conclusão."),
      match_status: "matched",
      matched_profile_item_ids: ["profile-demo-degree"],
      confidence: "medium",
      warnings: [tx("Modo Demo: evidência simulada; confirme no Perfil real.")],
    }),
  ];
  const missing = [
    normalizeExamRequirement({
      requirement_id: "exam-req-registry-missing",
      kind: "professional_registry",
      description: tx("Registro ativo no CREA."),
      evidence_needed: tx("Certidão ou carteira profissional ativa."),
      match_status: "missing",
      confidence: "high",
    }),
  ];
  const uncertain = [
    normalizeExamRequirement({
      requirement_id: "exam-req-doc-uncertain",
      kind: "document",
      description: tx("Documento de identidade, CPF e quitação eleitoral."),
      evidence_needed: tx("Documentos conforme edital oficial."),
      match_status: "uncertain",
      confidence: "medium",
    }),
  ];
  return {
    notice,
    role,
    fit_score: {
      overall_score: 64,
      requirement_score: 58,
      timeline_score: 80,
      location_score: 70,
      salary_score: 70,
      study_effort_score: 65,
      profile_alignment_score: 72,
      risk_score: 42,
      recommendation: "review_requirements",
      matched_requirements: matched,
      missing_requirements: missing,
      uncertain_requirements: uncertain,
      warnings: [
        tx("Pontuação inicial: revise requisitos legais e edital oficial antes de decidir."),
        tx("O SotuHire não presume registro profissional, graduação concluída ou inscrição feita."),
      ],
    },
    context_summary: tx("Perfil demo com evidência acadêmica e formação técnica a confirmar."),
    checklist: [...missing, ...uncertain, ...matched],
    warnings: notice.warnings,
  };
}

function mockPublicExamStudyPlan(weeklyHours: number): PublicExamStudyPlanResult {
  const notice = mockPublicExamNotice();
  const role = notice.roles[0] ?? null;
  return {
    notice,
    role,
    study_plan: {
      days_until_exam: 72,
      weekly_hours: weeklyHours,
      subjects: role?.subjects ?? notice.subjects,
      priority_topics: [
        tx("Conhecimentos Específicos: licitações"),
        tx("Conhecimentos Específicos: obras públicas"),
        tx("Língua Portuguesa: interpretação de texto"),
      ],
      schedule_blocks: [
        tx`Semana: ${Math.max(1, Math.floor(weeklyHours / 2))}h para Conhecimentos Específicos + revisão.`,
        tx`Semana: ${Math.max(1, Math.ceil(weeklyHours / 3))}h para Língua Portuguesa.`,
        tx("Reserva: simulados, leitura do edital e revisão."),
      ],
      warnings: [
        tx("Plano inicial: ajuste manualmente conforme edital oficial, banca e sua rotina."),
        tx("O plano não promete aprovação e não substitui leitura do edital."),
      ],
    },
    warnings: [
      tx("Plano inicial: ajuste manualmente conforme edital oficial, banca e sua rotina."),
    ],
  };
}

function normalizeProfileResult(value: unknown): ProfileResult {
  const raw = asRecord(value);
  return {
    profile: normalizeProfile(raw.profile),
    message: asString(raw.message),
  };
}

function normalizeProfileItemResult(value: unknown): ProfileItemResult {
  const raw = asRecord(value);
  return {
    item: normalizeProfileItem(raw.item),
    message: asString(raw.message),
  };
}

function normalizeProfileImportResult(value: unknown): ProfileImportResult {
  const raw = asRecord(value);
  return {
    items: objectList(raw.items).map(normalizeProfileItem),
    detected_domains: stringList(raw.detected_domains),
    career_moments: stringList(raw.career_moments),
    warnings: stringList(raw.warnings),
    questions_to_confirm: stringList(raw.questions_to_confirm),
    provider_used: asString(raw.provider_used) || "local",
    requested_provider: asString(raw.requested_provider) || "local",
    analysis_mode: normalizeAnalysisMode(raw.analysis_mode),
    needs_user_review: asBoolean(raw.needs_user_review, true),
  };
}

function normalizeLattesImportResult(value: unknown): LattesImportResult {
  const raw = asRecord(value);
  return {
    items: objectList(raw.items).map(normalizeProfileItem),
    detected_sections: stringList(raw.detected_sections),
    assumptions: stringList(raw.assumptions),
    questions_to_confirm: stringList(raw.questions_to_confirm),
    warnings: stringList(raw.warnings),
    confidence: normalizeProfileConfidence(raw.confidence),
    provider_used: asString(raw.provider_used) || "local",
    requested_provider: asString(raw.requested_provider) || "local",
    analysis_mode: normalizeAnalysisMode(raw.analysis_mode),
    needs_user_review: asBoolean(raw.needs_user_review, true),
  };
}

function normalizeLattesConfirmResult(value: unknown): LattesConfirmResult {
  const raw = asRecord(value);
  return {
    saved: objectList(raw.saved).map(normalizeProfileItem),
    skipped_duplicates: objectList(raw.skipped_duplicates).map(normalizeProfileItem),
    message: asString(raw.message),
  };
}

function normalizePublicExamImportResult(value: unknown): PublicExamImportResult {
  const raw = asRecord(value);
  const notice = normalizeExamNotice(raw.notice);
  return {
    notice,
    roles: objectList(raw.roles).map(normalizeExamRole),
    timeline: normalizeExamTimeline(raw.timeline || notice.timeline),
    subjects: objectList(raw.subjects).map(normalizeExamSubject),
    requirements: objectList(raw.requirements).map(normalizeExamRequirement),
    warnings: stringList(raw.warnings),
    questions_to_confirm: stringList(raw.questions_to_confirm),
    source_excerpts: stringList(raw.source_excerpts),
    needs_user_review: asBoolean(raw.needs_user_review, true),
    provider_used: asString(raw.provider_used) || "local",
    requested_provider: asString(raw.requested_provider) || "local",
    analysis_mode: normalizeAnalysisMode(raw.analysis_mode),
  };
}

function normalizePublicExamListResult(value: unknown): PublicExamListResult {
  return { notices: objectList(asRecord(value).notices).map(normalizeExamNotice) };
}

function normalizePublicExamConfirmResult(value: unknown): PublicExamConfirmResult {
  const raw = asRecord(value);
  return {
    notice: normalizeExamNotice(raw.notice),
    message: asString(raw.message),
  };
}

function normalizePublicExamAnalyzeResult(value: unknown): PublicExamAnalyzeResult {
  const raw = asRecord(value);
  return {
    notice: normalizeExamNotice(raw.notice),
    role: raw.role ? normalizeExamRole(raw.role) : null,
    fit_score: normalizeExamFitScore(raw.fit_score),
    context_summary: asString(raw.context_summary),
    checklist: objectList(raw.checklist).map(normalizeExamRequirement),
    warnings: stringList(raw.warnings),
  };
}

function normalizeExtensionHandshake(value: unknown): ExtensionHandshake {
  const raw = asRecord(value);
  return {
    extension_version: asString(raw.extension_version),
    companion_version: asString(raw.companion_version),
    api_version: asString(raw.api_version),
    app_version: asString(raw.app_version),
    capabilities: stringList(raw.capabilities),
    compatible: asBoolean(raw.compatible, false),
    warnings: stringList(raw.warnings),
    min_supported_extension_version: asString(raw.min_supported_extension_version),
    max_tested_extension_version: asString(raw.max_tested_extension_version),
    min_supported_companion_version: asString(raw.min_supported_companion_version),
  };
}

function normalizePublicExamStudyPlanResult(value: unknown): PublicExamStudyPlanResult {
  const raw = asRecord(value);
  return {
    notice: normalizeExamNotice(raw.notice),
    role: raw.role ? normalizeExamRole(raw.role) : null,
    study_plan: normalizeStudyPlan(raw.study_plan),
    warnings: stringList(raw.warnings),
  };
}

function normalizeExamNotice(value: unknown): PublicExamImportResult["notice"] {
  const raw = asRecord(value);
  const now = new Date().toISOString();
  return {
    notice_id: asString(raw.notice_id) || "exam-demo",
    title: asString(raw.title) || tx("Edital importado para revisão"),
    raw_text: asString(raw.raw_text),
    source_url: asString(raw.source_url),
    source_name: asString(raw.source_name),
    organization: asString(raw.organization),
    exam_board: asString(raw.exam_board),
    notice_number: asString(raw.notice_number),
    publication_date: asString(raw.publication_date),
    registration_fee: asString(raw.registration_fee),
    status: asString(raw.status) || "draft",
    opportunity_type: asString(raw.opportunity_type) || "public_exam",
    locations: stringList(raw.locations),
    roles: objectList(raw.roles).map(normalizeExamRole),
    timeline: normalizeExamTimeline(raw.timeline),
    documents: stringList(raw.documents),
    general_requirements: objectList(raw.general_requirements).map(normalizeExamRequirement),
    subjects: objectList(raw.subjects).map(normalizeExamSubject),
    warnings: stringList(raw.warnings),
    created_at: asString(raw.created_at) || now,
    updated_at: asString(raw.updated_at) || now,
  };
}

function normalizeExamRole(value: unknown): PublicExamImportResult["roles"][number] {
  const raw = asRecord(value);
  return {
    role_id: asString(raw.role_id) || `role_${Math.random().toString(36).slice(2, 8)}`,
    notice_id: asString(raw.notice_id),
    title: asString(raw.title) || tx("Cargo a revisar"),
    area: asString(raw.area),
    level: asString(raw.level),
    education_level: asString(raw.education_level),
    required_degree: asString(raw.required_degree),
    required_registry: asString(raw.required_registry),
    required_experience: asString(raw.required_experience),
    required_certifications: stringList(raw.required_certifications),
    salary: asString(raw.salary),
    workload: asString(raw.workload),
    vacancies: asString(raw.vacancies),
    reserved_vacancies: asString(raw.reserved_vacancies),
    quota_notes: asString(raw.quota_notes),
    contract_type: asString(raw.contract_type) || "public_exam",
    employment_regime: asString(raw.employment_regime),
    location: asString(raw.location),
    requirements: objectList(raw.requirements).map(normalizeExamRequirement),
    subjects: objectList(raw.subjects).map(normalizeExamSubject),
    stages: stringList(raw.stages),
  };
}

function normalizeExamRequirement(value: unknown): PublicExamImportResult["requirements"][number] {
  const raw = asRecord(value);
  return {
    requirement_id: asString(raw.requirement_id) || `req_${Math.random().toString(36).slice(2, 8)}`,
    kind: asString(raw.kind) || "other",
    description: asString(raw.description) || tx("Requisito a revisar"),
    mandatory: asBoolean(raw.mandatory, true),
    evidence_needed: asString(raw.evidence_needed),
    matched_profile_item_ids: stringList(raw.matched_profile_item_ids),
    match_status: normalizeRequirementStatus(raw.match_status),
    confidence: normalizeProfileConfidence(raw.confidence),
    warnings: stringList(raw.warnings),
  };
}

function normalizeExamSubject(value: unknown): PublicExamImportResult["subjects"][number] {
  const raw = asRecord(value);
  return {
    name: asString(raw.name) || tx("Conteúdo programático a revisar"),
    topics: stringList(raw.topics),
    weight: definedNumber(raw.weight) ?? null,
    questions: definedNumber(raw.questions) ?? null,
    stage: asString(raw.stage),
    priority: asString(raw.priority) || "medium",
    source_excerpt: asString(raw.source_excerpt),
  };
}

function normalizeExamTimeline(value: unknown): PublicExamImportResult["timeline"] {
  const raw = asRecord(value);
  return {
    registration_start: asString(raw.registration_start),
    registration_end: asString(raw.registration_end),
    payment_deadline: asString(raw.payment_deadline),
    exam_date: asString(raw.exam_date),
    result_date: asString(raw.result_date),
    appeal_deadlines: stringList(raw.appeal_deadlines),
    document_submission_deadline: asString(raw.document_submission_deadline),
    other_dates: stringList(raw.other_dates),
    warnings: stringList(raw.warnings),
  };
}

function normalizeExamFitScore(value: unknown): PublicExamAnalyzeResult["fit_score"] {
  const raw = asRecord(value);
  return {
    overall_score: asNumber(raw.overall_score, 0),
    requirement_score: asNumber(raw.requirement_score, 0),
    timeline_score: asNumber(raw.timeline_score, 0),
    location_score: asNumber(raw.location_score, 0),
    salary_score: asNumber(raw.salary_score, 0),
    study_effort_score: asNumber(raw.study_effort_score, 0),
    profile_alignment_score: asNumber(raw.profile_alignment_score, 0),
    risk_score: asNumber(raw.risk_score, 0),
    recommendation: normalizeExamRecommendation(raw.recommendation),
    matched_requirements: objectList(raw.matched_requirements).map(normalizeExamRequirement),
    missing_requirements: objectList(raw.missing_requirements).map(normalizeExamRequirement),
    uncertain_requirements: objectList(raw.uncertain_requirements).map(normalizeExamRequirement),
    warnings: stringList(raw.warnings),
  };
}

function normalizeStudyPlan(value: unknown): PublicExamStudyPlanResult["study_plan"] {
  const raw = asRecord(value);
  return {
    days_until_exam: definedNumber(raw.days_until_exam) ?? null,
    weekly_hours: asNumber(raw.weekly_hours, 8),
    subjects: objectList(raw.subjects).map(normalizeExamSubject),
    priority_topics: stringList(raw.priority_topics),
    schedule_blocks: stringList(raw.schedule_blocks),
    warnings: stringList(raw.warnings),
  };
}

function normalizeProfileDeduplicateResult(value: unknown): ProfileDeduplicateResult {
  const raw = asRecord(value);
  return {
    suggestions: objectList(raw.suggestions).map((item) => {
      const suggestion = asRecord(item);
      return {
        suggestion_id: asString(suggestion.suggestion_id),
        item_ids: stringList(suggestion.item_ids),
        reason: asString(suggestion.reason),
        confidence: normalizeProfileConfidence(suggestion.confidence),
        proposed_title: asString(suggestion.proposed_title),
        proposed_description: asString(suggestion.proposed_description),
        sources: stringList(suggestion.sources),
      };
    }),
    message: asString(raw.message),
  };
}

function normalizeProfile(value: unknown): ProfileResult["profile"] {
  const raw = asRecord(value);
  const now = new Date().toISOString();
  return {
    profile_id: asString(raw.profile_id) || "default",
    display_name: asString(raw.display_name),
    headline: asString(raw.headline),
    summary: asString(raw.summary),
    primary_domains: stringList(raw.primary_domains),
    secondary_domains: stringList(raw.secondary_domains),
    career_moments: stringList(raw.career_moments),
    target_roles: stringList(raw.target_roles),
    target_seniority: stringList(raw.target_seniority),
    preferred_locations: stringList(raw.preferred_locations),
    preferred_work_models: stringList(raw.preferred_work_models),
    preferred_contract_types: stringList(raw.preferred_contract_types),
    constraints: objectList(raw.constraints).map(normalizeProfileItem),
    items: objectList(raw.items).map(normalizeProfileItem),
    source_summaries: objectList(raw.source_summaries).map((item) => {
      const summary = asRecord(item);
      return {
        source: asString(summary.source),
        source_type: asString(summary.source_type),
        item_count: asNumber(summary.item_count, 0),
        last_imported_at: asString(summary.last_imported_at),
      };
    }),
    created_at: asString(raw.created_at) || now,
    updated_at: asString(raw.updated_at) || now,
  };
}

function normalizeProfileItem(value: unknown): ProfileItem {
  const raw = asRecord(value);
  const now = new Date().toISOString();
  return {
    item_id: asString(raw.item_id) || `profile-item-${Math.random().toString(16).slice(2)}`,
    type: asString(raw.type) || "other",
    title: asString(raw.title) || tx("Item de perfil"),
    description: asString(raw.description),
    area: asString(raw.area),
    domain: asString(raw.domain),
    institution: asString(raw.institution),
    organization: asString(raw.organization),
    status: asString(raw.status),
    start_date: asString(raw.start_date),
    end_date: asString(raw.end_date),
    tags: stringList(raw.tags),
    skills: stringList(raw.skills),
    evidence: asString(raw.evidence),
    source: asString(raw.source) || "manual",
    source_ref: asString(raw.source_ref),
    confidence: normalizeProfileConfidence(raw.confidence),
    confirmed_by_user: asBoolean(raw.confirmed_by_user, false),
    review_status: (asString(raw.review_status) || undefined) as ProfileItem["review_status"],
    sensitive: asBoolean(raw.sensitive, false),
    created_at: asString(raw.created_at) || now,
    updated_at: asString(raw.updated_at) || now,
  };
}

function normalizeProfileConfidence(value: unknown): ProfileItem["confidence"] {
  return value === "low" || value === "medium" || value === "high" ? value : "medium";
}

function normalizeHealth(value: unknown): Health {
  const raw = asRecord(value);
  return {
    status: asString(raw.status) || "ok",
    service: asString(raw.service),
    version: asString(raw.version) || "2.4.1",
    local_first: asBoolean(raw.local_first, true),
    environment: asString(raw.environment),
    capabilities: stringList(raw.capabilities),
  };
}

function normalizeDataHealth(value: unknown): DataHealth {
  const raw = asRecord(value);
  return {
    checked_at: asString(raw.checked_at),
    healthy: asBoolean(raw.healthy, false),
    database_present: asBoolean(raw.database_present, false),
    schema_version: asNumber(raw.schema_version, 0),
    counts: numberRecord(raw.counts),
    issues: objectList(raw.issues).map((issue) => ({
      code: asString(issue.code),
      severity: normalizeDataHealthSeverity(issue.severity),
      message: asString(issue.message),
      store: asString(issue.store),
      record_id: asString(issue.record_id),
    })),
  };
}

function normalizeDataHealthSeverity(value: unknown): DataHealth["issues"][number]["severity"] {
  return value === "error" || value === "warning" || value === "info" ? value : "info";
}

function normalizeDataArchives(value: unknown): DataArchivesResult {
  return { archives: objectList(asRecord(value).archives).map(normalizeDataArchive) };
}

function normalizeDataArchive(value: unknown): DataArchive {
  const raw = asRecord(value);
  return {
    archive_name: asString(raw.archive_name),
    kind: raw.kind === "export" ? "export" : "backup",
    app_version: asString(raw.app_version),
    schema_version: asNumber(raw.schema_version, 0),
    created_at: asString(raw.created_at),
    size: asNumber(raw.size, 0),
    files_count: asNumber(raw.files_count, 0),
    download_url: asString(raw.download_url),
    excluded_files: stringList(raw.excluded_files),
    warnings: stringList(raw.warnings),
  };
}

function normalizeDataRestore(value: unknown): DataRestoreResult {
  const raw = asRecord(value);
  return {
    archive_name: asString(raw.archive_name),
    dry_run: asBoolean(raw.dry_run, true),
    files_validated: asNumber(raw.files_validated, 0),
    files_restored: asNumber(raw.files_restored, 0),
    pre_restore_backup_name: asString(raw.pre_restore_backup_name),
    excluded_files: stringList(raw.excluded_files),
    warnings: stringList(raw.warnings),
    message: asString(raw.message),
  };
}

function mockDataArchive(kind: DataArchive["kind"]): DataArchive {
  return {
    archive_name: `sotuhire-data-${kind}-${kind === "export" ? "demo" : "demo-120000"}.zip`,
    kind,
    app_version: "demo",
    schema_version: 3,
    created_at: new Date().toISOString(),
    size: 18432,
    files_count: 4,
    download_url: "",
    excluded_files: [],
    warnings: [],
  };
}

function mockDataHealth(): DataHealth {
  return {
    checked_at: new Date().toISOString(),
    healthy: true,
    database_present: true,
    schema_version: 3,
    counts: { "sqlite:profiles": 1, "sqlite:applications": 3, "sqlite:job_snapshots": 3 },
    issues: [],
  };
}

function mockDataRestore(payload: DataRestorePayload): DataRestoreResult {
  const applied = payload.apply === true && payload.confirmation === "RESTAURAR";
  return {
    archive_name: payload.archive_name,
    dry_run: !applied,
    files_validated: 4,
    files_restored: applied ? 4 : 0,
    pre_restore_backup_name: applied ? "sotuhire-data-backup-before-restore-demo.zip" : "",
    excluded_files: [],
    warnings: [],
    message: applied
      ? tx("Restauração de demonstração concluída.")
      : tx("Backup validado. Nenhum dado foi alterado."),
  };
}

function normalizeAiSettings(value: unknown): AiSettings {
  const raw = asRecord(value);
  const provider = normalizeAiProvider(raw.provider);
  const status = normalizeAiStatus(raw.status);
  return {
    provider,
    model: asString(raw.model) || defaultAiModel(provider),
    endpoint: asString(raw.endpoint),
    configured: asBoolean(raw.configured, provider === "local"),
    status,
    preset: normalizeAiPreset(raw.preset),
    use_ai: asBoolean(raw.use_ai, false),
    allow_profile: asBoolean(raw.allow_profile, true),
    allow_lattes: asBoolean(raw.allow_lattes, true),
    allow_resume: asBoolean(raw.allow_resume, true),
    allow_job: asBoolean(raw.allow_job, true),
    allow_public_exams: asBoolean(raw.allow_public_exams, asBoolean(raw.allow_radar, true)),
    allow_match: asBoolean(raw.allow_match, true),
    allow_ats: asBoolean(raw.allow_ats, true),
    allow_tailor: asBoolean(raw.allow_tailor, true),
    allow_github: asBoolean(raw.allow_github, true),
    allow_source_import: asBoolean(raw.allow_source_import, true),
    allow_extension: asBoolean(raw.allow_extension, true),
    allow_radar: asBoolean(raw.allow_radar, true),
    allow_notifications: asBoolean(raw.allow_notifications, true),
    allow_memory_context: asBoolean(raw.allow_memory_context, false),
    updated_at: asString(raw.updated_at),
    warnings: stringList(raw.warnings),
  };
}

function normalizeAiSettingsTest(value: unknown): AiSettingsTestResult {
  const raw = asRecord(value);
  const provider = normalizeAiProvider(raw.provider);
  return {
    provider,
    model: asString(raw.model) || defaultAiModel(provider),
    success: asBoolean(raw.success, false),
    configured: asBoolean(raw.configured, false),
    status: normalizeAiStatus(raw.status),
    message: asString(raw.message),
  };
}

function mockSavedAiSettings(payload: AiSettingsPayload): AiSettings {
  const configured =
    payload.provider === "local" ||
    isLocalServer(payload.provider) ||
    ((payload.provider === "gemini" ||
      payload.provider === "openai" ||
      payload.provider === "anthropic") &&
      Boolean(payload.api_key));
  return {
    ...mockAiSettings,
    provider: payload.provider === "openai_future" ? "openai" : payload.provider,
    model: payload.provider === "local" ? "local" : payload.model,
    endpoint: payload.endpoint ?? "",
    configured,
    status: configured ? (payload.provider === "local" ? "ready" : "configured") : "not_configured",
    preset: payload.preset || "custom",
    use_ai: payload.use_ai,
    allow_profile: payload.allow_profile ?? true,
    allow_lattes: payload.allow_lattes ?? true,
    allow_resume: payload.allow_resume,
    allow_job: payload.allow_job,
    allow_public_exams: payload.allow_public_exams ?? true,
    allow_match: payload.allow_match,
    allow_ats: payload.allow_ats,
    allow_tailor: payload.allow_tailor,
    allow_github: payload.allow_github,
    allow_source_import: payload.allow_source_import,
    allow_extension: payload.allow_extension ?? true,
    allow_radar: payload.allow_radar,
    allow_notifications: payload.allow_notifications ?? true,
    allow_memory_context: payload.allow_memory_context,
    updated_at: new Date().toISOString(),
    warnings: [],
  };
}

function mockAiProviders(): AiProvidersResult {
  return {
    providers: [
      {
        id: "local",
        label: tx("Local seguro"),
        status: "ready",
        requires_api_key: false,
        supports_model_catalog: false,
      },
      {
        id: "gemini",
        label: "Gemini",
        status: "not_configured",
        requires_api_key: true,
        key_url: "https://aistudio.google.com/app/apikey",
        supports_model_catalog: true,
      },
      {
        id: "openai",
        label: "OpenAI",
        status: "not_configured",
        requires_api_key: true,
        key_url: "https://platform.openai.com/api-keys",
        supports_model_catalog: true,
      },
      {
        id: "anthropic",
        label: "Anthropic (Claude)",
        status: "not_configured",
        requires_api_key: true,
        key_url: "https://platform.claude.com/settings/keys",
        supports_model_catalog: false,
      },
    ],
  };
}

function mockAiModels(provider: AiProvider): AiModelsResult {
  if (provider === "openai" || provider === "openai_future") {
    return {
      provider: "openai",
      source: "builtin",
      models: [
        {
          id: "gpt-5-mini",
          label: "GPT-5 mini",
          status: "known",
          supports_structured_output: true,
          supports_json: true,
          recommended_for: ["fast", "cost_effective", "general"],
        },
        {
          id: "gpt-5",
          label: "GPT-5",
          status: "known",
          supports_structured_output: true,
          supports_json: true,
          recommended_for: ["reasoning", "review"],
        },
      ],
    };
  }
  if (provider === "anthropic") {
    return {
      provider: "anthropic",
      source: "builtin",
      models: [
        { id: "claude-haiku-5-5", label: "Claude Haiku 5.5" },
        { id: "claude-sonnet-5-5", label: "Claude Sonnet 5.5" },
        { id: "claude-opus-5-5", label: "Claude Opus 5.5" },
      ].map((model) => ({
        ...model,
        status: "known",
        supports_structured_output: true,
        supports_json: true,
        recommended_for: [],
      })),
      updated_at: "",
      warnings: [],
    };
  }
  if (provider === "gemini") {
    return {
      provider: "gemini",
      source: "builtin",
      models: [
        {
          id: "gemini-2.5-flash",
          label: "Gemini 2.5 Flash",
          status: "known",
          supports_structured_output: true,
          supports_json: true,
          recommended_for: ["fast", "cost_effective", "general"],
        },
        {
          id: "gemini-2.5-pro",
          label: "Gemini 2.5 Pro",
          status: "known",
          supports_structured_output: true,
          supports_json: true,
          recommended_for: ["reasoning", "review"],
        },
      ],
    };
  }
  return {
    provider: "local",
    source: "builtin",
    models: [
      {
        id: "local",
        label: tx("Análise local"),
        status: "known",
        supports_structured_output: false,
        supports_json: true,
        recommended_for: ["safe", "offline", "fallback"],
      },
    ],
  };
}

function mockAiSettingsTest(payload: AiSettingsTestPayload): AiSettingsTestResult {
  const provider = payload.provider ?? "local";
  const configured = provider === "local" || Boolean(payload.api_key);
  return {
    provider,
    model: provider === "local" ? "local" : payload.model || defaultAiModel(provider),
    success: configured,
    configured,
    status: configured ? (provider === "local" ? "ready" : "configured") : "not_configured",
    message: configured
      ? tx("Provider configurado com sucesso.")
      : tx("Não foi possível testar o provider. Verifique a chave e o modelo."),
  };
}

function normalizeAiProvider(value: unknown): AiProvider {
  if (value === "openai_future") return "openai";
  return value === "gemini" ||
    value === "openai" ||
    value === "anthropic" ||
    isLocalServer(String(value))
    ? (value as AiProvider)
    : "local";
}

function normalizeAiPreset(value: unknown): AiSettings["preset"] {
  return value === "local_safe" || value === "basic" || value === "complete" || value === "custom"
    ? value
    : "custom";
}

function defaultAiModel(provider: AiProvider): string {
  if (provider === "local") return "local";
  if (provider === "openai" || provider === "openai_future") return "gpt-5-mini";
  if (provider === "anthropic") return "claude-haiku-5-5";
  if (isLocalServer(provider)) return "";
  return "gemini-2.5-flash";
}

function providerDisplayName(provider: "local" | "gemini" | "openai" | "anthropic"): string {
  if (provider === "gemini") return "Gemini";
  if (provider === "anthropic") return "Anthropic (Claude)";
  if (provider === "openai") return "OpenAI";
  return tx("Local seguro");
}

function normalizeAiProviders(value: unknown): AiProvidersResult {
  const raw = asRecord(value);
  return {
    providers: objectList(raw.providers).map((item) => ({
      id: normalizeCatalogProvider(item.id),
      label: asString(item.label) || providerDisplayName(normalizeCatalogProvider(item.id)),
      status: asString(item.status) || "available",
      requires_api_key: asBoolean(item.requires_api_key, false),
      key_url: asString(item.key_url),
      supports_model_catalog: asBoolean(item.supports_model_catalog, false),
      warnings: stringList(item.warnings),
    })),
  };
}

function normalizeAiModels(value: unknown): AiModelsResult {
  const raw = asRecord(value);
  const provider = normalizeCatalogProvider(raw.provider);
  return {
    provider,
    models: objectList(raw.models).map((item) => ({
      id: asString(item.id),
      label: asString(item.label) || asString(item.id),
      status: asString(item.status) || "known",
      supports_structured_output: asBoolean(item.supports_structured_output, true),
      supports_json: asBoolean(item.supports_json, true),
      recommended_for: stringList(item.recommended_for),
    })),
    source:
      raw.source === "cache" || raw.source === "provider_api" || raw.source === "builtin"
        ? raw.source
        : "builtin",
    updated_at: asString(raw.updated_at),
    warnings: stringList(raw.warnings),
  };
}

function normalizeCatalogProvider(value: unknown): "local" | "gemini" | "openai" | "anthropic" {
  if (value === "gemini" || value === "openai" || value === "anthropic") return value;
  return "local";
}

function normalizeAiStatus(value: unknown): AiSettingsStatus {
  return value === "configured" ||
    value === "not_configured" ||
    value === "planned" ||
    value === "error" ||
    value === "ready"
    ? value
    : "not_configured";
}

function normalizeAnalysisMode(value: unknown): "local" | "ai" | "fallback" {
  return value === "ai" || value === "fallback" || value === "local" ? value : "local";
}

function normalizeRequirementStatus(value: unknown): "matched" | "missing" | "uncertain" {
  return value === "matched" || value === "missing" || value === "uncertain" ? value : "uncertain";
}

function normalizeExamRecommendation(
  value: unknown,
): PublicExamAnalyzeResult["fit_score"]["recommendation"] {
  const allowed: PublicExamAnalyzeResult["fit_score"]["recommendation"][] = [
    "strong_fit",
    "good_fit",
    "review_requirements",
    "risky",
    "not_recommended",
    "insufficient_information",
  ];
  return allowed.includes(value as PublicExamAnalyzeResult["fit_score"]["recommendation"])
    ? (value as PublicExamAnalyzeResult["fit_score"]["recommendation"])
    : "insufficient_information";
}

function normalizeAuthenticatedBrowserStatus(value: unknown): AuthenticatedBrowserStatus {
  const raw = asRecord(value);
  return {
    available: asBoolean(raw.available, false),
    endpoint: asString(raw.endpoint) || "http://127.0.0.1:9222",
    browser: asString(raw.browser),
    message: asString(raw.message),
  };
}

function normalizeAuthenticatedBrowserCollect(value: unknown): AuthenticatedBrowserCollectResult {
  const raw = asRecord(value);
  return {
    new_count: asNumber(raw.new_count, 0),
    duplicate_count: asNumber(raw.duplicate_count, 0),
    updated_count: asNumber(raw.updated_count, 0),
    failures: stringList(raw.failures),
    opportunities: objectList(raw.opportunities).map((item) => ({
      title: asString(item.title) || tx("Oportunidade coletada"),
      company: asString(item.company),
      source_url: asString(item.source_url),
      confidence: asNumber(item.confidence, 0),
    })),
  };
}

function normalizeResumeExtract(value: unknown): ResumeExtractResult {
  const raw = asRecord(value);
  return {
    ...normalizeAnalysisMeta(raw),
    profile: normalizeResumeProfile(raw.profile),
    confidence: asNumber(raw.confidence, 0),
    low_confidence_fields: stringList(raw.low_confidence_fields),
  };
}

function normalizeResumeProfile(value: unknown): ResumeProfile {
  const raw = asRecord(value);
  const experience = objectList(raw.experience).length
    ? objectList(raw.experience).map((item) => ({
        role: asString(item.role) || tx("Experiência"),
        company: asString(item.company),
        period: asString(item.period),
        highlights: stringList(item.highlights),
      }))
    : stringList(raw.experiences).map(experienceFromText);

  return {
    id: asString(raw.id),
    name: asString(raw.name) || tx("Perfil sem nome"),
    headline: asString(raw.headline) || firstSentence(asString(raw.summary)),
    email: asString(raw.email),
    location: asString(raw.location) || asString(raw.city),
    seniority: asString(raw.seniority),
    summary: asString(raw.summary),
    skills: stringList(raw.skills),
    experience,
    education: objectOrTextList(raw.education, tx("Formação")).map((item) => ({
      name: asString(item.name),
      institution: asString(item.institution),
      status: asString(item.status),
    })),
    projects: objectOrTextList(raw.projects, tx("Projeto")).map((item) => ({
      name: asString(item.name),
      description: asString(item.description),
      links: stringList(item.links),
    })),
  };
}

function normalizeJobExtract(value: unknown): JobExtractResult {
  const raw = asRecord(value);
  return {
    ...normalizeAnalysisMeta(raw),
    job: normalizeJobPosting(raw.job),
    confidence: asNumber(raw.confidence, 0),
    low_confidence_fields: stringList(raw.low_confidence_fields),
  };
}

function normalizeJobPosting(value: unknown): JobPosting {
  const raw = asRecord(value);
  return {
    id: asString(raw.id),
    title: asString(raw.title) || tx("Vaga sem título"),
    company: asString(raw.company),
    source: asString(raw.source) || asString(raw.source_url),
    location: asString(raw.location),
    modality: asString(raw.modality),
    seniority: asString(raw.seniority),
    domain: asString(raw.domain),
    required_skills: stringList(raw.required_skills),
    preferred_skills: stringList(raw.preferred_skills).length
      ? stringList(raw.preferred_skills)
      : stringList(raw.desired_skills),
    desired_skills: stringList(raw.desired_skills),
    ats_keywords: stringList(raw.ats_keywords),
    responsibilities: stringList(raw.responsibilities),
  };
}

function normalizeMatchEnvelope(value: unknown): MatchAnalyzeResult {
  const raw = asRecord(value);
  return {
    ...normalizeAnalysisMeta(raw),
    local_first: asBoolean(raw.local_first, true),
    memory_shared_with_provider: asBoolean(raw.memory_shared_with_provider, false),
    analysis: normalizeMatch(raw.analysis),
  };
}

function normalizeMatch(value: unknown): MatchAnalysis {
  const raw = asRecord(value);
  return {
    ...normalizeAnalysisMeta(raw),
    analysis_version: "compatibility_v1",
    match_score: asNumber(raw.match_score, 0),
    confidence_score: asNumber(raw.confidence_score, 0),
    evidence_score: asNumber(raw.evidence_score, 0),
    ats_score: asNumber(raw.ats_score, 0),
    opportunity_fit_score: asNumber(raw.opportunity_fit_score, 0),
    risk_score: asNumber(raw.risk_score, 0),
    domain: asString(raw.domain),
    recommendation: asString(raw.recommendation),
    matched_requirements: requirementList(raw.matched_requirements),
    partial_requirements: requirementList(raw.partial_requirements),
    missing_requirements: requirementList(
      arrayFrom(raw.missing_requirements).length ? raw.missing_requirements : raw.missing_keywords,
    ),
    critical_gaps: requirementList(raw.critical_gaps),
    transferable_skills: stringList(raw.transferable_skills),
    safe_actions: stringList(raw.safe_actions).length
      ? stringList(raw.safe_actions)
      : stringList(raw.resume_improvements),
  };
}

function normalizeAts(value: unknown): AtsReview {
  const raw = asRecord(value);
  return {
    ...normalizeAnalysisMeta(raw),
    ats_score: asNumber(raw.ats_score, 0),
    present: stringList(raw.present),
    missing_but_safe_to_add_if_true: stringList(raw.missing_but_safe_to_add_if_true),
    missing_without_evidence: stringList(raw.missing_without_evidence),
    warnings: stringList(raw.warnings),
    ai_insights: stringList(raw.ai_insights),
    report: raw.report as AtsReview["report"],
  };
}

function normalizeTailorEnvelope(value: unknown): ResumeTailorResult {
  const raw = asRecord(value);
  return {
    ...normalizeAnalysisMeta(raw),
    safe_to_export: asBoolean(raw.safe_to_export, false),
    tailor: normalizeTailor(raw.tailor),
    ai_suggestions: stringList(raw.ai_suggestions),
    confirmed_facts_used: asNumber(raw.confirmed_facts_used, 0),
    confirmed_facts_total: asNumber(raw.confirmed_facts_total, 0),
  };
}

function normalizeTailor(value: unknown): ResumeTailor {
  const raw = asRecord(value);
  const conditional = objectList(raw.conditional_suggestions).map((item) => ({
    keyword: asString(item.keyword),
    text: asString(item.text),
  }));

  return {
    safe_keywords: stringList(raw.safe_keywords).length
      ? stringList(raw.safe_keywords)
      : stringList(raw.keywords_added),
    suggested_bullets: stringList(raw.suggested_bullets).length
      ? stringList(raw.suggested_bullets)
      : stringList(raw.improved_bullets),
    conditional_suggestions: conditional,
    warnings: stringList(raw.warnings),
    evidence_used: stringList(raw.evidence_used),
  };
}

function normalizeGithubEnvelope(value: unknown): GithubAnalyzeResult {
  const raw = asRecord(value);
  return {
    ...normalizeAnalysisMeta(raw),
    report: normalizeGithubReport(raw.report),
    profile_evidence_candidates: objectList(raw.profile_evidence_candidates).map(
      normalizeTraceEvidence,
    ),
  };
}

function normalizeAnalysisMeta(raw: JsonRecord): import("./types").AnalysisMeta {
  return {
    provider_requested:
      asString(raw.provider_requested) || asString(raw.requested_provider) || "local",
    requested_provider:
      asString(raw.requested_provider) || asString(raw.provider_requested) || "local",
    provider_used: asString(raw.provider_used) || "local",
    model_requested: asString(raw.model_requested),
    model_used: asString(raw.model_used),
    model: asString(raw.model),
    prompt_id: asString(raw.prompt_id),
    prompt_version: asString(raw.prompt_version),
    analysis_mode: normalizeAnalysisMode(raw.analysis_mode),
    fallback_used: asBoolean(raw.fallback_used, false),
    fallback_reason: asString(raw.fallback_reason),
    generated_at: asString(raw.generated_at),
    request_id: asString(raw.request_id),
    source_refs: stringList(raw.source_refs),
    evidence_used: objectList(raw.evidence_used).map((item) => ({
      title: asString(item.title),
      content: asString(item.content),
      kind: asString(item.kind),
      source: asString(item.source),
      source_ref: asString(item.source_ref),
      confidence: (["low", "medium", "high"].includes(asString(item.confidence))
        ? asString(item.confidence)
        : "medium") as "low" | "medium" | "high",
      confirmed_by_user: asBoolean(item.confirmed_by_user, false),
      sensitive: asBoolean(item.sensitive, false),
      score: asNumber(item.score, 0),
    })),
    needs_user_review: asBoolean(raw.needs_user_review, true),
    warnings: stringList(raw.warnings),
  };
}

function normalizeTraceEvidence(value: unknown): import("./types").TraceEvidence {
  const item = asRecord(value);
  return {
    title: asString(item.title),
    content: asString(item.content),
    kind: asString(item.kind),
    source: asString(item.source),
    source_ref: asString(item.source_ref),
    confidence: (["low", "medium", "high"].includes(asString(item.confidence))
      ? asString(item.confidence)
      : "medium") as "low" | "medium" | "high",
    confirmed_by_user: asBoolean(item.confirmed_by_user, false),
    sensitive: asBoolean(item.sensitive, false),
    score: asNumber(item.score, 0),
  };
}

function normalizeGithubReport(value: unknown): GithubReport {
  const raw = asRecord(value);
  const identity = asRecord(raw.repository_identity || raw.repo);
  const scores = asRecord(raw.scores);
  const stack = asRecord(raw.tech_stack);
  const architecture = asRecord(raw.architecture);
  const security = asRecord(raw.security);
  const verdict = asRecord(raw.final_verdict);

  return {
    repo: {
      owner: asString(identity.owner) || "unknown",
      name: asString(identity.name) || "repository",
      url: asString(identity.url),
      visibility: asString(identity.visibility) || "public",
    },
    quality_score: asNumber(raw.quality_score, asNumber(scores.overall_score, 0)),
    evidence_score: asNumber(raw.evidence_score, asNumber(scores.resume_evidence_score, 0)),
    languages: normalizeLanguages(raw.languages, stack.languages),
    positive_signals: coalesceStrings(
      raw.positive_signals,
      architecture.positive_signals,
      raw.testing,
      raw.documentation,
    ),
    risks: coalesceStrings(
      raw.risks,
      raw.inconsistencies,
      security.security_flags,
      verdict.main_blockers,
    ),
    portfolio_suggestions: coalesceStrings(
      raw.portfolio_suggestions,
      raw.recommendations,
      verdict.next_3_actions,
    ),
  };
}

function normalizeExtensionStatus(value: unknown): ExtensionStatus {
  const raw = asRecord(value);
  return {
    available: asBoolean(raw.available, true),
    companion_url: asString(raw.companion_url) || "http://127.0.0.1:8765",
    capture_count: asNumber(raw.capture_count, 0),
    last_capture_at: asString(raw.last_capture_at),
    message: asString(raw.message),
    profile_available: asBoolean(raw.profile_available, false),
    profile_summary: asString(raw.profile_summary),
    enabled_flows: stringList(raw.enabled_flows),
    ai_provider_status: asString(raw.ai_provider_status) || "local",
    warnings: stringList(raw.warnings),
    extension_version: asString(raw.extension_version),
    companion_version: asString(raw.companion_version),
    api_version: asString(raw.api_version),
    compatible: asBoolean(raw.compatible, true),
    capabilities: stringList(raw.capabilities),
  };
}

function normalizeExtensionCaptures(value: unknown): ExtensionCapturesResult {
  const raw = asRecord(value);
  return {
    captures: objectList(raw.captures).map((item) => ({
      id: asString(item.id),
      title: asString(item.title) || tx("Captura sem título"),
      company: asString(item.company),
      url: asString(item.url),
      domain: asString(item.domain),
      kind: asString(item.kind),
      source: asString(item.source),
      status: asString(item.status) || "captured",
      tracker_id: asString(item.tracker_id),
      profile_candidate_count: asNumber(item.profile_candidate_count, 0),
      context_signal: asString(item.context_signal),
      captured_at: asString(item.captured_at),
      updated_at: asString(item.updated_at),
      snapshot_id: asString(item.snapshot_id),
      content_hash: asString(item.content_hash),
    })),
  };
}

function normalizeExtensionContext(value: unknown): ExtensionContextResult {
  const raw = asRecord(value);
  return {
    context_summary:
      asString(raw.context_summary) || asString(asRecord(raw.context).profile_summary),
    message: asString(raw.message),
    profile_available: asBoolean(raw.profile_available, false),
    profile_summary: asString(raw.profile_summary),
    enabled_flows: stringList(raw.enabled_flows),
    ai_provider_status: asString(raw.ai_provider_status) || "local",
    warnings: stringList(raw.warnings),
  };
}

function normalizeExtensionProfileCandidates(value: unknown): ExtensionProfileCandidatesResult {
  const raw = asRecord(value);
  return {
    capture_id: asString(raw.capture_id),
    project_id: asString(raw.project_id),
    candidates: objectList(raw.candidates).map(normalizeProfileItem),
    context_summary: asString(raw.context_summary),
    warnings: stringList(raw.warnings),
    message: asString(raw.message),
  };
}

function normalizeExtensionAddToProfile(value: unknown): ExtensionAddToProfileResult {
  const raw = asRecord(value);
  return {
    capture_id: asString(raw.capture_id),
    project_id: asString(raw.project_id),
    added: objectList(raw.added).map(normalizeProfileItem),
    skipped: stringList(raw.skipped),
    message: asString(raw.message),
  };
}

function normalizeExtensionImportJob(value: unknown): ExtensionImportJobResult {
  const raw = asRecord(value);
  return {
    capture_id: asString(raw.capture_id),
    job: normalizeJobPosting(raw.job),
    message: asString(raw.message),
  };
}

function normalizeExtensionImportTracker(value: unknown): ExtensionImportTrackerResult {
  const raw = asRecord(value);
  return {
    capture_id: asString(raw.capture_id),
    tracker_id: asString(raw.tracker_id),
    message: asString(raw.message),
    provider: asString(raw.provider) || "local",
  };
}

function normalizeExtensionImportGithub(value: unknown): ExtensionImportGithubResult {
  const raw = asRecord(value);
  return {
    capture_id: asString(raw.capture_id),
    report: Object.keys(asRecord(raw.report)).length
      ? normalizeGithubReport(raw.report)
      : undefined,
    message: asString(raw.message),
  };
}

function normalizeExtensionImportPublicExam(value: unknown): ExtensionImportPublicExamResult {
  const raw = asRecord(value);
  return {
    capture_id: asString(raw.capture_id),
    draft: normalizePublicExamImportResult(raw.draft),
    message: asString(raw.message),
  };
}

function normalizeExtensionPatchCapture(value: unknown): ExtensionCapturePatchResult {
  const raw = asRecord(value);
  const captures = normalizeExtensionCaptures({ captures: [raw.capture] }).captures;
  return {
    capture: captures[0] ?? {
      id: "",
      title: "",
      url: "",
      status: "reviewed",
    },
    message: asString(raw.message),
  };
}

function normalizeSourceImports(value: unknown): SourceImportsResult {
  const raw = asRecord(value);
  return {
    items: objectList(raw.items).map(normalizeInboxItem),
    batches: objectList(raw.batches).map(normalizeImportBatch),
  };
}

function normalizeSourceImport(value: unknown): SourceImportResult {
  const raw = asRecord(value);
  return {
    batch: normalizeImportBatch(raw.batch),
    items: objectList(raw.items).map(normalizeInboxItem),
    message: asString(raw.message),
  };
}

function normalizeSourceCaptureResult(value: unknown): SourceCaptureResult {
  const raw = asRecord(value);
  return {
    capture: normalizeInboxItem(raw.capture),
    message: asString(raw.message),
  };
}

function normalizeSourceCaptureImportJob(value: unknown): SourceCaptureImportJobResult {
  const raw = asRecord(value);
  return {
    capture: normalizeInboxItem(raw.capture),
    job: normalizeJobPosting(raw.job),
    message: asString(raw.message),
  };
}

function normalizeSourceCaptureSaveTracker(value: unknown): SourceCaptureSaveTrackerResult {
  const raw = asRecord(value);
  return {
    capture: normalizeInboxItem(raw.capture),
    tracker_id: asString(raw.tracker_id),
    message: asString(raw.message),
  };
}

function normalizeSourceDedupe(value: unknown): SourceDedupeResult {
  const raw = asRecord(value);
  return {
    duplicates: objectList(raw.duplicates).map((item) => ({
      item_id: asString(item.item_id),
      duplicate_of: asString(item.duplicate_of),
      decision:
        item.decision === "confirmed_duplicate" || item.decision === "not_duplicate"
          ? item.decision
          : "possible_duplicate",
      reason: asString(item.reason),
      confidence: asNumber(item.confidence, 0),
    })),
  };
}

function normalizeSourceDirectory(value: unknown): SourceDirectoryResult {
  const raw = asRecord(value);
  return {
    sources: objectList(raw.sources).map((source) => {
      const item = asRecord(source);
      const kind = asString(item.kind);
      const status = asString(item.status);
      return {
        id: asString(item.id),
        name: asString(item.name),
        kind:
          kind === "public_feed" ||
          kind === "official_api" ||
          kind === "recurring_csv_json" ||
          kind === "manual_link" ||
          kind === "observed_origin"
            ? kind
            : "public_career_page",
        status:
          status === "available" ||
          status === "future" ||
          status === "manual_review" ||
          status === "planned"
            ? status
            : "planned",
        base_url: asString(item.base_url),
        last_checked_at: asString(item.last_checked_at),
        observation: asString(item.observation),
        requires_manual_review: asBoolean(item.requires_manual_review, true),
      };
    }),
    query: asString(raw.query),
    warnings: stringList(raw.warnings),
  };
}

function normalizeSourceExport(value: unknown): SourceExportResult {
  const raw = asRecord(value);
  return {
    format: raw.format === "json" ? "json" : "csv",
    filename: asString(raw.filename),
    content: asString(raw.content),
    item_count: asNumber(raw.item_count, 0),
  };
}

function normalizeSourceStats(value: unknown): SourceStats {
  const raw = asRecord(value);
  return {
    total: asNumber(raw.total, 0),
    duplicates: asNumber(raw.duplicates, 0),
    errors: asNumber(raw.errors, 0),
    saved_to_tracker: asNumber(raw.saved_to_tracker, 0),
    by_status: numberRecord(raw.by_status),
    by_origin: numberRecord(raw.by_origin),
  };
}

function normalizeRadarWishlists(value: unknown): RadarWishlistsResult {
  return { wishlists: objectList(asRecord(value).wishlists).map(normalizeRadarWishlist) };
}

function normalizeRadarWishlistResult(value: unknown): RadarWishlistResult {
  const raw = asRecord(value);
  return { wishlist: normalizeRadarWishlist(raw.wishlist), message: asString(raw.message) };
}

function normalizeWishlistDraft(value: unknown): WishlistDraftResult {
  const raw = asRecord(value);
  const wishlist = normalizeWishlistDraftPayload(raw.wishlist);
  return {
    wishlist,
    confidence: asNumber(raw.confidence, 0),
    detected_domains: stringList(raw.detected_domains),
    detected_career_moments: stringList(raw.detected_career_moments),
    assumptions: stringList(raw.assumptions),
    questions_to_confirm: stringList(raw.questions_to_confirm),
    warnings: stringList(raw.warnings),
    needs_user_review: asBoolean(raw.needs_user_review, true),
    provider_used: asString(raw.provider_used) || "local",
    analysis_mode: normalizeAnalysisMode(raw.analysis_mode),
  };
}

function normalizeWishlistDraftPayload(value: unknown): WishlistDraftResult["wishlist"] {
  const raw = asRecord(value);
  return {
    name: asString(raw.name) || tx("Wishlist sugerida"),
    target_titles: stringList(raw.target_titles),
    target_domains: stringList(raw.target_domains),
    target_seniority: stringList(raw.target_seniority),
    required_skills: stringList(raw.required_skills),
    desired_skills: stringList(raw.desired_skills),
    excluded_terms: stringList(raw.excluded_terms),
    locations: stringList(raw.locations),
    remote_preferences: stringList(raw.remote_preferences),
    work_model: asString(raw.work_model),
    employment_type: asString(raw.employment_type),
    salary_min: definedNumber(raw.salary_min),
    salary_currency: asString(raw.salary_currency) || "BRL",
    contract_types: stringList(raw.contract_types),
    industries: stringList(raw.industries),
    companies_include: stringList(raw.companies_include),
    companies_exclude: stringList(raw.companies_exclude),
    source_types: stringList(raw.source_types),
    min_match_score: asNumber(raw.min_match_score, 70),
    min_ats_score: asNumber(raw.min_ats_score, 60),
    notify_on_new_matches: asBoolean(raw.notify_on_new_matches, true),
    is_active: asBoolean(raw.is_active, true),
    notes: asString(raw.notes),
  };
}

function normalizeRadarWishlist(value: unknown): JobWishlist {
  const raw = asRecord(value);
  return {
    id: asString(raw.id),
    name: asString(raw.name) || "Wishlist",
    target_titles: stringList(raw.target_titles),
    target_domains: stringList(raw.target_domains),
    target_seniority: stringList(raw.target_seniority),
    required_skills: stringList(raw.required_skills),
    desired_skills: stringList(raw.desired_skills),
    excluded_terms: stringList(raw.excluded_terms),
    locations: stringList(raw.locations),
    remote_preferences: stringList(raw.remote_preferences),
    work_model: asString(raw.work_model),
    employment_type: asString(raw.employment_type),
    salary_min: definedNumber(raw.salary_min),
    salary_currency: asString(raw.salary_currency) || "BRL",
    contract_types: stringList(raw.contract_types),
    industries: stringList(raw.industries),
    companies_include: stringList(raw.companies_include),
    companies_exclude: stringList(raw.companies_exclude),
    source_types: stringList(raw.source_types),
    min_match_score: asNumber(raw.min_match_score, 70),
    min_ats_score: asNumber(raw.min_ats_score, 0),
    notify_on_new_matches: asBoolean(raw.notify_on_new_matches, true),
    notes: asString(raw.notes),
    created_at: asString(raw.created_at),
    updated_at: asString(raw.updated_at),
    is_active: asBoolean(raw.is_active, true),
  };
}

function normalizeRadarSources(value: unknown): RadarSourcesResult {
  const raw = asRecord(value);
  return {
    sources: objectList(raw.sources).map(normalizeRadarSource),
    adapters: objectList(raw.adapters).map((item) => ({
      source_type: normalizeRadarSourceType(item.source_type),
      adapter_name: asString(item.adapter_name),
      supported: asBoolean(item.supported, true),
      notes: asString(item.notes),
    })),
  };
}

function normalizeRadarSourceResult(value: unknown): RadarSourceResult {
  const raw = asRecord(value);
  return { source: normalizeRadarSource(raw.source), message: asString(raw.message) };
}

function normalizeRadarSource(value: unknown): RadarSource {
  const raw = asRecord(value);
  return {
    id: asString(raw.id),
    name: asString(raw.name) || tx("Fonte"),
    source_type: normalizeRadarSourceType(raw.source_type),
    url: asString(raw.url),
    docs_url: asString(raw.docs_url),
    status: normalizeRadarSourceStatus(raw.status),
    is_active: asBoolean(raw.is_active, true),
    requires_api_key: asBoolean(raw.requires_api_key, false),
    api_key_configured: asBoolean(raw.api_key_configured, false),
    max_results: asNumber(raw.max_results, 20),
    timeout_seconds: asNumber(raw.timeout_seconds, 6),
    rate_limit_seconds: asNumber(raw.rate_limit_seconds, 1),
    last_checked_at: asString(raw.last_checked_at),
    last_error: asString(raw.last_error),
    notes: asString(raw.notes),
    metadata: asRecord(raw.metadata),
    created_at: asString(raw.created_at),
    updated_at: asString(raw.updated_at),
  };
}

function normalizeRadarRunResult(value: unknown): RadarRunResult {
  const raw = asRecord(value);
  return {
    run: normalizeRadarRun(raw.run),
    results: objectList(raw.results).map(normalizeRadarResult),
    alerts: objectList(raw.alerts).map(normalizeRadarAlert),
    message: asString(raw.message),
  };
}

function normalizeRadarRuns(value: unknown): RadarRunsResult {
  return { runs: objectList(asRecord(value).runs).map(normalizeRadarRun) };
}

function normalizeRadarSchedules(value: unknown): RadarSchedulesResult {
  return { schedules: objectList(asRecord(value).schedules).map(normalizeRadarSchedule) };
}

function normalizeRadarScheduleResult(value: unknown): RadarScheduleResult {
  const raw = asRecord(value);
  return { schedule: normalizeRadarSchedule(raw.schedule), message: asString(raw.message) };
}

function normalizeRadarSchedule(value: unknown): RadarSchedule {
  const raw = asRecord(value);
  return {
    schedule_id: asString(raw.schedule_id),
    name: asString(raw.name) || tx("Radar agendado"),
    enabled: asBoolean(raw.enabled, true),
    wishlist_id: asString(raw.wishlist_id) || null,
    source_ids: stringList(raw.source_ids),
    keywords: stringList(raw.keywords),
    use_ai: asBoolean(raw.use_ai, false),
    use_profile_context: asBoolean(raw.use_profile_context, true),
    frequency: normalizeRadarScheduleFrequency(raw.frequency),
    interval_minutes: definedNumber(raw.interval_minutes) ?? null,
    timezone: asString(raw.timezone) || "local",
    quiet_hours_start: asString(raw.quiet_hours_start) || null,
    quiet_hours_end: asString(raw.quiet_hours_end) || null,
    cooldown_minutes: asNumber(raw.cooldown_minutes, 720),
    min_match_score: definedNumber(raw.min_match_score) ?? null,
    min_ats_score: definedNumber(raw.min_ats_score) ?? null,
    notify_on_new_matches: asBoolean(raw.notify_on_new_matches, true),
    notify_on_score_threshold: asBoolean(raw.notify_on_score_threshold, true),
    last_run_at: asString(raw.last_run_at) || null,
    next_run_at: asString(raw.next_run_at) || null,
    created_at: asString(raw.created_at),
    updated_at: asString(raw.updated_at),
    metadata: asRecord(raw.metadata),
  };
}

function normalizeRadarScheduledRunResult(value: unknown): RadarScheduledRunResult {
  const raw = asRecord(value);
  return {
    scheduled_run: normalizeRadarScheduledRun(raw.scheduled_run),
    notifications: objectList(raw.notifications).map(normalizeLocalNotification),
    message: asString(raw.message),
  };
}

function normalizeRadarScheduledRuns(value: unknown): RadarScheduledRunsResult {
  return {
    scheduled_runs: objectList(asRecord(value).scheduled_runs).map(normalizeRadarScheduledRun),
  };
}

function normalizeRadarScheduledRun(value: unknown): RadarScheduledRun {
  const raw = asRecord(value);
  return {
    run_id: asString(raw.run_id),
    schedule_id: asString(raw.schedule_id),
    started_at: asString(raw.started_at),
    finished_at: asString(raw.finished_at) || null,
    status: normalizeRadarScheduledRunStatus(raw.status),
    total_results: asNumber(raw.total_results, 0),
    new_results: asNumber(raw.new_results, 0),
    alerts_created: asNumber(raw.alerts_created, 0),
    warnings: stringList(raw.warnings),
    error: asString(raw.error) || null,
    radar_run_id: asString(raw.radar_run_id) || null,
    profile_context_used: asBoolean(raw.profile_context_used, false),
    manual: asBoolean(raw.manual, false),
    metadata: asRecord(raw.metadata),
  };
}

function normalizeRadarSchedulerStatus(value: unknown): RadarSchedulerStatus {
  const raw = asRecord(value);
  return {
    running: asBoolean(raw.running, false),
    enabled_schedules: asNumber(raw.enabled_schedules, 0),
    total_schedules: asNumber(raw.total_schedules, 0),
    next_run_at: asString(raw.next_run_at) || null,
    due_schedules: asNumber(raw.due_schedules, 0),
  };
}

function normalizeRadarRun(value: unknown): RadarRun {
  const raw = asRecord(value);
  return {
    id: asString(raw.id),
    started_at: asString(raw.started_at),
    finished_at: asString(raw.finished_at),
    source_ids: stringList(raw.source_ids),
    wishlist_id: asString(raw.wishlist_id),
    resume_used: asBoolean(raw.resume_used, false),
    total_sources: asNumber(raw.total_sources, 0),
    total_found: asNumber(raw.total_found, 0),
    total_deduped: asNumber(raw.total_deduped, 0),
    total_alerted: asNumber(raw.total_alerted, 0),
    total_errors: asNumber(raw.total_errors, 0),
    duration_ms: asNumber(raw.duration_ms, 0),
    warnings: stringList(raw.warnings),
    errors: stringList(raw.errors),
    metadata: asRecord(raw.metadata),
  };
}

function normalizeRadarResults(value: unknown): RadarResultsResult {
  return { results: objectList(asRecord(value).results).map(normalizeRadarResult) };
}

function normalizeRadarResultEnvelope(value: unknown): RadarResultEnvelope {
  const raw = asRecord(value);
  return { result: normalizeRadarResult(raw.result), message: asString(raw.message) };
}

function normalizeRadarSaveInbox(value: unknown): RadarSaveInboxResult {
  const raw = asRecord(value);
  return {
    result: normalizeRadarResult(raw.result),
    inbox_item: normalizeInboxItem(raw.inbox_item),
    message: asString(raw.message),
  };
}

function normalizeRadarSaveTracker(value: unknown): RadarSaveTrackerResult {
  const raw = asRecord(value);
  return {
    result: normalizeRadarResult(raw.result),
    tracker_id: asString(raw.tracker_id),
    message: asString(raw.message),
  };
}

function normalizeRadarResult(value: unknown): RadarResult {
  const raw = asRecord(value);
  return {
    id: asString(raw.id),
    run_id: asString(raw.run_id),
    source_id: asString(raw.source_id),
    source_name: asString(raw.source_name),
    source_type: normalizeRadarSourceType(raw.source_type),
    opportunity_type: normalizeOpportunityType(raw.opportunity_type),
    wishlist_id: asString(raw.wishlist_id),
    title: asString(raw.title) || tx("Vaga sem título"),
    company: asString(raw.company),
    url: asString(raw.url),
    location: asString(raw.location),
    work_model: asString(raw.work_model),
    employment_type: asString(raw.employment_type),
    description: asString(raw.description),
    published_at: asString(raw.published_at),
    captured_at: asString(raw.captured_at),
    normalized_text: asString(raw.normalized_text),
    dedupe_key: asString(raw.dedupe_key),
    duplicate_of: asString(raw.duplicate_of),
    match_score: asNumber(raw.match_score, 0),
    ats_score: asNumber(raw.ats_score, 0),
    wishlist_score: asNumber(raw.wishlist_score, 0),
    radar_score: asNumber(raw.radar_score, 0),
    radar_status: normalizeRadarResultStatus(raw.radar_status),
    already_in_inbox: asBoolean(raw.already_in_inbox, false),
    already_in_tracker: asBoolean(raw.already_in_tracker, false),
    warnings: stringList(raw.warnings),
    reasons: stringList(raw.reasons),
    evidence: stringList(raw.evidence),
    gaps: stringList(raw.gaps),
    next_actions: stringList(raw.next_actions),
    analysis_mode: normalizeAnalysisMode(raw.analysis_mode),
    provider_used: asString(raw.provider_used) || "local",
    metadata: asRecord(raw.metadata),
  };
}

function normalizeRadarAlerts(value: unknown): RadarAlertsResult {
  return { alerts: objectList(asRecord(value).alerts).map(normalizeRadarAlert) };
}

function normalizeRadarAlertResult(value: unknown): RadarAlertResult {
  const raw = asRecord(value);
  return { alert: normalizeRadarAlert(raw.alert), message: asString(raw.message) };
}

function normalizeRadarAlert(value: unknown): RadarAlert {
  const raw = asRecord(value);
  return {
    id: asString(raw.id),
    run_id: asString(raw.run_id),
    result_id: asString(raw.result_id),
    wishlist_id: asString(raw.wishlist_id),
    title: asString(raw.title),
    message: asString(raw.message),
    score: asNumber(raw.score, 0),
    status: normalizeRadarAlertStatus(raw.status),
    created_at: asString(raw.created_at),
    read_at: asString(raw.read_at),
    metadata: asRecord(raw.metadata),
  };
}

function normalizeRadarStats(value: unknown): RadarStats {
  const raw = asRecord(value);
  return {
    active_sources: asNumber(raw.active_sources, 0),
    total_sources: asNumber(raw.total_sources, 0),
    total_results: asNumber(raw.total_results, 0),
    new_results: asNumber(raw.new_results, 0),
    matched_results: asNumber(raw.matched_results, 0),
    unread_alerts: asNumber(raw.unread_alerts, 0),
    duplicates: asNumber(raw.duplicates, 0),
    source_errors: asNumber(raw.source_errors, 0),
    last_run_at: asString(raw.last_run_at),
  };
}

function normalizeNotifications(value: unknown): NotificationsResult {
  const raw = asRecord(value);
  return {
    notifications: objectList(raw.notifications).map(normalizeLocalNotification),
    unread_count: asNumber(raw.unread_count, 0),
  };
}

function normalizeNotificationResult(value: unknown): NotificationResult {
  const raw = asRecord(value);
  return {
    notification: normalizeLocalNotification(raw.notification),
    message: asString(raw.message),
  };
}

function normalizeNotificationBulk(value: unknown): NotificationBulkResult {
  const raw = asRecord(value);
  return {
    count: asNumber(raw.count, 0),
    message: asString(raw.message),
  };
}

function normalizeLocalNotification(value: unknown): LocalNotification {
  const raw = asRecord(value);
  return {
    notification_id: asString(raw.notification_id),
    type: asString(raw.type) || "radar_schedule",
    title: asString(raw.title) || tx("Notificação"),
    message: asString(raw.message),
    severity: normalizeNotificationSeverity(raw.severity),
    source: asString(raw.source) || "radar",
    related_entity_type: asString(raw.related_entity_type) || null,
    related_entity_id: asString(raw.related_entity_id) || null,
    created_at: asString(raw.created_at),
    read_at: asString(raw.read_at) || null,
    dismissed_at: asString(raw.dismissed_at) || null,
    metadata: asRecord(raw.metadata),
  };
}

function normalizeRadarSourceType(value: unknown): RadarSource["source_type"] {
  const allowed: RadarSource["source_type"][] = [
    "public_feed",
    "official_api",
    "manual_public_page",
    "manual_url",
    "recurring_csv_json",
    "authenticated_assisted_capture",
    "public_exam",
    "academic_call",
    "scholarship",
    "residency",
    "internship_public",
  ];
  return allowed.includes(value as RadarSource["source_type"])
    ? (value as RadarSource["source_type"])
    : "public_feed";
}

function normalizeOpportunityType(value: unknown): NonNullable<RadarResult["opportunity_type"]> {
  const allowed: NonNullable<RadarResult["opportunity_type"]>[] = [
    "job",
    "public_exam",
    "academic_call",
    "scholarship",
    "residency",
    "internship_public",
  ];
  return allowed.includes(value as NonNullable<RadarResult["opportunity_type"]>)
    ? (value as NonNullable<RadarResult["opportunity_type"]>)
    : "job";
}

function normalizeRadarSourceStatus(value: unknown): RadarSource["status"] {
  const allowed: RadarSource["status"][] = [
    "available",
    "experimental",
    "requires_official_api",
    "requires_user_key",
    "planned",
    "disabled",
    "error",
  ];
  return allowed.includes(value as RadarSource["status"])
    ? (value as RadarSource["status"])
    : "planned";
}

function normalizeRadarResultStatus(value: unknown): RadarResult["radar_status"] {
  const allowed: RadarResult["radar_status"][] = [
    "new",
    "matched",
    "ignored",
    "saved_to_inbox",
    "saved_to_tracker",
    "duplicate",
    "error",
    "archived",
  ];
  return allowed.includes(value as RadarResult["radar_status"])
    ? (value as RadarResult["radar_status"])
    : "new";
}

function normalizeRadarAlertStatus(value: unknown): RadarAlert["status"] {
  const allowed: RadarAlert["status"][] = ["unread", "read", "ignored", "saved"];
  return allowed.includes(value as RadarAlert["status"])
    ? (value as RadarAlert["status"])
    : "unread";
}

function normalizeRadarScheduleFrequency(value: unknown): RadarSchedule["frequency"] {
  const allowed: RadarSchedule["frequency"][] = ["hourly", "daily", "weekly", "custom_interval"];
  return allowed.includes(value as RadarSchedule["frequency"])
    ? (value as RadarSchedule["frequency"])
    : "daily";
}

function normalizeRadarScheduledRunStatus(value: unknown): RadarScheduledRun["status"] {
  const allowed: RadarScheduledRun["status"][] = [
    "running",
    "success",
    "warning",
    "error",
    "skipped",
  ];
  return allowed.includes(value as RadarScheduledRun["status"])
    ? (value as RadarScheduledRun["status"])
    : "warning";
}

function normalizeNotificationSeverity(value: unknown): LocalNotification["severity"] {
  const allowed: LocalNotification["severity"][] = ["info", "success", "warning", "error"];
  return allowed.includes(value as LocalNotification["severity"])
    ? (value as LocalNotification["severity"])
    : "info";
}

function normalizeInboxItem(value: unknown): SourceImportsResult["items"][number] {
  const raw = asRecord(value);
  return {
    id: asString(raw.id),
    title: asString(raw.title) || tx("Vaga sem título"),
    company: asString(raw.company),
    source_type: normalizeSourceOrigin(raw.source_type),
    source_name: asString(raw.source_name),
    source_url: asString(raw.source_url),
    origin: normalizeSourceOrigin(raw.origin),
    captured_at: asString(raw.captured_at),
    imported_at: asString(raw.imported_at),
    status: normalizeCaptureStatus(raw.status),
    raw_text: asString(raw.raw_text),
    job_url: asString(raw.job_url),
    location: asString(raw.location),
    work_model: asString(raw.work_model),
    employment_type: asString(raw.employment_type),
    seniority: asString(raw.seniority),
    domain: asString(raw.domain),
    tags: stringList(raw.tags),
    source_confidence: asNumber(raw.source_confidence, 0),
    dedupe_key: asString(raw.dedupe_key),
    duplicate_of: asString(raw.duplicate_of),
    match_score: definedNumber(raw.match_score),
    ats_score: definedNumber(raw.ats_score),
    last_analysis_at: asString(raw.last_analysis_at),
    notes: asString(raw.notes),
    metadata: asRecord(raw.metadata),
  };
}

function normalizeImportBatch(value: unknown): ImportBatch {
  const raw = asRecord(value);
  return {
    id: asString(raw.id),
    origin: normalizeSourceOrigin(raw.origin),
    source_name: asString(raw.source_name),
    source_url: asString(raw.source_url),
    created_at: asString(raw.created_at),
    total: asNumber(raw.total, 0),
    imported: asNumber(raw.imported, 0),
    errors: asNumber(raw.errors, 0),
    duplicates: asNumber(raw.duplicates, 0),
    warnings: stringList(raw.warnings),
    item_ids: stringList(raw.item_ids),
  };
}

function normalizeSourceOrigin(value: unknown): SourceImportsResult["items"][number]["origin"] {
  const allowed: SourceImportsResult["items"][number]["origin"][] = [
    "manual_text",
    "manual_url",
    "csv_import",
    "json_import",
    "extension_capture",
    "companion_capture",
    "authenticated_assisted_capture",
    "public_source",
    "public_feed",
    "official_api_future",
  ];
  return allowed.includes(value as SourceImportsResult["items"][number]["origin"])
    ? (value as SourceImportsResult["items"][number]["origin"])
    : "manual_text";
}

function normalizeCaptureStatus(value: unknown): SourceImportsResult["items"][number]["status"] {
  const allowed: SourceImportsResult["items"][number]["status"][] = [
    "new",
    "reviewed",
    "imported_to_job",
    "saved_to_tracker",
    "ignored",
    "archived",
    "duplicate",
    "error",
  ];
  return allowed.includes(value as SourceImportsResult["items"][number]["status"])
    ? (value as SourceImportsResult["items"][number]["status"])
    : "new";
}

function requiredCount(context: Record<string, unknown>): RequiredCount | undefined {
  return sumOfRequired({ met: context.required_met, total: context.required_total });
}

function sumOfRequired(value: unknown): RequiredCount | undefined {
  const { met, total } = asRecord(value);
  return typeof met === "number" && typeof total === "number" ? { met, total } : undefined;
}

function normalizeTrackerJobs(value: unknown): TrackerJobsResult {
  const raw = asRecord(value);
  const contexts = asRecord(raw.job_contexts);
  return {
    jobs: arrayFrom(raw.jobs)
      .map(normalizeTrackerJob)
      .map((job) => ({ ...job, required: requiredCount(asRecord(contexts[job.id])) })),
    context_summary: asString(raw.context_summary),
    job_contexts: Object.fromEntries(
      Object.entries(contexts).map(([id, value]) => {
        const context = asRecord(value);
        return [
          id,
          {
            context_summary: asString(context.context_summary),
            fit_reason: asString(context.fit_reason),
            next_action_hint: asString(context.next_action_hint),
            aligned_with_profile:
              typeof context.aligned_with_profile === "boolean"
                ? context.aligned_with_profile
                : null,
            recurring_gaps: stringList(context.recurring_gaps),
          },
        ];
      }),
    ),
  };
}

function normalizeTrackerJobEnvelope(value: unknown): { job: TrackerJob } {
  const raw = asRecord(value);
  return { job: { ...normalizeTrackerJob(raw.job), required: requiredCount(raw) } };
}

function normalizeTrackerJob(value: unknown): TrackerJob {
  const raw = asRecord(value);
  const analysis = asRecord(raw.analysis);
  // A vacancy saved without a comparison has zeros where there is no result yet (the same rule as
  // `was_compared` in modules/tracker/dashboard.py).
  const compared =
    [raw.match_score, raw.ats_score, analysis.match_score, analysis.ats_score].some(Boolean) ||
    [
      analysis.matched_requirements,
      analysis.partial_requirements,
      analysis.missing_requirements,
    ].some((list) => stringList(list).length > 0);
  return {
    id: asString(raw.id),
    title: asString(raw.title) || asString(raw.job_title) || tx("Vaga sem título"),
    company: asString(raw.company),
    source: asString(raw.source) || asString(raw.source_url) || stringList(raw.source_domains)[0],
    status: normalizeStatus(asString(raw.status)),
    match_score: compared ? definedNumber(raw.match_score, analysis.match_score) : undefined,
    ats_score: compared ? definedNumber(raw.ats_score, analysis.ats_score) : undefined,
    created_at: asString(raw.created_at),
    updated_at: asString(raw.updated_at),
    notes: asString(raw.notes),
    requirements: stringList(raw.requirements).length
      ? stringList(raw.requirements)
      : stringList(analysis.missing_keywords),
    job_snapshot_id: asString(raw.job_snapshot_id),
    resume_snapshot_id: asString(raw.resume_snapshot_id),
    tailored_resume_snapshot_id: asString(raw.tailored_resume_snapshot_id),
    match_analysis_snapshot_id: asString(raw.match_analysis_snapshot_id),
    ats_analysis_snapshot_id: asString(raw.ats_analysis_snapshot_id),
    source_capture_id: asString(raw.source_capture_id),
    applied_at: asString(raw.applied_at),
    stage_history: objectList(raw.stage_history),
    contact_history: objectList(raw.contact_history),
    interview_notes: asString(raw.interview_notes),
    follow_up_at: asString(raw.follow_up_at),
    outcome: asString(raw.outcome),
    outcome_reason: asString(raw.outcome_reason),
  };
}

function normalizeTrackerMetrics(value: unknown): TrackerMetrics {
  const raw = asRecord(value);
  const metrics = asRecord(raw.metrics);
  return {
    total_saved: asNumber(raw.total_saved, asNumber(metrics.total_saved, 0)),
    total_applied: asNumber(raw.total_applied, asNumber(metrics.total_applied, 0)),
    by_status: numberRecord(raw.by_status),
    required_by_status: Object.fromEntries(
      Object.entries(asRecord(raw.required_by_status)).flatMap(([status, value]) => {
        const count = sumOfRequired(value);
        return count ? [[status, count]] : [];
      }),
    ),
    response_rate: asNumber(raw.response_rate, 0),
    interview_rate: asNumber(raw.interview_rate, 0),
    offer_rate: asNumber(raw.offer_rate, 0),
    weekly_applications: objectList(raw.weekly_applications).map((item) => ({
      week: asString(item.week),
      count: asNumber(item.count, 0),
    })),
  };
}

function normalizeTrackerRequirements(value: unknown): TrackerRequirements {
  const raw = asRecord(value);
  return {
    top_requirements: objectList(raw.top_requirements).map((item) => ({
      name: asString(item.name),
      count: asNumber(item.count, 0),
      status_scope: asString(item.status_scope),
      sources: stringList(item.sources),
      candidate_has_evidence: asBoolean(item.candidate_has_evidence, false),
    })),
    critical_gaps: objectList(raw.critical_gaps).map((item) => ({
      name: asString(item.name),
      count: asNumber(item.count, 0),
      severity: asString(item.severity) || "medium",
      safe_action: asString(item.safe_action),
    })),
    requirements_by_source: objectList(raw.requirements_by_source).map((item) => ({
      source: asString(item.source),
      requirement: asString(item.requirement),
      count: asNumber(item.count, 0),
    })),
  };
}

function normalizeTrackerFunnel(value: unknown): TrackerFunnel {
  const raw = asRecord(value);
  return {
    stages: objectList(raw.stages).map((item) => ({
      status: asString(item.status),
      label: asString(item.label),
      count: asNumber(item.count, 0),
    })),
    conversion_rates: objectList(raw.conversion_rates).map((item) => ({
      from: asString(item.from) || asString(item.from_status),
      to: asString(item.to) || asString(item.to_status),
      rate: asNumber(item.rate, 0),
    })),
  };
}

function normalizeTrackerSources(value: unknown): TrackerSources {
  const raw = asRecord(value);
  return {
    sources: objectList(raw.sources).map((item) => ({
      name: asString(item.name),
      saved: asNumber(item.saved, 0),
      applied: asNumber(item.applied, 0),
      interviews: asNumber(item.interviews, 0),
      required: sumOfRequired(item.required),
      top_requirements: stringList(item.top_requirements),
    })),
  };
}

function requirementList(value: unknown): MatchRequirement[] {
  return arrayFrom(value).map((item) => {
    if (typeof item === "string") return { name: item };
    const raw = asRecord(item);
    return {
      name: asString(raw.name) || asString(raw.requirement) || tx("Requisito"),
      category: asString(raw.category),
      evidence: stringList(raw.evidence),
      reason: asString(raw.reason),
    };
  });
}

function normalizeLanguages(primary: unknown, fallback: unknown): GithubReport["languages"] {
  const objects = objectList(primary);
  if (objects.length) {
    return objects.map((item) => ({
      name: asString(item.name),
      percent: asNumber(item.percent, 0),
    }));
  }

  const names = stringList(fallback);
  if (!names.length) return [];
  const percent = Math.round(100 / names.length);
  return names.map((name) => ({ name, percent }));
}

function coalesceStrings(...values: unknown[]): string[] {
  for (const value of values) {
    const strings = stringList(value);
    if (strings.length) return strings;
  }
  return [];
}

function objectOrTextList(value: unknown, fallbackName: string): JsonRecord[] {
  const objects = objectList(value);
  if (objects.length) return objects;
  return stringList(value).map((text) => ({
    name: fallbackName,
    description: text,
    institution: text,
  }));
}

function experienceFromText(text: string): NonNullable<ResumeProfile["experience"]>[number] {
  const [role = tx("Experiência"), rest = ""] = text.split(/\s+[—-]\s+/, 2);
  return {
    role: role.trim() || tx("Experiência"),
    company: rest.trim(),
    period: "",
    highlights: [text],
  };
}

function normalizeStatus(value: string): TrackerJob["status"] {
  const aliases: Record<string, TrackerJob["status"]> = {
    ready_to_apply: "good_fit",
    tech_test: "technical_test",
    saved: "analyzed",
    response: "follow_up",
  };
  if (aliases[value]) return aliases[value];

  const allowed: TrackerJob["status"][] = [
    "found",
    "analyzed",
    "good_fit",
    "applied",
    "message_sent",
    "follow_up",
    "technical_test",
    "interview",
    "offer",
    "rejected",
    "archived",
  ];
  return allowed.includes(value as TrackerJob["status"])
    ? (value as TrackerJob["status"])
    : "found";
}

function numberRecord(value: unknown): Record<string, number> {
  return Object.fromEntries(
    Object.entries(asRecord(value)).map(([key, item]) => [key, asNumber(item, 0)]),
  );
}

function definedNumber(...values: unknown[]): number | undefined {
  for (const value of values) {
    if (typeof value === "number" && Number.isFinite(value)) return value;
    if (typeof value === "string" && value.trim() && Number.isFinite(Number(value)))
      return Number(value);
  }
  return undefined;
}

function asRecord(value: unknown): JsonRecord {
  return value && typeof value === "object" && !Array.isArray(value) ? (value as JsonRecord) : {};
}

function objectList(value: unknown): JsonRecord[] {
  return arrayFrom(value)
    .map(asRecord)
    .filter((item) => Object.keys(item).length > 0);
}

function arrayFrom(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

function stringList(value: unknown): string[] {
  return arrayFrom(value)
    .flatMap((item) => {
      if (typeof item === "string") return [item];
      const raw = asRecord(item);
      return [
        asString(raw.description) ||
          asString(raw.name) ||
          asString(raw.bullet) ||
          asString(raw.recommendation),
      ];
    })
    .map((item) => item.trim())
    .filter(Boolean);
}

function asString(value: unknown): string {
  return typeof value === "string" ? value : "";
}

function asNumber(value: unknown, fallback: number): number {
  const parsed = definedNumber(value);
  return parsed ?? fallback;
}

function asBoolean(value: unknown, fallback: boolean): boolean {
  return typeof value === "boolean" ? value : fallback;
}

function demoDocumentType(fileName: string): IngestedDocument["document_type"] {
  const extension = fileName.toLowerCase().split(".").pop();
  if (extension === "pdf" || extension === "docx" || extension === "html" || extension === "json") {
    return extension;
  }
  if (extension === "htm") return "html";
  return "txt";
}

function demoDocumentMediaType(fileName: string): string {
  return {
    pdf: "application/pdf",
    docx: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    html: "text/html",
    json: "application/json",
    txt: "text/plain",
  }[demoDocumentType(fileName)];
}

function demoResumeSourceType(fileName: string): MasterResume["source_type"] {
  const documentType = demoDocumentType(fileName);
  if (documentType === "json") return "json_resume";
  if (documentType === "html") return "txt";
  return documentType;
}

function firstSentence(value: string): string {
  return value.split(/[.!?]/)[0]?.trim() ?? "";
}

function mockProfessionalAssets(): ProfessionalAsset[] {
  const timestamp = "2026-08-03T12:00:00Z";
  return [
    {
      asset_id: "asset-demo-bio",
      asset_type: "professional_bio",
      title: tx("Bio profissional fictícia"),
      status: "review",
      content: mockMasterResume.summary,
      structured_content: {},
      profile_id: "profile-demo",
      target_opportunity_id: "",
      application_lab_session_id: "session-demo",
      evidence_scope_id: "scope-demo",
      evidence_scope: { fixture: true },
      source_refs: ["fixture://profile/demo"],
      evidence_ids: ["profile-demo-quality"],
      document_snapshot_ids: [],
      dependency_hash: "demo-dependency-hash",
      review_status: "sourced",
      created_at: timestamp,
      updated_at: timestamp,
      stale_at: null,
      stale_reason: "",
    },
    {
      asset_id: "asset-demo-message",
      asset_type: "recruiter_message",
      title: tx("Mensagem para recrutador · exemplo"),
      status: "stale",
      content: tx("Olá! Este é um texto fictício, disponível apenas para demonstrar a revisão."),
      structured_content: {},
      profile_id: "profile-demo",
      target_opportunity_id: "opportunity-demo",
      application_lab_session_id: "session-demo",
      evidence_scope_id: "scope-demo-old",
      evidence_scope: { fixture: true },
      source_refs: ["fixture://job/demo"],
      evidence_ids: [],
      document_snapshot_ids: [],
      dependency_hash: "demo-stale-hash",
      review_status: "stale",
      created_at: timestamp,
      updated_at: timestamp,
      stale_at: timestamp,
      stale_reason: tx("A vaga fictícia de origem foi atualizada."),
    },
  ];
}

export type Api = ReturnType<typeof makeApi>;

/** Body of POST /tracker/jobs with only the fields of TrackerJobCreateRequest. */
export function trackerCreateBody(payload: NewTrackerJob): Record<string, unknown> {
  const body: Record<string, unknown> = {
    title: payload.title ?? "",
    company: payload.company ?? "",
    status: payload.status ?? "found",
    notes: payload.notes ?? "",
    requirements: payload.requirements ?? [],
    privacy_acknowledged: true,
  };
  if (payload.source) body.source_url = payload.source;
  if (payload.match_score !== undefined) body.match_score = payload.match_score;
  if (payload.ats_score !== undefined) body.ats_score = payload.ats_score;
  if (payload.job_text) body.job_text = payload.job_text;
  if (payload.modality) body.modality = payload.modality;
  if (payload.seniority) body.seniority = payload.seniority;
  if (payload.source_capture_id) body.source_capture_id = payload.source_capture_id;
  return body;
}

/** Fields of ProfileItemRequest (apps/api/schemas, extra="forbid"). */
const PROFILE_ITEM_FIELDS = [
  "type",
  "title",
  "description",
  "area",
  "domain",
  "institution",
  "organization",
  "status",
  "start_date",
  "end_date",
  "tags",
  "skills",
  "evidence",
  "source",
  "source_ref",
  "confidence",
  "sensitive",
] as const;

/** Body of POST /profile/items: only contract fields, so a draft or stored item can be sent as is. */
export function profileItemBody(payload: Partial<ProfileItem>): Record<string, unknown> {
  const body: Record<string, unknown> = {};
  for (const field of PROFILE_ITEM_FIELDS) {
    const value = payload[field];
    if (value !== undefined && value !== null) body[field] = value;
  }
  return body;
}
