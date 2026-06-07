import { z } from 'zod';

export const depotSchema = z.object({
  id: z.number().int().min(0),
  latitude: z
    .number({ error: 'Укажите широту' })
    .min(-90, 'Широта от -90 до 90')
    .max(90, 'Широта от -90 до 90'),
  longitude: z
    .number({ error: 'Укажите долготу' })
    .min(-180, 'Долгота от -180 до 180')
    .max(180, 'Долгота от -180 до 180'),
});

export const orderSchema = z.object({
  id: z.number().int().min(1),
  latitude: z
    .number({ error: 'Укажите широту' })
    .min(-90, 'Широта от -90 до 90')
    .max(90, 'Широта от -90 до 90'),
  longitude: z
    .number({ error: 'Укажите долготу' })
    .min(-180, 'Долгота от -180 до 180')
    .max(180, 'Долгота от -180 до 180'),
  service_time: z
    .number({ error: 'Укажите время обслуживания' })
    .positive('Время обслуживания должно быть > 0'),
  priority: z
    .number({ error: 'Укажите приоритет' })
    .int()
    .min(1, 'Приоритет от 1 до 10')
    .max(10, 'Приоритет от 1 до 10'),
  mandatory: z.boolean(),
});

export const optimizeFormSchema = z.object({
  depot: depotSchema,
  orders: z
    .array(orderSchema)
    .min(1, 'Должен быть хотя бы один заказ'),
  time_limit: z
    .number({ error: 'Укажите лимит времени' })
    .positive('Лимит времени должен быть > 0'),
});

export type OptimizeFormValues = z.infer<typeof optimizeFormSchema>;
