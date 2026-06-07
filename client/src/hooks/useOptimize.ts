import { useCallback } from 'react';

import { optimizeRoute, parseApiError } from '../services/api';
import type { OptimizeRequest, OptimizeSuccessResponse } from '../types/api';

interface UseOptimizeResult {
  optimize: (payload: OptimizeRequest) => Promise<OptimizeSuccessResponse>;
}

export function useOptimize(
  onStart: () => void,
  onSuccess: (result: OptimizeSuccessResponse) => void,
  onError: (message: string) => void,
): UseOptimizeResult {
  const optimize = useCallback(
    async (payload: OptimizeRequest) => {
      onStart();
      try {
        const result = await optimizeRoute(payload);
        onSuccess(result);
        return result;
      } catch (error) {
        onError(parseApiError(error));
        throw error;
      }
    },
    [onError, onStart, onSuccess],
  );

  return { optimize };
}
