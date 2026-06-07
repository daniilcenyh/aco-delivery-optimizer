/** API request/response types aligned with backend OpenAPI schema. */

export interface Depot {
  id: number;
  latitude: number;
  longitude: number;
}

export interface Order {
  id: number;
  latitude: number;
  longitude: number;
  service_time: number;
  priority: number;
  mandatory: boolean;
}

export interface OptimizeRequest {
  depot: Depot;
  orders: Order[];
  time_limit: number;
  travel_matrix?: number[][];
}

export interface RouteResult {
  sequence: number[];
  total_time: number;
  total_priority: number;
  visited_orders: number[];
  mandatory_fulfilled: number[];
  optional_visited: number[];
}

export interface OptimizeSuccessResponse {
  status: 'success';
  route: RouteResult;
  fitness: number;
  iterations: number;
  execution_time_ms: number;
}

export interface OptimizeAsyncResponse {
  status: 'pending';
  task_id: string;
  message: string;
}

export interface OptimizeTaskResponse {
  status: 'pending' | 'success' | 'failure';
  task_id: string;
  result?: OptimizeSuccessResponse;
  error?: string;
}

export type OptimizeResponse = OptimizeSuccessResponse | OptimizeAsyncResponse;

export interface ApiErrorDetail {
  error?: string;
  message?: string;
  estimated_minimum_time?: number;
}

export type PointType = 'depot' | 'mandatory' | 'optional';

export interface SequenceRow {
  order: number;
  id: number;
  type: PointType;
  priority: number | null;
}
