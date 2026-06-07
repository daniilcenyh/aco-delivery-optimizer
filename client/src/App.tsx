import { Play, RotateCcw } from 'lucide-react';
import { useCallback } from 'react';
import { zodResolver } from '@hookform/resolvers/zod';
import { useForm } from 'react-hook-form';

import { useAppContext } from './context/AppContext';
import { useOptimize } from './hooks/useOptimize';
import type { OptimizeRequest, OptimizeSuccessResponse } from './types/api';
import {
  optimizeFormSchema,
  type OptimizeFormValues,
} from './utils/validation';
import { DepotForm } from './components/DepotForm';
import { OrderList } from './components/OrderList';
import { ResultPanel } from './components/ResultPanel';
import { RouteMap } from './components/RouteMap';
import { Spinner } from './components/Spinner';

export function App() {
  const { state, dispatch, timeLimitSeconds } = useAppContext();
  const { form, loading, error, result } = state;

  const {
    handleSubmit,
    setValue,
    formState: { errors },
  } = useForm<OptimizeFormValues>({
    resolver: zodResolver(optimizeFormSchema),
    defaultValues: {
      depot: form.depot,
      orders: form.orders,
      time_limit: form.timeLimit,
    },
    values: {
      depot: form.depot,
      orders: form.orders,
      time_limit: form.timeLimit,
    },
  });

  const onStart = useCallback(() => {
    dispatch({ type: 'SET_LOADING', payload: true });
    dispatch({ type: 'SET_ERROR', payload: null });
  }, [dispatch]);

  const onSuccess = useCallback(
    (data: OptimizeSuccessResponse) => {
      dispatch({ type: 'SET_RESULT', payload: data });
      dispatch({ type: 'SET_LOADING', payload: false });
    },
    [dispatch],
  );

  const onError = useCallback(
    (message: string) => {
      dispatch({ type: 'SET_ERROR', payload: message });
      dispatch({ type: 'SET_LOADING', payload: false });
    },
    [dispatch],
  );

  const { optimize } = useOptimize(onStart, onSuccess, onError);

  const onSubmit = handleSubmit(async () => {
    const payload: OptimizeRequest = {
      depot: form.depot,
      orders: form.orders,
      time_limit: timeLimitSeconds,
    };

    await optimize(payload);
  });

  const handleReset = () => {
    dispatch({ type: 'RESET' });
  };

  const handleTimeLimitChange = (value: number) => {
    dispatch({ type: 'SET_TIME_LIMIT', payload: value });
    setValue('time_limit', value, { shouldValidate: true });
  };

  const orderFieldErrors = form.orders.map((_, index) => {
    const orderError = errors.orders?.[index];
    if (!orderError) return undefined;
    return Object.fromEntries(
      Object.entries(orderError).map(([key, val]) => [
        key,
        typeof val === 'object' && val && 'message' in val
          ? String(val.message)
          : undefined,
      ]),
    ) as Partial<Record<keyof (typeof form.orders)[0], string>>;
  });

  return (
    <div className="min-h-screen bg-slate-100">
      <header className="border-b border-slate-200 bg-white px-4 py-4 shadow-sm">
        <div className="mx-auto flex max-w-[1600px] flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-xl font-bold text-slate-900">
              Оптимизация маршрута доставки
            </h1>
            <p className="text-sm text-slate-500">
              Ant Colony Optimization · Orienteering Problem
            </p>
          </div>
          <button
            type="button"
            onClick={handleReset}
            className="inline-flex items-center gap-2 rounded-lg border border-slate-200 px-3 py-2 text-sm font-medium text-slate-600 transition hover:bg-slate-50"
          >
            <RotateCcw className="h-4 w-4" />
            Сбросить
          </button>
        </div>
      </header>

      <main className="mx-auto grid max-w-[1600px] grid-cols-1 gap-4 p-4 lg:grid-cols-[minmax(320px,38%)_1fr]">
        <aside className="flex max-h-[calc(100vh-88px)] flex-col gap-4 overflow-y-auto rounded-xl bg-slate-50/80 p-1">
          <form onSubmit={onSubmit} className="flex flex-col gap-4">
            <DepotForm
              depot={form.depot}
              onChange={(depot) => {
                dispatch({ type: 'SET_DEPOT', payload: depot });
                setValue('depot', depot, { shouldValidate: true });
              }}
              errors={{
                latitude: errors.depot?.latitude?.message,
                longitude: errors.depot?.longitude?.message,
              }}
            />

            <OrderList
              orders={form.orders}
              onAdd={() => dispatch({ type: 'ADD_ORDER' })}
              onChange={(order) =>
                dispatch({ type: 'UPDATE_ORDER', payload: order })
              }
              onRemove={(id) => dispatch({ type: 'REMOVE_ORDER', payload: id })}
              orderErrors={orderFieldErrors}
              listError={
                typeof errors.orders?.message === 'string'
                  ? errors.orders.message
                  : undefined
              }
            />

            <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-500">
                Лимит времени смены
              </h2>
              <div className="flex flex-wrap items-end gap-3">
                <label className="flex min-w-[120px] flex-1 flex-col gap-1 text-sm">
                  <span className="font-medium text-slate-700">Значение</span>
                  <input
                    type="number"
                    min={1}
                    value={form.timeLimit}
                    onChange={(e) =>
                      handleTimeLimitChange(parseFloat(e.target.value) || 0)
                    }
                    className="rounded-lg border border-slate-300 px-3 py-2 outline-none transition focus:border-accent focus:ring-2 focus:ring-accent/20"
                  />
                </label>
                <div className="flex rounded-lg border border-slate-200 p-1">
                  <button
                    type="button"
                    onClick={() =>
                      dispatch({
                        type: 'SET_TIME_LIMIT_UNIT',
                        payload: 'seconds',
                      })
                    }
                    className={`rounded-md px-3 py-1.5 text-sm font-medium transition ${
                      form.timeLimitUnit === 'seconds'
                        ? 'bg-accent text-white'
                        : 'text-slate-600 hover:bg-slate-50'
                    }`}
                  >
                    Секунды
                  </button>
                  <button
                    type="button"
                    onClick={() =>
                      dispatch({
                        type: 'SET_TIME_LIMIT_UNIT',
                        payload: 'minutes',
                      })
                    }
                    className={`rounded-md px-3 py-1.5 text-sm font-medium transition ${
                      form.timeLimitUnit === 'minutes'
                        ? 'bg-accent text-white'
                        : 'text-slate-600 hover:bg-slate-50'
                    }`}
                  >
                    Минуты
                  </button>
                </div>
              </div>
              {errors.time_limit && (
                <p className="mt-2 text-xs text-red-600">
                  {errors.time_limit.message}
                </p>
              )}
              <p className="mt-2 text-xs text-slate-500">
                Отправляется на сервер: {timeLimitSeconds} с
              </p>
            </section>

            {error && (
              <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-accent px-4 py-3 text-sm font-semibold text-white shadow-md transition hover:bg-accent-hover disabled:cursor-not-allowed disabled:opacity-60"
            >
              {loading ? (
                <Spinner size="sm" />
              ) : (
                <Play className="h-4 w-4 fill-current" />
              )}
              {loading ? 'Расчёт маршрута…' : 'Оптимизировать маршрут'}
            </button>
          </form>
        </aside>

        <section className="flex min-h-[480px] flex-col gap-4">
          <div className="relative min-h-[360px] flex-1">
            {loading && (
              <div className="absolute inset-0 z-10 flex items-center justify-center rounded-xl bg-white/70 backdrop-blur-sm">
                <Spinner label="Оптимизация маршрута…" />
              </div>
            )}

            {result ? (
              <RouteMap
                depot={form.depot}
                orders={form.orders}
                sequence={result.route.sequence}
              />
            ) : (
              <RouteMap
                depot={form.depot}
                orders={form.orders}
                sequence={[0, ...form.orders.map((o) => o.id), 0]}
              />
            )}
          </div>

          {result && (
            <ResultPanel
              result={result}
              depot={form.depot}
              orders={form.orders}
              onReset={handleReset}
            />
          )}

          {!result && !loading && (
            <div className="rounded-xl border border-dashed border-slate-300 bg-white/60 px-4 py-8 text-center text-sm text-slate-500">
              Заполните форму и нажмите «Оптимизировать маршрут», чтобы увидеть
              результат на карте и в сводке.
            </div>
          )}
        </section>
      </main>
    </div>
  );
}
