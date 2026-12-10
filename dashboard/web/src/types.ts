export interface KPI {
  total_divergences: number;
  snapshots: number;
  helm_divergences: number;
  kustomize_divergences: number;
  lifecycle_signatures: number;
  maintenance_events: number;
  linked_observations: number;
  case_studies: number;
  repositories: number;
  human_labels: number;
}

export interface PipelineStage {
  id: number;
  name: string;
  label: string;
  group: string;
  status: string;
}

export interface TimelinePoint {
  date: string;
  divergences: number;
  maintenance: number;
}

export interface NameValue {
  name: string;
  value: number;
}

export interface MaintenanceEvent {
  date: string;
  title: string;
  category: string;
  files_changed: number;
}

export interface DivergenceRow {
  config_path: string;
  env_pair: string;
  resource_kind: string;
  resource_name: string;
  category: string;
  research_category: string;
  diff_type: string;
  config_tool: string;
  value_env_a: string;
  value_env_b: string;
  evidence_level: string;
  snapshot_id: string;
  automated_assessment: string;
  evidence_notes: string;
  heuristic_rationale: string;
}

export interface LifecycleRow {
  config_path: string;
  env_pair: string;
  comparison_layer: string;
  research_category: string;
  snapshots_persisted: number;
  duration_days: number;
  event_observed: number;
}

export interface Snapshot {
  id: string;
  month: string;
  sha: string;
  date: string;
}

export interface Hypothesis {
  id: string;
  statement: string;
  rq: string;
  status: string;
  reason: string;
}

export interface CaseStudy {
  repo_id: string;
  n_divergences: number;
  n_snapshots: number;
  categories: Record<string, number>;
  research_categories: Record<string, number>;
  env_pairs: Record<string, number>;
  maintenance_episodes?: number;
  corrective_events?: number;
  exemplar_divergences?: Array<Record<string, string>>;
}

export interface ProvisionalLabels {
  total: number;
  labels: NameValue[];
  confidence: NameValue[];
  categories: NameValue[];
}

export interface DashboardData {
  run_id: string;
  repo_id: string;
  finished_at: string;
  kpi: KPI;
  pipeline_stages: PipelineStage[];
  timeline: TimelinePoint[];
  category_distribution: NameValue[];
  research_category_distribution: NameValue[];
  env_pair_distribution: NameValue[];
  lifecycle_persistence: Array<{ snapshots: number; signatures: number }>;
  maintenance_categories: NameValue[];
  maintenance_timeline: MaintenanceEvent[];
  provisional_labels: ProvisionalLabels;
  divergence_table: DivergenceRow[];
  lifecycle_table: LifecycleRow[];
  snapshots: Snapshot[];
  hypotheses: Hypothesis[];
  base_model: Record<string, unknown>;
  robustness: Array<Record<string, unknown>>;
  km_curve: Array<{ days: number; survival_prob: number }>;
  survival: { n_items: number; n_resolved: number; n_censored: number; scientific_note: string };
  rq1: Record<string, unknown>;
  case_studies: CaseStudy[];
  diff_type_distribution: NameValue[];
  tool_distribution: NameValue[];
}
