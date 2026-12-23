import {
  AlertTriangle,
  ArrowLeftRight,
  Boxes,
  Check,
  CheckCircle2,
  ChevronRight,
  CircleDot,
  Clock3,
  Cpu,
  Download,
  FileCode2,
  FlaskConical,
  FolderOpen,
  GitBranch,
  Layers3,
  LoaderCircle,
  Plus,
  RefreshCw,
  Rocket,
  Search,
  Server,
  SlidersHorizontal,
  Sparkles,
  TerminalSquare,
  X,
  XCircle,
} from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";
import type { FormEvent, ReactNode } from "react";

import {
  api,
  type Evidence,
  type Inspection,
  type ParameterChange,
  type Project,
  type Promotion,
  type Revision,
  type VerificationJob,
  type WorkbenchSnapshot,
} from "./api";

const POLL_INTERVAL_MS = 1500;

function formatTime(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }
  return new Intl.DateTimeFormat("zh-CN", {
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

function shortId(value: string): string {
  const parts = value.split("-");
  return parts.at(-1)?.slice(0, 7) ?? value.slice(0, 7);
}

function formatBytes(value: number): string {
  if (value < 1024) {
    return `${value} B`;
  }
  if (value < 1024 * 1024) {
    return `${(value / 1024).toFixed(1)} KiB`;
  }
  return `${(value / 1024 / 1024).toFixed(1)} MiB`;
}

function newestFirst<T>(items: T[], date: (item: T) => string): T[] {
  return [...items].sort((left, right) => date(right).localeCompare(date(left)));
}

function errorText(error: unknown): string {
  return error instanceof Error ? error.message : "发生了未知错误";
}

const jobStatusCopy: Record<VerificationJob["status"], string> = {
  queued: "排队中",
  running: "运行中",
  passed: "已通过",
  failed: "未通过",
  interrupted: "已中断",
};

const changeStatusCopy: Record<ParameterChange["status"], string> = {
  awaiting_approval: "等待处理",
  approved: "已确认",
  applied: "已写入候选修订",
  failed: "执行失败",
};

function StatusIcon({ status }: { status: VerificationJob["status"] | "baseline" | "candidate" }) {
  if (status === "passed" || status === "baseline") {
    return <CheckCircle2 size={15} aria-hidden="true" />;
  }
  if (status === "failed") {
    return <XCircle size={15} aria-hidden="true" />;
  }
  if (status === "interrupted") {
    return <AlertTriangle size={15} aria-hidden="true" />;
  }
  if (status === "running" || status === "queued") {
    return <LoaderCircle className="spin" size={15} aria-hidden="true" />;
  }
  return <CircleDot size={15} aria-hidden="true" />;
}

interface ButtonProps {
  children: ReactNode;
  onClick?: () => void;
  disabled?: boolean;
  tone?: "primary" | "secondary" | "danger" | "quiet";
  type?: "button" | "submit";
  testId?: string;
}

function ActionButton({
  children,
  onClick,
  disabled = false,
  tone = "secondary",
  type = "button",
  testId,
}: ButtonProps) {
  return (
    <button
      className={`button button-${tone}`}
      type={type}
      onClick={onClick}
      disabled={disabled}
      data-testid={testId}
    >
      {children}
    </button>
  );
}

interface CreateProjectDialogProps {
  fakeMode: boolean;
  busy: string | null;
  onClose: () => void;
  onCreate: (input: { sourceDirectory: string; modelFile: string; name: string }) => Promise<void>;
  onDemo: () => Promise<void>;
}

function CreateProjectDialog({
  fakeMode,
  busy,
  onClose,
  onCreate,
  onDemo,
}: CreateProjectDialogProps) {
  const [name, setName] = useState("");
  const [sourceDirectory, setSourceDirectory] = useState("");
  const [modelFile, setModelFile] = useState("");
  const [choosingDirectory, setChoosingDirectory] = useState(false);
  const [pickerError, setPickerError] = useState<string | null>(null);

  async function chooseDirectory() {
    setChoosingDirectory(true);
    setPickerError(null);
    try {
      const selected = await api.selectDirectory();
      if (selected !== null) {
        setSourceDirectory(selected);
      }
    } catch (caught) {
      setPickerError(errorText(caught));
    } finally {
      setChoosingDirectory(false);
    }
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await onCreate({ sourceDirectory, modelFile, name });
  }

  return (
    <div className="dialog-backdrop" role="presentation" onMouseDown={onClose}>
      <section
        aria-labelledby="create-project-title"
        aria-modal="true"
        className="dialog"
        role="dialog"
        onMouseDown={(event) => event.stopPropagation()}
      >
        <div className="dialog-header">
          <div>
            <span className="eyebrow">NEW WORKSPACE</span>
            <h2 id="create-project-title">创建模型项目</h2>
          </div>
          <button className="icon-button" type="button" aria-label="关闭" onClick={onClose}>
            <X size={18} aria-hidden="true" />
          </button>
        </div>
        <p className="dialog-copy">
          输入一个专门存放模型、脚本和数据的目录。工作台会把它封存为不可变初始修订。
        </p>
        <form className="form-stack" onSubmit={submit}>
          <label>
            <span>项目名称</span>
            <input
              autoFocus
              autoComplete="off"
              required
              value={name}
              onChange={(event) => setName(event.target.value)}
              placeholder="例如：速度控制器"
            />
          </label>
          <div className="field-group">
            <span>模型包目录</span>
            <div className="directory-picker">
              <input
                autoComplete="off"
                required
                value={sourceDirectory}
                onChange={(event) => setSourceDirectory(event.target.value)}
                placeholder="D:\models\speed-controller"
                data-testid="model-bundle-directory"
              />
              <ActionButton
                tone="secondary"
                onClick={() => void chooseDirectory()}
                disabled={busy !== null || choosingDirectory}
                testId="choose-directory"
              >
                {choosingDirectory ? (
                  <LoaderCircle className="spin" size={16} aria-hidden="true" />
                ) : (
                  <FolderOpen size={16} aria-hidden="true" />
                )}
                选择目录
              </ActionButton>
            </div>
            {pickerError ? <small className="field-error">{pickerError}</small> : null}
          </div>
          <label>
            <span>主模型文件</span>
            <input
              autoComplete="off"
              required
              value={modelFile}
              onChange={(event) => setModelFile(event.target.value)}
              placeholder="controller.slx"
            />
          </label>
          <div className="dialog-actions">
            <ActionButton tone="quiet" onClick={onClose}>
              取消
            </ActionButton>
            <ActionButton
              type="submit"
              tone="primary"
              disabled={busy !== null || !name || !sourceDirectory || !modelFile}
              testId="create-project-submit"
            >
              {busy === "create-project" ? (
                <LoaderCircle className="spin" size={16} aria-hidden="true" />
              ) : (
                <Plus size={16} aria-hidden="true" />
              )}
              创建项目
            </ActionButton>
          </div>
        </form>
        {fakeMode ? (
          <div className="demo-callout">
            <div>
              <strong>正在使用演示后端</strong>
              <p>可以直接生成一个合成模型，用来走通全部界面。</p>
            </div>
            <ActionButton
              tone="secondary"
              onClick={onDemo}
              disabled={busy !== null}
              testId="create-demo-project"
            >
              <Sparkles size={16} aria-hidden="true" />
              载入演示项目
            </ActionButton>
          </div>
        ) : null}
      </section>
    </div>
  );
}

export function App() {
  const [snapshot, setSnapshot] = useState<WorkbenchSnapshot | null>(null);
  const [loading, setLoading] = useState(true);
  const [connectionLost, setConnectionLost] = useState(false);
  const [selectedProjectId, setSelectedProjectId] = useState<string | null>(null);
  const [selectedRevisionId, setSelectedRevisionId] = useState<string | null>(null);
  const [inspections, setInspections] = useState<Record<string, Inspection>>({});
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [target, setTarget] = useState("");
  const [parameter, setParameter] = useState("");
  const [value, setValue] = useState("");

  const refresh = useCallback(async (silent = false) => {
    try {
      const next = await api.snapshot();
      setSnapshot(next);
      setConnectionLost(false);
      return next;
    } catch (caught) {
      if (!silent) {
        setError(errorText(caught));
      }
      setConnectionLost(true);
      return null;
    } finally {
      if (!silent) {
        setLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    void refresh();
    const timer = window.setInterval(() => {
      void refresh(true);
    }, POLL_INTERVAL_MS);
    return () => window.clearInterval(timer);
  }, [refresh]);

  const projects = useMemo(
    () => newestFirst(Object.values(snapshot?.state.projects ?? {}), (item) => item.created_at),
    [snapshot],
  );
  const activeProject =
    projects.find((project) => project.project_id === selectedProjectId) ?? projects[0] ?? null;
  const projectRevisions = useMemo(() => {
    if (activeProject === null || snapshot === null) {
      return [];
    }
    return Object.values(snapshot.state.revisions)
      .filter((revision) => revision.project_id === activeProject.project_id)
      .sort((left, right) => right.created_at.localeCompare(left.created_at));
  }, [activeProject, snapshot]);
  const activeRevision =
    projectRevisions.find((revision) => revision.revision_id === selectedRevisionId) ??
    projectRevisions.find(
      (revision) => revision.revision_id === activeProject?.current_revision_id,
    ) ??
    projectRevisions[0] ??
    null;
  const revisionProject =
    activeRevision === null || snapshot === null
      ? null
      : (snapshot.state.projects[activeRevision.project_id] ?? null);
  const allEvidence =
    activeRevision === null || snapshot === null
      ? []
      : newestFirst(
          Object.values(snapshot.state.evidence).filter(
            (item) => item.revision_id === activeRevision.revision_id,
          ),
          (item) => item.finished_at,
        );
  const evidence = allEvidence[0] ?? null;
  const jobs =
    snapshot === null || activeRevision === null
      ? []
      : newestFirst(
          snapshot.jobs.filter((job) => job.revision_id === activeRevision.revision_id),
          (job) => job.created_at,
        );
  const activeJob = jobs.find((job) => job.status === "queued" || job.status === "running") ?? null;
  const projectJobs =
    snapshot === null || activeProject === null
      ? []
      : newestFirst(
          snapshot.jobs.filter(
            (job) => snapshot.state.revisions[job.revision_id]?.project_id === activeProject.project_id,
          ),
          (job) => job.created_at,
        );
  const appliedChanges =
    snapshot === null || activeProject === null
      ? []
      : newestFirst(
          Object.values(snapshot.state.changes).filter(
            (change) =>
              change.project_id === activeProject.project_id &&
              change.status === "applied",
          ),
          (change) => change.updated_at,
        );
  const projectPromotions =
    snapshot === null || activeProject === null
      ? []
      : newestFirst(
          Object.values(snapshot.state.promotions).filter(
            (promotion) => promotion.project_id === activeProject.project_id,
          ),
          (promotion) => promotion.created_at,
        );
  const inspection = activeRevision === null ? null : (inspections[activeRevision.revision_id] ?? null);
  const fakeMode = snapshot?.meta.backend_mode === "fake";

  async function execute(label: string, task: () => Promise<void>): Promise<boolean> {
    setBusy(label);
    setError(null);
    setNotice(null);
    try {
      await task();
      await refresh(true);
      return true;
    } catch (caught) {
      setError(errorText(caught));
      return false;
    } finally {
      setBusy(null);
    }
  }

  async function createProject(input: {
    sourceDirectory: string;
    modelFile: string;
    name: string;
  }) {
    await execute("create-project", async () => {
      const result = await api.createProject({
        source_directory: input.sourceDirectory,
        model_file: input.modelFile,
        name: input.name,
      });
      setSelectedProjectId(result.project.project_id);
      setSelectedRevisionId(result.revision.revision_id);
      setNotice(`已封存初始修订 ${shortId(result.revision.revision_id)}`);
      setCreateOpen(false);
    });
  }

  async function createDemo() {
    await execute("create-demo", async () => {
      const result = await api.createDemoProject();
      setSelectedProjectId(result.project.project_id);
      setSelectedRevisionId(result.revision.revision_id);
      setNotice(`演示项目已创建，初始修订 ${shortId(result.revision.revision_id)}`);
      setCreateOpen(false);
    });
  }

  async function inspectRevision() {
    if (activeRevision === null) {
      return;
    }
    const revisionId = activeRevision.revision_id;
    await execute("inspect", async () => {
      const result = await api.inspect(revisionId);
      setInspections((current) => ({ ...current, [revisionId]: result }));
      setNotice("模型事实已更新");
    });
  }

  async function startVerification() {
    if (activeRevision === null) {
      return;
    }
    const revisionId = activeRevision.revision_id;
    await execute("verify", async () => {
      await api.startVerification(revisionId, crypto.randomUUID());
      await refresh(true);
      setNotice("验证任务已提交，状态会在后台更新");
    });
  }

  async function retryJob(job: VerificationJob) {
    await execute(`retry-${job.job_id}`, async () => {
      await api.retryVerification(job.job_id);
      await refresh(true);
      setNotice("验证任务已重新排队");
    });
  }

  async function submitChange(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (activeProject === null || activeRevision === null) {
      return;
    }
    const projectId = activeProject.project_id;
    const baseRevisionId = activeRevision.revision_id;
    await execute("change", async () => {
      const result = await api.commitChange(projectId, {
        request_id: crypto.randomUUID(),
        base_revision_id: baseRevisionId,
        target,
        parameter,
        value,
      });
      setSelectedRevisionId(result.revision.revision_id);
      setTarget("");
      setParameter("");
      setValue("");
      setNotice(`已生成候选修订 ${shortId(result.revision.revision_id)}`);
    });
  }

  async function changeBaseline() {
    if (activeProject === null || activeRevision === null) {
      return;
    }
    const projectId = activeProject.project_id;
    const revisionId = activeRevision.revision_id;
    const wasPromotedBefore = projectPromotions.some(
      (promotion) => promotion.revision_id === revisionId && promotion.kind === "promote",
    );
    await execute("baseline", async () => {
      if (wasPromotedBefore) {
        await api.rollback(projectId, revisionId);
        setNotice(`已回滚到 ${shortId(revisionId)}`);
      } else {
        await api.promote(revisionId);
        setNotice(`${shortId(revisionId)} 已成为当前基线`);
      }
    });
  }

  function selectProject(project: Project) {
    setSelectedProjectId(project.project_id);
    setSelectedRevisionId(project.current_revision_id);
    setNotice(null);
  }

  function useInspectedParameter(name: string, currentValue: string) {
    const separator = name.lastIndexOf(".");
    if (separator <= 0 || separator === name.length - 1) {
      setParameter(name);
      setValue(currentValue);
      return;
    }
    setTarget(name.slice(0, separator));
    setParameter(name.slice(separator + 1));
    setValue(currentValue);
  }

  if (loading && snapshot === null) {
    return (
      <div className="boot-screen">
        <div className="boot-mark">
          <Layers3 size={28} aria-hidden="true" />
        </div>
        <p>正在连接本地模型工作台</p>
      </div>
    );
  }

  if (snapshot === null) {
    return (
      <div className="boot-screen boot-error">
        <AlertTriangle size={32} aria-hidden="true" />
        <h1>无法连接模型工作台</h1>
        <p>{error ?? "本地服务没有返回状态"}</p>
        <ActionButton tone="primary" onClick={() => void refresh()}>
          <RefreshCw size={16} aria-hidden="true" />
          重试连接
        </ActionButton>
      </div>
    );
  }

  const isBaseline = activeRevision?.revision_id === revisionProject?.current_revision_id;
  const parameters = inspectionParameters(inspection);
  const hasPassedEvidence = evidence?.passed === true;
  const wasPromotedBefore = projectPromotions.some(
    (promotion) =>
      promotion.revision_id === activeRevision?.revision_id && promotion.kind === "promote",
  );

  return (
    <div className="app-shell" data-testid="workbench">
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark">
            <Layers3 size={21} aria-hidden="true" />
          </div>
          <div>
            <strong>模型工作台</strong>
            <span>MODEL ITERATION</span>
          </div>
        </div>
        <div className="context-strip">
          <div className="context-item">
            <span>当前项目</span>
            <strong>{activeProject?.name ?? "尚未创建"}</strong>
          </div>
          <div className="context-separator" />
          <div className="context-item">
            <span>当前基线</span>
            <strong className="mono">
              {activeProject?.current_revision_id
                ? shortId(activeProject.current_revision_id)
                : "未建立"}
            </strong>
          </div>
        </div>
        <div className="topbar-actions">
          <div
            className={`backend-badge ${snapshot.meta.backend_mode}`}
            title="后端模式由启动参数固定"
          >
            <span className="backend-dot" />
            {snapshot.meta.backend_label}
          </div>
          <button
            className="top-icon-button"
            type="button"
            aria-label="立即刷新"
            onClick={() => void refresh()}
          >
            <RefreshCw size={17} aria-hidden="true" />
          </button>
        </div>
      </header>

      {connectionLost ? (
        <div className="connection-banner" role="status">
          <AlertTriangle size={15} aria-hidden="true" />
          本地服务暂时没有响应。界面会继续保留上次读取的状态并自动重连。
        </div>
      ) : null}
      {notice ? (
        <div className="toast toast-success" role="status">
          <Check size={15} aria-hidden="true" />
          <span>{notice}</span>
          <button type="button" onClick={() => setNotice(null)} aria-label="关闭提示">
            <X size={14} aria-hidden="true" />
          </button>
        </div>
      ) : null}
      {error ? (
        <div className="toast toast-error" role="alert">
          <AlertTriangle size={15} aria-hidden="true" />
          <span>{error}</span>
          <button type="button" onClick={() => setError(null)} aria-label="关闭错误">
            <X size={14} aria-hidden="true" />
          </button>
        </div>
      ) : null}

      <div className="workspace">
        <aside className="project-rail">
          <div className="rail-heading">
            <div>
              <span className="eyebrow">PROJECTS</span>
              <h2>项目</h2>
            </div>
            <button
              className="square-action"
              type="button"
              aria-label="创建项目"
              data-testid="open-create-project"
              onClick={() => setCreateOpen(true)}
            >
              <Plus size={17} aria-hidden="true" />
            </button>
          </div>
          <div className="project-list">
            {projects.map((project) => (
              <button
                className={`project-card ${
                  project.project_id === activeProject?.project_id ? "active" : ""
                }`}
                type="button"
                key={project.project_id}
                onClick={() => selectProject(project)}
              >
                <span className="project-icon">
                  <Boxes size={16} aria-hidden="true" />
                </span>
                <span className="project-copy">
                  <strong>{project.name}</strong>
                  <small>{formatTime(project.created_at)}</small>
                </span>
                <ChevronRight size={15} aria-hidden="true" />
              </button>
            ))}
            {projects.length === 0 ? (
              <p className="rail-empty">还没有项目。创建项目后会在这里显示。</p>
            ) : null}
          </div>

          {activeProject ? (
            <>
              <div className="rail-divider" />
              <div className="revision-heading">
                <div>
                  <span className="eyebrow">REVISIONS</span>
                  <h3>修订时间线</h3>
                </div>
                <span className="count-badge">{projectRevisions.length}</span>
              </div>
              <div className="timeline">
                {projectRevisions.map((revision) => {
                  const revisionEvidence = Object.values(snapshot.state.evidence)
                    .filter((item) => item.revision_id === revision.revision_id)
                    .sort((left, right) => right.finished_at.localeCompare(left.finished_at))[0];
                  const isCurrent = revision.revision_id === activeProject.current_revision_id;
                  const isRunning = snapshot.jobs.some(
                    (job) =>
                      job.revision_id === revision.revision_id &&
                      (job.status === "queued" || job.status === "running"),
                  );
                  return (
                    <button
                      className={`timeline-item ${
                        revision.revision_id === activeRevision?.revision_id ? "selected" : ""
                      }`}
                      type="button"
                      key={revision.revision_id}
                      onClick={() => setSelectedRevisionId(revision.revision_id)}
                      data-testid={`revision-${shortId(revision.revision_id)}`}
                    >
                      <span className="timeline-node">
                        <span
                          className={`timeline-dot ${
                            isCurrent
                              ? "baseline"
                              : revisionEvidence?.passed
                                ? "passed"
                                : revisionEvidence && !revisionEvidence.passed
                                  ? "failed"
                                  : "candidate"
                          }`}
                        />
                      </span>
                      <span className="timeline-copy">
                        <strong className="mono">{shortId(revision.revision_id)}</strong>
                        <small>
                          {isCurrent
                            ? "当前基线"
                            : isRunning
                              ? "正在验证"
                              : revisionEvidence?.passed
                                ? "验证通过"
                                : revisionEvidence
                                  ? "验证未通过"
                                  : "候选修订"}
                        </small>
                      </span>
                      <time>{formatTime(revision.created_at)}</time>
                    </button>
                  );
                })}
              </div>
            </>
          ) : null}
        </aside>

        <main className="main-canvas">
          {activeProject === null || activeRevision === null ? (
            <section className="welcome-panel">
              <div className="welcome-orbit">
                <div className="orbit-ring orbit-one" />
                <div className="orbit-ring orbit-two" />
                <div className="welcome-mark">
                  <GitBranch size={31} aria-hidden="true" />
                </div>
              </div>
              <span className="eyebrow">LOCAL MODEL WORKBENCH</span>
              <h1>让模型迭代有迹可循</h1>
              <p>
                把模型包封存为不可变修订，在一次性工作副本中改参，用独立会话验证，再由你决定哪份结果成为基线。
              </p>
              <div className="welcome-actions">
                <ActionButton
                  tone="primary"
                  onClick={() => setCreateOpen(true)}
                  testId="empty-create-project"
                >
                  <Plus size={17} aria-hidden="true" />
                  创建模型项目
                </ActionButton>
                {fakeMode ? (
                  <ActionButton tone="secondary" onClick={() => void createDemo()}>
                    <Sparkles size={16} aria-hidden="true" />
                    载入演示项目
                  </ActionButton>
                ) : null}
              </div>
              <div className="welcome-facts">
                <span>
                  <CheckCircle2 size={15} aria-hidden="true" /> 不可变修订
                </span>
                <span>
                  <CheckCircle2 size={15} aria-hidden="true" /> 独立验证会话
                </span>
                <span>
                  <CheckCircle2 size={15} aria-hidden="true" /> 可追踪回滚
                </span>
              </div>
            </section>
          ) : (
            <>
              <div className="revision-header">
                <div className="revision-title">
                  <span className="eyebrow">SELECTED REVISION</span>
                  <div className="revision-title-row">
                    <h1 className="mono">{activeRevision.revision_id}</h1>
                    {isBaseline ? (
                      <span className="status-pill status-baseline">
                        <CheckCircle2 size={14} aria-hidden="true" /> 当前基线
                      </span>
                    ) : (
                      <span className="status-pill status-candidate">候选修订</span>
                    )}
                  </div>
                  <p>
                    {activeRevision.parent_revision_id
                      ? `派生自 ${shortId(activeRevision.parent_revision_id)}`
                      : "由模型包首次封存"}
                    <span>·</span>
                    {formatTime(activeRevision.created_at)}
                  </p>
                </div>
                <div className="revision-actions">
                  <ActionButton
                    tone="secondary"
                    onClick={() => void inspectRevision()}
                    disabled={busy !== null}
                    testId="inspect-revision"
                  >
                    {busy === "inspect" ? (
                      <LoaderCircle className="spin" size={16} aria-hidden="true" />
                    ) : (
                      <Search size={16} aria-hidden="true" />
                    )}
                    读取模型
                  </ActionButton>
                  <ActionButton
                    tone="primary"
                    onClick={() => void startVerification()}
                    disabled={busy !== null || activeJob !== null}
                    testId="verify-revision"
                  >
                    {activeJob || busy === "verify" ? (
                      <LoaderCircle className="spin" size={16} aria-hidden="true" />
                    ) : (
                      <FlaskConical size={16} aria-hidden="true" />
                    )}
                    {activeJob ? jobStatusCopy[activeJob.status] : "验证修订"}
                  </ActionButton>
                </div>
              </div>

              <div className="canvas-scroll">
                <section className="fact-card">
                  <div className="section-heading">
                    <div>
                      <span className="section-icon">
                        <Cpu size={17} aria-hidden="true" />
                      </span>
                      <div>
                        <h2>模型事实</h2>
                        <p>来自当前后端在一次干净物化中的读取结果</p>
                      </div>
                    </div>
                    {inspection ? (
                      <span className="source-chip">
                        <Server size={13} aria-hidden="true" />
                        {inspection.backend}
                      </span>
                    ) : null}
                  </div>
                  {inspection === null ? (
                    <div className="inline-empty">
                      <div className="inline-empty-icon">
                        <Search size={21} aria-hidden="true" />
                      </div>
                      <div>
                        <strong>还没有读取这份修订</strong>
                        <p>按需读取，避免每次切换修订都启动一次 MATLAB 会话。</p>
                      </div>
                      <ActionButton tone="secondary" onClick={() => void inspectRevision()}>
                        读取模型
                      </ActionButton>
                    </div>
                  ) : (
                    <>
                      <p className="inspection-summary">{inspection.summary}</p>
                      {parameters.length > 0 ? (
                        <div className="parameter-table">
                          <div className="parameter-row parameter-head">
                            <span>参数路径</span>
                            <span>当前值</span>
                            <span />
                          </div>
                          {parameters.map((item) => (
                            <div className="parameter-row" key={item.name}>
                              <code>{item.name}</code>
                              <strong>{item.value}</strong>
                              <button
                                type="button"
                                className="text-button"
                                onClick={() => useInspectedParameter(item.name, item.value)}
                              >
                                用于修改
                              </button>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <div className="text-empty">
                          当前后端只返回了概览文本，没有可归一化的参数表。
                        </div>
                      )}
                      <details className="raw-details">
                        <summary>
                          <TerminalSquare size={15} aria-hidden="true" />
                          查看后端原始返回
                          <ChevronRight size={15} aria-hidden="true" />
                        </summary>
                        <pre>{rawInspectionText(inspection)}</pre>
                      </details>
                    </>
                  )}
                </section>

                <section className="evidence-section">
                  <div className="section-heading standalone">
                    <div>
                      <span className="section-icon">
                        <FlaskConical size={17} aria-hidden="true" />
                      </span>
                      <div>
                        <h2>验证证据</h2>
                        <p>只有通过验证的修订才能成为基线</p>
                      </div>
                    </div>
                    {evidence ? (
                      <span
                        className={`status-pill ${
                          evidence.passed ? "status-passed" : "status-failed"
                        }`}
                      >
                        <StatusIcon status={evidence.passed ? "passed" : "failed"} />
                        {evidence.passed ? "验证通过" : "验证未通过"}
                      </span>
                    ) : null}
                  </div>
                  {evidence ? (
                    <EvidenceCard evidence={evidence} />
                  ) : (
                    <div className="empty-evidence">
                      <Clock3 size={21} aria-hidden="true" />
                      <div>
                        <strong>这份修订还没有验证证据</strong>
                        <p>验证会在后台运行。完成后，检查项、输出工件和摘要会出现在这里。</p>
                      </div>
                    </div>
                  )}
                </section>
              </div>
            </>
          )}
        </main>

        <aside className="control-rail">
          {activeProject && activeRevision ? (
            <>
              <section className="control-section">
                <div className="control-heading">
                  <span className="eyebrow">DIRECT ACTION</span>
                  <h2>修改参数</h2>
                </div>
                <div className="base-chip">
                  <span>基于修订</span>
                  <strong className="mono">{shortId(activeRevision.revision_id)}</strong>
                </div>
                <form className="change-form" onSubmit={submitChange}>
                  <label>
                    <span>目标模块或模型</span>
                    <input
                      autoComplete="off"
                      required
                      value={target}
                      onChange={(event) => setTarget(event.target.value)}
                      placeholder="mini/Gain"
                      data-testid="change-target"
                    />
                  </label>
                  <label>
                    <span>参数名</span>
                    <input
                      autoComplete="off"
                      required
                      value={parameter}
                      onChange={(event) => setParameter(event.target.value)}
                      placeholder="Gain"
                      data-testid="change-parameter"
                    />
                  </label>
                  <label>
                    <span>新值</span>
                    <input
                      autoComplete="off"
                      required
                      value={value}
                      onChange={(event) => setValue(event.target.value)}
                      placeholder="5"
                      data-testid="change-value"
                    />
                  </label>
                  <p className="direct-note">
                    提交即作为你的本地操作执行，直接生成候选修订。界面不进入审批流程。
                  </p>
                  <ActionButton
                    type="submit"
                    tone="primary"
                    disabled={busy !== null || !target || !parameter || !value}
                    testId="submit-change"
                  >
                    {busy === "change" ? (
                      <LoaderCircle className="spin" size={16} aria-hidden="true" />
                    ) : (
                      <SlidersHorizontal size={16} aria-hidden="true" />
                    )}
                    生成候选修订
                  </ActionButton>
                </form>
              </section>

              <section className="control-section baseline-control">
                <div className="control-heading compact">
                  <span className="eyebrow">BASELINE</span>
                  <h2>基线控制</h2>
                </div>
                {isBaseline ? (
                  <div className="baseline-current">
                    <CheckCircle2 size={18} aria-hidden="true" />
                    <div>
                      <strong>这是当前基线</strong>
                      <p>新修订会默认从这里开始。</p>
                    </div>
                  </div>
                ) : hasPassedEvidence ? (
                  <>
                    <p className="control-note">
                      {wasPromotedBefore
                        ? "这份修订曾通过验证，可以切回它。"
                        : "这份修订已有通过证据，可以成为新基线。"}
                    </p>
                    <ActionButton
                      tone={wasPromotedBefore ? "secondary" : "primary"}
                      onClick={() => void changeBaseline()}
                      disabled={busy !== null}
                      testId="change-baseline"
                    >
                      {wasPromotedBefore ? (
                        <ArrowLeftRight size={16} aria-hidden="true" />
                      ) : (
                        <Rocket size={16} aria-hidden="true" />
                      )}
                      {wasPromotedBefore ? "回滚到此修订" : "设为当前基线"}
                    </ActionButton>
                  </>
                ) : (
                  <div className="baseline-locked">
                    <AlertTriangle size={17} aria-hidden="true" />
                    <p>先取得通过的验证证据，才能把这份修订设为基线。</p>
                  </div>
                )}
              </section>

              <section className="control-section activity-section">
                <div className="control-heading compact">
                  <span className="eyebrow">ACTIVITY</span>
                  <h2>后台任务</h2>
                </div>
                <div className="activity-list">
                  {projectJobs.map((job) => (
                    <article className={`job-card job-${job.status}`} key={job.job_id}>
                      <div className="job-topline">
                        <span className={`job-status job-status-${job.status}`}>
                          <StatusIcon status={job.status} />
                          {jobStatusCopy[job.status]}
                        </span>
                        <time>{formatTime(job.updated_at)}</time>
                      </div>
                      <strong className="mono">验证 {shortId(job.revision_id)}</strong>
                      {job.error ? <p>{job.error}</p> : null}
                      {job.status === "interrupted" ||
                      (job.status === "failed" && job.evidence_id === null) ? (
                        <button
                          type="button"
                          className="text-button"
                          disabled={busy !== null}
                          onClick={() => void retryJob(job)}
                        >
                          <RefreshCw size={13} aria-hidden="true" />
                          重试任务
                        </button>
                      ) : null}
                    </article>
                  ))}
                  {projectJobs.length === 0 ? (
                    <p className="activity-empty">还没有后台验证任务。</p>
                  ) : null}
                </div>
              </section>

              <section className="control-section activity-section">
                <div className="control-heading compact">
                  <span className="eyebrow">HISTORY</span>
                  <h2>迭代记录</h2>
                </div>
                <div className="change-history">
                  {appliedChanges.slice(0, 6).map((change) => (
                    <article className="history-item" key={change.operation_id}>
                      <span className="history-icon">
                        <SlidersHorizontal size={14} aria-hidden="true" />
                      </span>
                      <div>
                        <strong>
                          {shortId(change.base_revision_id)} → {change.revision_id ? shortId(change.revision_id) : "未生成"}
                        </strong>
                        <p>
                          <code>{change.target}</code> · {change.parameter} = {change.value}
                        </p>
                      </div>
                      <time>{formatTime(change.updated_at)}</time>
                    </article>
                  ))}
                  {appliedChanges.length === 0 ? (
                    <p className="activity-empty">还没有已应用的修改。</p>
                  ) : null}
                </div>
              </section>
            </>
          ) : (
            <div className="control-placeholder">
              <SlidersHorizontal size={25} aria-hidden="true" />
              <h2>操作台</h2>
              <p>选择或创建项目后，这里会显示直接修改、基线控制和后台任务。</p>
            </div>
          )}
        </aside>
      </div>

      {createOpen ? (
        <CreateProjectDialog
          fakeMode={fakeMode}
          busy={busy}
          onClose={() => setCreateOpen(false)}
          onCreate={createProject}
          onDemo={createDemo}
        />
      ) : null}
    </div>
  );
}

function EvidenceCard({ evidence }: { evidence: Evidence }) {
  return (
    <article className={`evidence-card ${evidence.passed ? "passed" : "failed"}`}>
      <div className="evidence-meta">
        <div>
          <span>开始</span>
          <strong>{formatTime(evidence.started_at)}</strong>
        </div>
        <div>
          <span>完成</span>
          <strong>{formatTime(evidence.finished_at)}</strong>
        </div>
        <div>
          <span>证据编号</span>
          <strong className="mono">{shortId(evidence.evidence_id)}</strong>
        </div>
      </div>
      <div className="check-list">
        {evidence.checks.map((check, index) => (
          <div className="check-row" key={`${check.name}-${index}`}>
            <span className={`check-icon ${check.passed ? "pass" : "fail"}`}>
              {check.passed ? (
                <Check size={14} aria-hidden="true" />
              ) : (
                <X size={14} aria-hidden="true" />
              )}
            </span>
            <div>
              <strong>{check.name}</strong>
              {check.detail ? <p>{check.detail}</p> : null}
            </div>
          </div>
        ))}
      </div>
      {evidence.outputs.length > 0 ? (
        <div className="artifact-list">
          <span className="eyebrow">OUTPUT ARTIFACTS</span>
          {evidence.outputs.map((artifact) => (
            <a
              href={api.artifactUrl(artifact.sha256)}
              className="artifact-row"
              key={`${artifact.role}-${artifact.sha256}`}
              download
            >
              <span className="artifact-icon">
                <FileCode2 size={16} aria-hidden="true" />
              </span>
              <span>
                <strong>{artifact.role}</strong>
                <small>
                  {artifact.media_type} · {formatBytes(artifact.size)}
                </small>
              </span>
              <Download size={15} aria-hidden="true" />
            </a>
          ))}
        </div>
      ) : null}
    </article>
  );
}

function inspectionParameters(inspection: Inspection | null): Array<{ name: string; value: string }> {
  if (inspection === null) {
    return [];
  }
  const raw = inspection.data.parameters;
  if (typeof raw !== "object" || raw === null || Array.isArray(raw)) {
    return [];
  }
  return Object.entries(raw)
    .filter(([name]) => name.includes("."))
    .map(([name, value]) => ({
      name,
      value: typeof value === "string" ? value : JSON.stringify(value),
    }));
}

function rawInspectionText(inspection: Inspection): string {
  const raw = inspection.data.text;
  if (typeof raw === "string") {
    return raw;
  }
  return JSON.stringify(inspection.data, null, 2);
}
