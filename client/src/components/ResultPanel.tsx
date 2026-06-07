import type {
  Depot,
  OptimizeSuccessResponse,
  Order,
  PointType,
  SequenceRow,
} from '../types/api';
import { formatSegmentDistance, haversineKm } from '../utils/geometry';

interface ResultPanelProps {
  result: OptimizeSuccessResponse;
  depot: Depot;
  orders: Order[];
  onReset: () => void;
}

function formatDuration(seconds: number): string {
  const totalMinutes = Math.round(seconds / 60);
  if (totalMinutes < 60) {
    return `${totalMinutes} мин.`;
  }
  const hours = Math.floor(totalMinutes / 60);
  const minutes = totalMinutes % 60;
  return minutes > 0 ? `${hours} ч. ${minutes} мин.` : `${hours} ч.`;
}

function getPointType(id: number, orderMap: Map<number, Order>): PointType {
  if (id === 0) return 'depot';
  const order = orderMap.get(id);
  return order?.mandatory ? 'mandatory' : 'optional';
}

function typeLabel(type: PointType): string {
  switch (type) {
    case 'depot':
      return 'Депо';
    case 'mandatory':
      return 'Обязательный';
    case 'optional':
      return 'Дополнительный';
  }
}

interface SequenceRowWithDistance extends SequenceRow {
  segmentDistance: string;
}

function coordsForId(
  id: number,
  depot: Depot,
  orderMap: Map<number, Order>,
): { lat: number; lng: number } | null {
  if (id === 0) {
    return { lat: depot.latitude, lng: depot.longitude };
  }
  const order = orderMap.get(id);
  if (!order) return null;
  return { lat: order.latitude, lng: order.longitude };
}

function buildSequenceRows(
  sequence: number[],
  depot: Depot,
  orderMap: Map<number, Order>,
): SequenceRowWithDistance[] {
  let prev: { lat: number; lng: number } | null = null;

  return sequence.map((id, index) => {
    const type = getPointType(id, orderMap);
    const priority = type === 'depot' ? null : (orderMap.get(id)?.priority ?? null);
    const current = coordsForId(id, depot, orderMap);

    let segmentDistance = '—';
    if (prev && current) {
      segmentDistance = formatSegmentDistance(
        haversineKm(prev.lat, prev.lng, current.lat, current.lng),
      );
    }

    if (current) {
      prev = current;
    }

    return { order: index + 1, id, type, priority, segmentDistance };
  });
}

export function ResultPanel({
  result,
  depot,
  orders,
  onReset,
}: ResultPanelProps) {
  const orderMap = new Map(orders.map((o) => [o.id, o]));
  const { route } = result;

  const totalMandatory = orders.filter((o) => o.mandatory).length;
  const mandatoryFulfilled = route.mandatory_fulfilled.length;
  const optionalCount = route.optional_visited.length;

  const rows = buildSequenceRows(route.sequence, depot, orderMap);
  const totalDistanceKm = rows.reduce((sum, row, index) => {
    if (index === 0) return sum;
    const prev = coordsForId(route.sequence[index - 1], depot, orderMap);
    const current = coordsForId(row.id, depot, orderMap);
    if (!prev || !current) return sum;
    return sum + haversineKm(prev.lat, prev.lng, current.lat, current.lng);
  }, 0);

  return (
    <section className="space-y-4 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <h2 className="text-lg font-semibold text-slate-800">Результат</h2>
        <button
          type="button"
          onClick={onReset}
          className="rounded-lg border border-slate-200 px-3 py-1.5 text-sm font-medium text-slate-600 transition hover:bg-slate-50"
        >
          Сбросить
        </button>
      </div>

      <dl className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
        <div className="rounded-lg bg-slate-50 px-3 py-2">
          <dt className="text-xs uppercase text-slate-500">Общее время</dt>
          <dd className="text-lg font-semibold text-slate-800">
            {formatDuration(route.total_time)}
          </dd>
        </div>
        <div className="rounded-lg bg-slate-50 px-3 py-2">
          <dt className="text-xs uppercase text-slate-500">Суммарный приоритет</dt>
          <dd className="text-lg font-semibold text-slate-800">
            {route.total_priority}
          </dd>
        </div>
        <div className="rounded-lg bg-slate-50 px-3 py-2">
          <dt className="text-xs uppercase text-slate-500">Обязательные</dt>
          <dd className="text-lg font-semibold text-slate-800">
            {mandatoryFulfilled} / {totalMandatory}
          </dd>
        </div>
        <div className="rounded-lg bg-slate-50 px-3 py-2">
          <dt className="text-xs uppercase text-slate-500">Дополнительные</dt>
          <dd className="text-lg font-semibold text-slate-800">{optionalCount}</dd>
        </div>
        <div className="rounded-lg bg-slate-50 px-3 py-2">
          <dt className="text-xs uppercase text-slate-500">Время расчёта</dt>
          <dd className="text-lg font-semibold text-slate-800">
            {Math.round(result.execution_time_ms)} мс
          </dd>
        </div>
        <div className="rounded-lg bg-slate-50 px-3 py-2">
          <dt className="text-xs uppercase text-slate-500">Итерации ACO</dt>
          <dd className="text-lg font-semibold text-slate-800">
            {result.iterations}
          </dd>
        </div>
        <div className="rounded-lg bg-slate-50 px-3 py-2">
          <dt className="text-xs uppercase text-slate-500">Длина маршрута</dt>
          <dd className="text-lg font-semibold text-slate-800">
            {formatSegmentDistance(totalDistanceKm)}
          </dd>
        </div>
      </dl>

      <div className="overflow-x-auto">
        <table className="w-full min-w-[420px] text-left text-sm">
          <thead>
            <tr className="border-b border-slate-200 text-xs uppercase text-slate-500">
              <th className="px-2 py-2 font-semibold">№</th>
              <th className="px-2 py-2 font-semibold">ID</th>
              <th className="px-2 py-2 font-semibold">Тип</th>
              <th className="px-2 py-2 font-semibold">Приоритет</th>
              <th className="px-2 py-2 font-semibold">От пред.</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr
                key={`${row.order}-${row.id}`}
                className="border-b border-slate-100 last:border-0"
              >
                <td className="px-2 py-2 font-medium text-slate-800">
                  {row.order}
                </td>
                <td className="px-2 py-2 text-slate-700">{row.id}</td>
                <td className="px-2 py-2">
                  <span
                    className={`inline-flex rounded-full px-2 py-0.5 text-xs font-medium ${
                      row.type === 'depot'
                        ? 'bg-emerald-100 text-emerald-800'
                        : row.type === 'mandatory'
                          ? 'bg-red-100 text-red-800'
                          : 'bg-blue-100 text-blue-800'
                    }`}
                  >
                    {typeLabel(row.type)}
                  </span>
                </td>
                <td className="px-2 py-2 text-slate-700">
                  {row.priority ?? '—'}
                </td>
                <td className="px-2 py-2 text-slate-600 tabular-nums">
                  {row.segmentDistance}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <p className="text-xs text-slate-500">
        Депо: {depot.latitude.toFixed(5)}, {depot.longitude.toFixed(5)}
      </p>
    </section>
  );
}
