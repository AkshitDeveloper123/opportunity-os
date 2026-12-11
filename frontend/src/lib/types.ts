export interface UserSummary {
  id: string;
  email: string;
  full_name: string;
  role: "student" | "admin" | string;
  is_active: boolean;
  onboarding_completed: boolean;
  last_login_at?: string | null;
  created_at: string;
}

export interface SessionResponse {
  authenticated: boolean;
  user: UserSummary | null;
}

export interface UserSkill {
  id: string;
  skill_id: string;
  slug: string;
  name: string;
  category: string;
  proficiency: "beginner" | "intermediate" | "advanced";
  evidence_note?: string | null;
}

export interface StudentProfile {
  id: string;
  user_id: string;
  avatar_url?: string | null;
  country?: string | null;
  state?: string | null;
  city?: string | null;
  nationality?: string | null;
  college?: string | null;
  branch?: string | null;
  degree?: string | null;
  academic_year?: number | null;
  semester?: number | null;
  age?: number | null;
  age_band?: string | null;
  interests: string[];
  career_goals?: string | null;
  weekly_availability_hours?: number | null;
  bio?: string | null;
  onboarding_completed: boolean;
  updated_at: string;
}

export interface UserPreference {
  id: string;
  user_id: string;
  preferred_categories: string[];
  preferred_modes: string[];
  preferred_locations: string[];
  preferred_radius_km?: number | null;
  free_only?: boolean | null;
  min_stipend_inr?: number | null;
  notification_categories: string[];
  notification_frequency: "realtime" | "daily" | "weekly";
  digest_enabled: boolean;
  email_notifications_enabled: boolean;
  quiet_hours_start?: string | null;
  quiet_hours_end?: string | null;
  timezone: string;
}

export interface MissingProfileField {
  field: string;
  label: string;
  impact: string;
}

export interface ProfileBundle {
  user_id: string;
  email: string;
  full_name: string;
  role: string;
  profile: StudentProfile;
  preferences: UserPreference;
  skills: UserSkill[];
  missing_for_eligibility: MissingProfileField[];
  completion_percent: number;
}

export interface ScoreBreakdown {
  category_fit: number;
  interests_and_topics: number;
  skills_overlap: number;
  mode_fit: number;
  location_fit: number;
  cost_and_stipend_fit: number;
  beginner_fit: number;
  total: number;
  weights_note: string;
}

export interface EligibilityReport {
  opportunity_id: string;
  status: "eligible" | "likely_eligible" | "uncertain" | "not_eligible";
  relevance_score: number;
  urgency_label: string;
  reliability_label: string;
  effort_hours?: number | null;
  passed_reasons: string[];
  failed_reasons: string[];
  unknown_reasons: string[];
  match_reasons: string[];
  score_breakdown: ScoreBreakdown;
  missing_profile_fields: string[];
  computed_at: string;
}

export interface OpportunityRequirement {
  open_to_all_countries?: boolean | null;
  eligible_countries?: string[] | null;
  eligible_states?: string[] | null;
  eligible_cities?: string[] | null;
  required_nationalities?: string[] | null;
  min_age?: number | null;
  max_age?: number | null;
  allowed_degrees?: string[] | null;
  allowed_branches?: string[] | null;
  min_academic_year?: number | null;
  max_academic_year?: number | null;
  student_only?: boolean | null;
  team_required?: boolean | null;
  source_eligibility_text?: string | null;
}

export interface OpportunitySkillItem {
  skill_id: string;
  slug: string;
  name: string;
  requirement_level: string;
}

export interface OpportunityListItem {
  id: string;
  title: string;
  slug: string;
  summary: string;
  category: string;
  organiser: string;
  organiser_type?: string | null;
  mode: "online" | "in_person" | "hybrid" | string;
  country?: string | null;
  country_code?: string | null;
  state?: string | null;
  city?: string | null;
  application_deadline_at?: string | null;
  event_start_at?: string | null;
  event_end_at?: string | null;
  timezone?: string | null;
  is_date_only: boolean;
  is_free?: boolean | null;
  fee_amount?: string | null;
  stipend_text?: string | null;
  stipend_inr?: number | null;
  prize_text?: string | null;
  prize_inr?: number | null;
  team_size_min?: number | null;
  team_size_max?: number | null;
  beginner_friendly?: boolean | null;
  preparation_effort_hours?: number | null;
  official_source_url?: string | null;
  registration_url?: string | null;
  source_platform: string;
  is_demo_data: boolean;
  is_picked: boolean;
  verification_status: string;
  is_expired: boolean;
  last_checked_at?: string | null;
  tags: string[];
  skills: OpportunitySkillItem[];
  is_saved: boolean;
  eligibility_status: "eligible" | "likely_eligible" | "uncertain" | "not_eligible";
  relevance_score: number;
  urgency_label: string;
  reliability_label: string;
  match_reasons: string[];
}

export interface OpportunityDetail extends OpportunityListItem {
  description: string;
  venue?: string | null;
  application_open_at?: string | null;
  temporal_precision?: Record<string, string | null> | null;
  requirements?: OpportunityRequirement | null;
  eligibility_report: EligibilityReport;
  created_at: string;
  updated_at: string;
}

export interface OpportunityListResponse {
  items: OpportunityListItem[];
  total: number;
  page: number;
  page_size: number;
  has_more: boolean;
}

export interface ApplicationItem {
  id: string;
  user_id: string;
  opportunity_id?: string | null;
  opportunity_title?: string | null;
  opportunity_deadline?: string | null;
  opportunity_is_demo: boolean;
  title_override?: string | null;
  status: string;
  notes?: string | null;
  next_action?: string | null;
  next_action_due_at?: string | null;
  external_link?: string | null;
  applied_at?: string | null;
  linked_task_count: number;
  created_at: string;
  updated_at: string;
}

export interface SubtaskItem {
  id: string;
  task_id: string;
  title: string;
  is_completed: boolean;
  position: number;
}

export interface TaskItem {
  id: string;
  user_id: string;
  opportunity_id?: string | null;
  application_id?: string | null;
  team_id?: string | null;
  title: string;
  description?: string | null;
  category: string;
  priority: "low" | "medium" | "high" | "urgent";
  status: "todo" | "in_progress" | "done";
  due_at?: string | null;
  is_date_only: boolean;
  estimated_minutes?: number | null;
  completed_at?: string | null;
  subtasks: SubtaskItem[];
  created_at: string;
  updated_at: string;
}

export interface CalendarEventItem {
  id: string;
  user_id: string;
  opportunity_id?: string | null;
  task_id?: string | null;
  title: string;
  description?: string | null;
  event_type: string;
  start_at: string;
  end_at?: string | null;
  timezone: string;
  is_date_only: boolean;
  location?: string | null;
  created_at: string;
}

export interface WeeklyPlanResponse {
  weekly_availability_hours: number;
  total_planned_minutes: number;
  note: string;
  suggestions: Array<{
    day_label: string;
    task_id?: string | null;
    title: string;
    estimated_minutes: number;
    reason: string;
  }>;
}

export interface InboxItem {
  id: string;
  user_id: string;
  title: string;
  source_type: string;
  source_label?: string | null;
  source_url?: string | null;
  raw_content: string;
  extracted_payload?: Record<string, unknown> | null;
  status: string;
  converted_type?: string | null;
  converted_entity_id?: string | null;
  captured_at: string;
  created_at: string;
}

export interface LearningResource {
  id: string;
  roadmap_id: string;
  title: string;
  url?: string | null;
  resource_type: string;
  notes?: string | null;
  is_completed: boolean;
  is_grounded: boolean;
  created_at: string;
}

export interface LearningRoadmap {
  id: string;
  user_id: string;
  opportunity_id?: string | null;
  title: string;
  template_days: number;
  goal_summary?: string | null;
  known_skill_gaps: string[];
  unknown_skill_checks: string[];
  milestones: Array<{
    id: string;
    day_label: string;
    title: string;
    estimated_hours: number;
    completed: boolean;
  }>;
  ai_generated: boolean;
  ai_notice: string;
  markdown_prompt_cache?: string | null;
  resources: LearningResource[];
  created_at: string;
  updated_at: string;
}

export interface TeamMemberItem {
  id: string;
  team_id: string;
  user_id?: string | null;
  display_name: string;
  role: string;
  invite_status: string;
  notes?: string | null;
  created_at: string;
}

export interface TeamItem {
  id: string;
  owner_user_id: string;
  opportunity_id?: string | null;
  opportunity_title?: string | null;
  name: string;
  description?: string | null;
  looking_for_roles: string[];
  members: TeamMemberItem[];
  tasks_count: number;
  created_at: string;
}

export interface AchievementItem {
  id: string;
  user_id: string;
  opportunity_id?: string | null;
  title: string;
  issuer: string;
  category: string;
  achieved_on?: string | null;
  credential_url?: string | null;
  description?: string | null;
  is_self_reported: boolean;
  created_at: string;
}

export interface NotificationItem {
  id: string;
  category: string;
  title: string;
  body: string;
  link_url?: string | null;
  is_read: boolean;
  delivered_channels: string[];
  created_at: string;
}

export interface ActionApprovalItem {
  id: string;
  action_type: string;
  title: string;
  summary: string;
  payload: Record<string, unknown>;
  autonomy_tier: string;
  status: string;
  executed_entity_id?: string | null;
  created_at: string;
  reviewed_at?: string | null;
}

export interface AgentRunItem {
  id: string;
  provider: string;
  model_name?: string | null;
  prompt_redacted: string;
  response_summary: string;
  tool_calls_log: Array<Record<string, unknown>>;
  data_freshness_label: string;
  status: string;
  latency_ms?: number | null;
  created_at: string;
}

export interface AssistantChatResponse {
  provider: string;
  provider_configured: boolean;
  reply: string;
  data_freshness_label: string;
  tool_calls: Array<Record<string, unknown>>;
  proposed_approvals: ActionApprovalItem[];
  run_id: string;
}

export interface SourceStatusItem {
  id: string;
  key: string;
  name: string;
  base_url: string;
  api_url?: string | null;
  is_enabled: boolean;
  requires_api_key: boolean;
  auth_configured: boolean;
  last_sync_at?: string | null;
  last_success_at?: string | null;
  last_error?: string | null;
  rate_limit_info?: string | null;
  attribution_text?: string | null;
  total_opportunities: number;
}

export interface SyncRunItem {
  id: string;
  source_id: string;
  source_key: string;
  status: string;
  trigger_type: string;
  worker_mode: string;
  records_fetched: number;
  records_created: number;
  records_updated: number;
  records_skipped: number;
  error_message?: string | null;
  started_at: string;
  finished_at?: string | null;
}
