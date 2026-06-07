import { Plus } from 'lucide-react';

import type { Order } from '../types/api';
import { OrderForm } from './OrderForm';

interface OrderListProps {
  orders: Order[];
  onAdd: () => void;
  onChange: (order: Order) => void;
  onRemove: (id: number) => void;
  orderErrors?: Array<Partial<Record<keyof Order, string>> | undefined>;
  listError?: string;
}

export function OrderList({
  orders,
  onAdd,
  onChange,
  onRemove,
  orderErrors,
  listError,
}: OrderListProps) {
  return (
    <section className="space-y-3">
      <div className="flex items-center justify-between gap-2">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
          Заказы ({orders.length})
        </h2>
        <button
          type="button"
          onClick={onAdd}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-sm font-medium text-accent shadow-sm transition hover:bg-accent/5"
        >
          <Plus className="h-4 w-4" />
          Добавить заказ
        </button>
      </div>

      {listError && (
        <p className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">
          {listError}
        </p>
      )}

      <div className="space-y-3">
        {orders.map((order, index) => (
          <OrderForm
            key={`${order.id}-${index}`}
            order={order}
            index={index}
            onChange={onChange}
            onRemove={onRemove}
            errors={orderErrors?.[index]}
          />
        ))}
      </div>
    </section>
  );
}
