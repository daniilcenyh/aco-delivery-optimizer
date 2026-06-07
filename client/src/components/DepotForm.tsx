import type { Depot } from '../types/api';

interface DepotFormProps {
  depot: Depot;
  onChange: (depot: Depot) => void;
  errors?: {
    latitude?: string;
    longitude?: string;
  };
}

export function DepotForm({ depot, onChange, errors }: DepotFormProps) {
  return (
    <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-500">
        Депо (начальная точка)
      </h2>
      <div className="grid grid-cols-2 gap-3">
        <label className="flex flex-col gap-1 text-sm">
          <span className="font-medium text-slate-700">Широта</span>
          <input
            type="number"
            step="any"
            value={depot.latitude}
            onChange={(e) =>
              onChange({ ...depot, latitude: parseFloat(e.target.value) || 0 })
            }
            className="rounded-lg border border-slate-300 px-3 py-2 outline-none transition focus:border-accent focus:ring-2 focus:ring-accent/20"
          />
          {errors?.latitude && (
            <span className="text-xs text-red-600">{errors.latitude}</span>
          )}
        </label>
        <label className="flex flex-col gap-1 text-sm">
          <span className="font-medium text-slate-700">Долгота</span>
          <input
            type="number"
            step="any"
            value={depot.longitude}
            onChange={(e) =>
              onChange({ ...depot, longitude: parseFloat(e.target.value) || 0 })
            }
            className="rounded-lg border border-slate-300 px-3 py-2 outline-none transition focus:border-accent focus:ring-2 focus:ring-accent/20"
          />
          {errors?.longitude && (
            <span className="text-xs text-red-600">{errors.longitude}</span>
          )}
        </label>
      </div>
    </section>
  );
}
