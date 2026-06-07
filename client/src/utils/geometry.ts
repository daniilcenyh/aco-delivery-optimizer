/** Approximate travel time matrix from coordinates (fallback if backend needs it). */

const EARTH_RADIUS_KM = 6371;

export function haversineKm(
  lat1: number,
  lon1: number,
  lat2: number,
  lon2: number,
): number {
  const toRad = (deg: number) => (deg * Math.PI) / 180;
  const dLat = toRad(lat2 - lat1);
  const dLon = toRad(lon2 - lon1);
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLon / 2) ** 2;
  return 2 * EARTH_RADIUS_KM * Math.asin(Math.sqrt(a));
}

/** Build symmetric travel time matrix (seconds) from depot + orders. */
export function computeEuclideanMatrix(
  depot: { latitude: number; longitude: number },
  orders: Array<{ latitude: number; longitude: number }>,
  speedKmh = 10,
): number[][] {
  const points = [depot, ...orders];
  const speedMs = (speedKmh * 1000) / 3600;
  const n = points.length;
  const matrix: number[][] = Array.from({ length: n }, () => Array(n).fill(0));

  for (let i = 0; i < n; i++) {
    for (let j = i + 1; j < n; j++) {
      const distKm = haversineKm(
        points[i].latitude,
        points[i].longitude,
        points[j].latitude,
        points[j].longitude,
      );
      const timeSec = (distKm * 1000) / speedMs;
      matrix[i][j] = timeSec;
      matrix[j][i] = timeSec;
    }
  }

  return matrix;
}

export interface LatLng {
  lat: number;
  lng: number;
}

export interface RouteSegment {
  midpoint: LatLng;
  distanceKm: number;
}

/** Straight-line segment lengths between consecutive route points. */
export function computeRouteSegments(points: LatLng[]): RouteSegment[] {
  const segments: RouteSegment[] = [];

  for (let i = 0; i < points.length - 1; i++) {
    const from = points[i];
    const to = points[i + 1];
    const distanceKm = haversineKm(from.lat, from.lng, to.lat, to.lng);

    segments.push({
      midpoint: {
        lat: (from.lat + to.lat) / 2,
        lng: (from.lng + to.lng) / 2,
      },
      distanceKm,
    });
  }

  return segments;
}

export function formatSegmentDistance(km: number): string {
  if (km < 0.05) {
    return '< 50 м';
  }
  if (km < 1) {
    return `${Math.round(km * 1000)} м`;
  }
  if (km < 10) {
    return `${km.toFixed(1)} км`;
  }
  return `${Math.round(km)} км`;
}
