import { Trash2 } from 'lucide-react';

import type { Order } from '../types/api';

interface OrderFormProps {
  order: Order;
  index: number;
  onChange: (order: Order) => void;
  onRemove: (id: number) => void;
  errors?: Partial<Record<keyof Order, string>>;
}

export function OrderForm({
  order,
  index,
  onChange,
  onRemove,
  errors,
}: OrderFormProps) {
  return (
    <article
      className="order-card rounded-xl border border-slate-200 bg-white p-4 shadow-sm"
      style={{ animationDelay: `${index * 40}ms` }}
    >
      <div className="mb-3 flex items-center justify-between gap-2">
        <h3 className="text-sm font-semibold text-slate-800">
          Заказ #{order.id}
        </h3>
        <button
          type="button"
          onClick={() => onRemove(order.id)}
          className="rounded-lg p-2 text-slate-400 transition hover:bg-red-50 hover:text-red-600"
          aria-label={`Удалить заказ ${order.id}`}
        >
          <Trash2 className="h-4 w-4" />
        </button>
      </div>

      <div className="grid grid-cols-2 gap-3">
        <label className="col-span-2 flex flex-col gap-1 text-sm sm:col-span-1">
          <span className="font-medium text-slate-700">ID</span>
          <input
            type="number"
            min={1}
            value={order.id}
            onChange={(e) =>
              onChange({ ...order, id: parseInt(e.target.value, 10) || 1 })
            }
            className="rounded-lg border border-slate-300 px-3 py-2 outline-none transition focus:border-accent focus:ring-2 focus:ring-accent/20"
          />
        </label>

        <label className="flex flex-col gap-1 text-sm">
          <span className="font-medium text-slate-700">Широта</span>
          <input
            type="number"
            step="any"
            value={order.latitude}
            onChange={(e) =>
              onChange({
                ...order,
                latitude: parseFloat(e.target.value) || 0,
              })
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
            value={order.longitude}
            onChange={(e) =>
              onChange({
                ...order,
                longitude: parseFloat(e.target.value) || 0,
              })
            }
            className="rounded-lg border border-slate-300 px-3 py-2 outline-none transition focus:border-accent focus:ring-2 focus:ring-accent/20"
          />
          {errors?.longitude && (
            <span className="text-xs text-red-600">{errors.longitude}</span>
          )}
        </label>

        <label className="flex flex-col gap-1 text-sm">
          <span className="font-medium text-slate-700">
            Время обслуживания (с)
          </span>
          <input
            type="number"
            min={1}
            value={order.service_time}
            onChange={(e) =>
              onChange({
                ...order,
                service_time: parseFloat(e.target.value) || 0,
              })
            }
            className="rounded-lg border border-slate-300 px-3 py-2 outline-none transition focus:border-accent focus:ring-2 focus:ring-accent/20"
          />
          {errors?.service_time && (
            <span className="text-xs text-red-600">{errors.service_time}</span>
          )}
        </label>

        <label className="flex flex-col gap-1 text-sm">
          <span className="font-medium text-slate-700">Приоритет (1–10)</span>
          <input
            type="number"
            min={1}
            max={10}
            value={order.priority}
            onChange={(e) =>
              onChange({
                ...order,
                priority: parseInt(e.target.value, 10) || 1,
              })
            }
            className="rounded-lg border border-slate-300 px-3 py-2 outline-none transition focus:border-accent focus:ring-2 focus:ring-accent/20"
          />
          {errors?.priority && (
            <span className="text-xs text-red-600">{errors.priority}</span>
          )}
        </label>

        <label className="col-span-2 flex cursor-pointer items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={order.mandatory}
            onChange={(e) =>
              onChange({ ...order, mandatory: e.target.checked })
            }
            className="h-4 w-4 rounded border-slate-300 text-accent focus:ring-accent"
          />
          <span className="font-medium text-slate-700">Обязательный заказ</span>
        </label>
      </div>
    </article>
  );
}
