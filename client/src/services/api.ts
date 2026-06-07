import axios, { AxiosError, isAxiosError } from 'axios';

import type {
  ApiErrorDetail,
  OptimizeRequest,
  OptimizeResponse,
  OptimizeSuccessResponse,
  OptimizeTaskResponse,
} from '../types/api';

const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000';

const client = axios.create({
  baseURL: API_URL,
  headers: { 'Content-Type': 'application/json' },
  timeout: 60_000,
});

export function parseApiError(error: unknown): string {
  if (isAxiosError(error)) {
    const axiosError = error as AxiosError<{ detail?: string | ApiErrorDetail }>;

    if (!axiosError.response) {
      return 'Не удалось соединиться с сервером. Убедитесь, что бэкенд запущен.';
    }

    const { status, data } = axiosError.response;
    const detail = data?.detail;

    if (typeof detail === 'string') {
      return detail;
    }

    if (detail && typeof detail === 'object') {
      if (detail.message) {
        const extra =
          detail.estimated_minimum_time != null
            ? ` (минимум ~${Math.ceil(detail.estimated_minimum_time / 60)} мин.)`
            : '';
        return `${detail.message}${extra}`;
      }
      if (detail.error) {
        return detail.error;
      }
    }

    return `Ошибка сервера (${status})`;
  }

  if (error instanceof Error) {
    return error.message;
  }

  return 'Произошла неизвестная ошибка';
}

export async function optimizeRoute(
  payload: OptimizeRequest,
): Promise<OptimizeSuccessResponse> {
  const { data } = await client.post<OptimizeResponse>('/optimize', payload);

  if (data.status === 'pending') {
    return pollOptimizeTask(data.task_id);
  }

  return data;
}

async function pollOptimizeTask(
  taskId: string,
  maxAttempts = 60,
  intervalMs = 2000,
): Promise<OptimizeSuccessResponse> {
  for (let attempt = 0; attempt < maxAttempts; attempt++) {
    const { data } = await client.get<OptimizeTaskResponse>(
      `/optimize/${taskId}`,
    );

    if (data.status === 'success' && data.result) {
      return data.result;
    }

    if (data.status === 'failure') {
      throw new Error(data.error ?? 'Оптимизация завершилась с ошибкой');
    }

    await new Promise((resolve) => setTimeout(resolve, intervalMs));
  }

  throw new Error('Превышено время ожидания результата оптимизации');
}

export { API_URL };
