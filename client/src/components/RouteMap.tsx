import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  Map as YandexMap,
  Placemark,
  Polyline,
  YMaps,
} from '@pbe/react-yandex-maps';
import type ymaps from 'yandex-maps';

import type { Depot, Order } from '../types/api';
import {
  computeRouteSegments,
  formatSegmentDistance,
} from '../utils/geometry';

interface RouteMapProps {
  depot: Depot;
  orders: Order[];
  sequence: number[];
}

interface LatLng {
  lat: number;
  lng: number;
}

type YandexMapType = 'yandex#map' | 'yandex#satellite' | 'yandex#hybrid';

const MAP_TYPES: Record<YandexMapType, { label: string }> = {
  'yandex#map': { label: 'Схема' },
  'yandex#satellite': { label: 'Спутник' },
  'yandex#hybrid': { label: 'Гибрид' },
};

const MARKER_COLORS = {
  depot: '#16a34a',
  mandatory: '#dc2626',
  optional: '#2563eb',
} as const;

const YANDEX_API_KEY = import.meta.env.VITE_YANDEX_MAPS_API_KEY;

function resolveCoordinates(
  id: number,
  depot: Depot,
  orderMap: Map<number, Order>,
): LatLng | null {
  if (id === 0) {
    return { lat: depot.latitude, lng: depot.longitude };
  }
  const order = orderMap.get(id);
  if (!order) return null;
  return { lat: order.latitude, lng: order.longitude };
}

function fitMapToPoints(map: ymaps.Map, points: LatLng[], api: typeof ymaps) {
  if (points.length === 0) return;

  const bounds = api.util.bounds.fromPoints(
    points.map((p) => [p.lat, p.lng]),
  );

  map.setBounds(bounds, {
    checkZoomRange: true,
    zoomMargin: [48, 48, 48, 48],
    duration: 200,
  });
}

function MapKeyPlaceholder() {
  return (
    <div className="flex h-full min-h-[320px] flex-col items-center justify-center gap-3 rounded-xl border border-dashed border-slate-300 bg-slate-50 px-6 text-center">
      <p className="text-sm font-medium text-slate-700">
        Для карты с очертаниями зданий нужен API-ключ Яндекс.Карт
      </p>
      <p className="max-w-md text-xs text-slate-500">
        Получите ключ в{' '}
        <a
          href="https://developer.tech.yandex.ru/services/"
          className="text-blue-600 underline"
          target="_blank"
          rel="noreferrer"
        >
          кабинете разработчика
        </a>
        , затем добавьте в файл{' '}
        <code className="rounded bg-slate-200 px-1 py-0.5">client/.env</code>:
      </p>
      <code className="rounded-lg bg-slate-200 px-3 py-2 text-xs text-slate-800">
        VITE_YANDEX_MAPS_API_KEY=ваш_ключ
      </code>
      <p className="text-xs text-slate-500">
        После сохранения перезапустите{' '}
        <code className="rounded bg-slate-200 px-1">npm run dev</code>
      </p>
    </div>
  );
}

export function RouteMap({ depot, orders, sequence }: RouteMapProps) {
  const mapInstanceRef = useRef<ymaps.Map | undefined>(undefined);
  const [mapType, setMapType] = useState<YandexMapType>('yandex#map');

  const orderMap = useMemo(
    () => new Map(orders.map((o) => [o.id, o])),
    [orders],
  );

  const { routePoints, warnings } = useMemo(() => {
    const missing: string[] = [];
    const points: LatLng[] = [];

    for (const id of sequence) {
      const coords = resolveCoordinates(id, depot, orderMap);
      if (!coords) {
        missing.push(String(id));
        continue;
      }
      points.push(coords);
    }

    return { routePoints: points, warnings: missing };
  }, [depot, orderMap, sequence]);

  const fitPoints = useMemo(() => {
    const points: LatLng[] = [{ lat: depot.latitude, lng: depot.longitude }];
    for (const order of orders) {
      points.push({ lat: order.latitude, lng: order.longitude });
    }
    return points.length > 0 ? points : routePoints;
  }, [depot, orders, routePoints]);

  const visitOrder = useMemo(() => {
    const map = new Map<number, number>();
    sequence.forEach((id, index) => {
      if (!map.has(id)) {
        map.set(id, index + 1);
      }
    });
    return map;
  }, [sequence]);

  const routeGeometry = useMemo(
    () => routePoints.map((p) => [p.lat, p.lng] as [number, number]),
    [routePoints],
  );

  const routeSegments = useMemo(
    () => computeRouteSegments(routePoints),
    [routePoints],
  );

  const totalDistanceKm = useMemo(
    () => routeSegments.reduce((sum, s) => sum + s.distanceKm, 0),
    [routeSegments],
  );

  const defaultMapState = useMemo(
    () => ({
      center: [depot.latitude || 55.75, depot.longitude || 37.62] as [
        number,
        number,
      ],
      zoom: 13,
      type: 'yandex#map' as YandexMapType,
    }),
    [depot.latitude, depot.longitude],
  );

  const handleMapRef = useCallback(
    (instance: ymaps.Map | null) => {
      if (!instance) return;
      mapInstanceRef.current = instance;

      const api = window.ymaps;
      if (!api) return;

      api.ready(() => fitMapToPoints(instance, fitPoints, api));
    },
    [fitPoints],
  );

  useEffect(() => {
    const map = mapInstanceRef.current;
    const api = window.ymaps;
    if (!map || !api) return;

    api.ready(() => fitMapToPoints(map, fitPoints, api));
  }, [fitPoints, mapType]);

  useEffect(() => {
    mapInstanceRef.current?.setType(mapType);
  }, [mapType]);

  if (!YANDEX_API_KEY) {
    return (
      <div className="route-map relative h-full min-h-[320px] w-full">
        <MapKeyPlaceholder />
      </div>
    );
  }

  return (
    <div className="route-map relative h-full min-h-[320px] w-full overflow-hidden rounded-xl border border-slate-200 shadow-sm">
      {warnings.length > 0 && (
        <div className="absolute left-3 right-3 top-3 z-10 rounded-lg bg-amber-50 px-3 py-2 text-xs text-amber-800 shadow">
          Не найдены координаты для точек: {warnings.join(', ')}
        </div>
      )}

      {routeSegments.length > 0 && (
        <div className="absolute bottom-3 left-3 z-10 rounded-lg border border-slate-200 bg-white/95 px-3 py-1.5 text-xs font-medium text-slate-700 shadow-sm backdrop-blur-sm">
          Σ {formatSegmentDistance(totalDistanceKm)}
        </div>
      )}

      <div className="absolute right-3 top-14 z-10 flex flex-col gap-1 rounded-lg border border-slate-200 bg-white/95 p-1 shadow-sm backdrop-blur-sm">
        {(Object.keys(MAP_TYPES) as YandexMapType[]).map((type) => (
          <button
            key={type}
            type="button"
            onClick={() => setMapType(type)}
            className={`rounded-md px-2.5 py-1 text-xs font-medium transition-colors ${
              mapType === type
                ? 'bg-blue-600 text-white'
                : 'text-slate-600 hover:bg-slate-100'
            }`}
          >
            {MAP_TYPES[type].label}
          </button>
        ))}
      </div>

      <YMaps
        query={{
          apikey: YANDEX_API_KEY,
          lang: 'ru_RU',
        }}
      >
        <YandexMap
          defaultState={defaultMapState}
          width="100%"
          height="100%"
          instanceRef={handleMapRef}
          options={{
            suppressMapOpenBlock: true,
            yandexMapDisablePoiInteractivity: true,
          }}
        >
          {routeGeometry.length > 1 && (
            <>
              <Polyline
                geometry={routeGeometry}
                options={{
                  strokeColor: '#ffffff',
                  strokeWidth: 8,
                  strokeOpacity: 0.95,
                }}
              />
              <Polyline
                geometry={routeGeometry}
                options={{
                  strokeColor: '#2563eb',
                  strokeWidth: 5,
                  strokeOpacity: 0.92,
                }}
              />
            </>
          )}

          {routeSegments.map((segment, index) =>
            segment.distanceKm >= 0.05 ? (
              <Placemark
                key={`segment-${index}`}
                geometry={[segment.midpoint.lat, segment.midpoint.lng]}
                properties={{
                  iconContent: formatSegmentDistance(segment.distanceKm),
                }}
                options={{
                  preset: 'islands#darkBlueStretchyIcon',
                  zIndex: 500,
                }}
              />
            ) : null,
          )}

          <Placemark
            geometry={[depot.latitude, depot.longitude]}
            properties={{ iconContent: 'D' }}
            options={{
              preset: 'islands#circleIcon',
              iconColor: MARKER_COLORS.depot,
            }}
          />

          {orders.map((order) => {
            const color = order.mandatory
              ? MARKER_COLORS.mandatory
              : MARKER_COLORS.optional;
            const label = String(visitOrder.get(order.id) ?? '•');

            return (
              <Placemark
                key={order.id}
                geometry={[order.latitude, order.longitude]}
                properties={{ iconContent: label }}
                options={{
                  preset: 'islands#circleIcon',
                  iconColor: color,
                }}
              />
            );
          })}
        </YandexMap>
      </YMaps>
    </div>
  );
}
