export interface Workplace {
  workplace_id: string;
  workplace_name: string;
  hub_station: string;
  postcode?: string;
  region?: string;
  lat: number;
  lng: number;
  sector_focus: string;
  lines?: string[];
  is_featured?: boolean;
  is_precomputed?: boolean;
}

export interface TransitLine {
  line_code: string;
  line_name: string;
  mode: "Train" | "Metro" | "Light Rail" | "Bus";
  color_hex: string;
  corridor: string;
  peak_headway_mins: number;
  base_on_time_pct: number;
  avg_peak_delay_mins: number;
  rain_delay_multiplier: number;
  annual_patronage_m: number;
}

export interface LiveWeather {
  station_name: string;
  temp_c: number;
  rainfall_mm: number;
  wind_kmh: number;
  humidity_pct: number;
  condition: "clear" | "rain" | "heavy_rain" | "storm";
  source: string;
  observed_at: string;
}

export interface ShapItem {
  feature: string;
  label: string;
  feature_value: string;
  contribution: number;
  direction: string;
}

export interface ScoredSuburb {
  rank: number;
  suburb_slug: string;
  suburb_name: string;
  postcode: string;
  region: string;
  lat: number;
  lng: number;
  nearest_station: string;
  primary_line: string;
  line_name: string;
  line_mode: string;
  line_color: string;
  secondary_lines: string[];
  walk_to_station_mins: number;
  weekly_rent_aud: number;
  within_budget: boolean;
  budget_delta_aud: number;
  rent_share_of_salary_pct: number | null;
  rent_yoy_pct: number;
  transfers: number;
  scheduled_commute_mins: number;
  predicted_delay_mins: number;
  p90_delay_mins: number;
  effective_commute_mins: number;
  on_time_rate_pct: number;
  liveability_index: number;
  walkability_score: number;
  green_space_score: number;
  amenity_score: number;
  safety_score: number;
  seifa_irsad: number;
  commute_by_transit_pct: number;
  highlight_tag: string;
  match_score: number;
  baseline_score: number;
  shap_breakdown: ShapItem[];
}

export interface RecommendResponse {
  data_source: string;
  workplace: Workplace;
  query_summary: {
    weekly_budget_aud: number;
    annual_salary_aud: number | null;
    bedrooms: number;
    departure_hour: number;
    weather_scenario: string;
    weather_label: string;
    suburbs_within_budget: number;
    total_suburbs_evaluated: number;
    sydney_baseline_score: number;
    normalized_weights: {
      budget: number;
      commute: number;
      reliability: number;
      liveability: number;
    };
  };
  top_5: ScoredSuburb[];
  all_suburbs: ScoredSuburb[];
}

export interface DelayPredictionResponse {
  data_source: string;
  prediction: {
    line_code: string;
    line_name: string;
    mode: string;
    color_hex: string;
    expected_delay_mins: number;
    p90_delay_mins: number;
    delay_prob_pct: number;
    on_time_prob_pct: number;
    risk_tier: "Low" | "Moderate" | "High" | "Severe";
    base_delay_mins: number;
    shap_breakdown: ShapItem[];
    model_version: string;
  };
  model_card: {
    version: string;
    training_rows: number;
    regressor_algorithm: string;
    regressor_metrics: {
      mae_mins: number;
      rmse_mins: number;
      r2_score: number;
      test_samples: number;
      p90_residual_mins: number;
    };
    classifier_algorithm: string;
    classifier_metrics: {
      roc_auc: number;
      accuracy: number;
      f1_score: number;
      brier_score: number;
      test_samples: number;
    };
    global_feature_importances: {
      feature: string;
      label: string;
      importance: number;
    }[];
  };
}

export interface HeatmapCell {
  line_code: string;
  line_name: string;
  mode: string;
  color_hex: string;
  hour_of_day: number;
  day_type: string;
  avg_delay_mins: number;
  p90_delay_mins: number;
  delay_prob_pct: number;
  on_time_rate_pct: number;
  rain_avg_delay_mins: number;
  sample_trips: number;
}

export interface SuburbEfficiencyRow {
  suburb_slug: string;
  suburb_name: string;
  postcode: string;
  region: string;
  primary_line: string;
  median_rent_2br_unit: number;
  cbd_scheduled_mins: number;
  cbd_effective_mins: number;
  cbd_avg_delay_mins: number;
  on_time_rate_pct: number;
  rent_to_punctuality_ratio: number;
  value_efficiency_score: number;
  liveability_index: number;
  affordability_tier: string;
}

export interface LineLeaderboardRow {
  line_code: string;
  line_name: string;
  mode: string;
  color_hex: string;
  base_on_time_pct: number;
  avg_peak_delay_mins: number;
  rain_peak_delay_mins: number;
  rain_penalty_mins: number;
  worst_hour: number;
  worst_hour_delay_mins: number;
  annual_patronage_m: number;
}

export interface HeatmapResponse {
  data_source: string;
  day_type: "weekday" | "weekend";
  hours: number[];
  lines: TransitLine[];
  heatmap_cells: HeatmapCell[];
  line_leaderboard: LineLeaderboardRow[];
  suburb_efficiency: SuburbEfficiencyRow[];
}

export interface DataLakeFile {
  file_id: string;
  file_name: string;
  layer: string;
  source_agency: string;
  row_count: number;
  size_bytes: number;
  drive_url: string;
  uploaded_at?: string;
}

export interface ServiceAlert {
  alert_id: string;
  line_code: string;
  route_ids: string[];
  header_text: string;
  effect: string;
  ingested_at?: string;
}

export interface LiveStreamLineCard {
  line_code: string;
  line_name: string;
  mode: string;
  color_hex: string;
  active_trips: number;
  observations: number;
  avg_delay_mins: number;
  max_delay_mins: number;
  on_time_pct: number;
  delayed_5m_count: number;
}

export interface LiveDelayedTrip {
  trip_id: string;
  route_id: string;
  line_code: string;
  color_hex: string;
  stop_name: string;
  delay_mins: number;
  is_cancelled: boolean;
  status: string;
  scheduled_sydney: string;
}

export interface LiveStreamResponse {
  source: string;
  cached: boolean;
  streaming_live: boolean;
  feed_timestamp_sydney: string;
  feed_errors?: string[];
  summary: {
    active_observations: number;
    active_trips: number;
    network_on_time_pct: number;
    max_delay_mins: number;
    active_alerts: number;
  };
  lines: LiveStreamLineCard[];
  top_delayed_trips: LiveDelayedTrip[];
  alerts: ServiceAlert[];
  persistence: {
    persisted: boolean;
    trips_inserted?: number;
    alerts_upserted?: number;
    reason?: string;
    error?: string;
  };
}

export interface PipelineResponse {
  data_source: string;
  data_provenance?: string;
  gdrive_root_url?: string;
  data_lake_files?: DataLakeFile[];
  service_alerts?: ServiceAlert[];
  medallion_layers: {
    layer: string;
    schema: string;
    security: string;
    tables: { name: string; rows: number; source: string }[];
  }[];
  recent_runs: {
    run_id: string;
    pipeline_name: string;
    layer: string;
    status: string;
    source_mode: string;
    rows_processed: number;
    dbt_tests_passed: number;
    dbt_tests_total: number;
    duration_seconds: number;
    notes: string;
    executed_at: string;
  }[];
  ml_registry: {
    model_name: string;
    model_version: string;
    algorithm: string;
    target_variable: string;
    training_rows: number;
    metrics: Record<string, number>;
    trained_at: string;
  }[];
  live_weather: LiveWeather;
  automation: {
    orchestrator: string;
    schedule: string;
    database: string;
    hosting: string;
  };
}

export interface BootstrapResponse {
  data_source: string;
  workplaces: Workplace[];
  transit_lines: TransitLine[];
  live_weather: LiveWeather;
  ml_summary: {
    version: string;
    training_rows: number;
    regressor_metrics: Record<string, number>;
    classifier_metrics: Record<string, number>;
  };
}
