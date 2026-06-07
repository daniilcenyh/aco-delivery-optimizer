import {
  createContext,
  useContext,
  useEffect,
  useMemo,
  useReducer,
  type ReactNode,
} from 'react';

import { useLocalStorage } from '../hooks/useLocalStorage';
import type {
  Depot,
  OptimizeSuccessResponse,
  Order,
} from '../types/api';

export type TimeLimitUnit = 'seconds' | 'minutes';

export interface FormState {
  depot: Depot;
  orders: Order[];
  timeLimit: number;
  timeLimitUnit: TimeLimitUnit;
}

interface AppState {
  form: FormState;
  loading: boolean;
  error: string | null;
  result: OptimizeSuccessResponse | null;
}

type Action =
  | { type: 'SET_DEPOT'; payload: Depot }
  | { type: 'ADD_ORDER'; payload?: Partial<Order> }
  | { type: 'UPDATE_ORDER'; payload: Order }
  | { type: 'REMOVE_ORDER'; payload: number }
  | { type: 'SET_TIME_LIMIT'; payload: number }
  | { type: 'SET_TIME_LIMIT_UNIT'; payload: TimeLimitUnit }
  | { type: 'SET_LOADING'; payload: boolean }
  | { type: 'SET_ERROR'; payload: string | null }
  | { type: 'SET_RESULT'; payload: OptimizeSuccessResponse | null }
  | { type: 'RESET' }
  | { type: 'HYDRATE'; payload: FormState };

const DEFAULT_DEPOT: Depot = {
  id: 0,
  latitude: 55.751244,
  longitude: 37.618423,
};

const DEFAULT_ORDERS: Order[] = [
  {
    id: 1,
    latitude: 55.752244,
    longitude: 37.619423,
    service_time: 300,
    priority: 10,
    mandatory: true,
  },
  {
    id: 2,
    latitude: 55.753244,
    longitude: 37.620423,
    service_time: 200,
    priority: 5,
    mandatory: false,
  },
];

export const DEFAULT_FORM: FormState = {
  depot: DEFAULT_DEPOT,
  orders: DEFAULT_ORDERS,
  timeLimit: 3600,
  timeLimitUnit: 'seconds',
};

function nextOrderId(orders: Order[]): number {
  if (orders.length === 0) return 1;
  return Math.max(...orders.map((o) => o.id)) + 1;
}

function createReducer(initialForm: FormState) {
  const initialState: AppState = {
    form: initialForm,
    loading: false,
    error: null,
    result: null,
  };

  function reducer(state: AppState, action: Action): AppState {
    switch (action.type) {
      case 'SET_DEPOT':
        return { ...state, form: { ...state.form, depot: action.payload } };

      case 'ADD_ORDER': {
        const id = nextOrderId(state.form.orders);
        const order: Order = {
          id,
          latitude: state.form.depot.latitude + 0.001 * state.form.orders.length,
          longitude: state.form.depot.longitude + 0.001,
          service_time: 300,
          priority: 5,
          mandatory: false,
          ...action.payload,
        };
        return {
          ...state,
          form: { ...state.form, orders: [...state.form.orders, order] },
        };
      }

      case 'UPDATE_ORDER':
        return {
          ...state,
          form: {
            ...state.form,
            orders: state.form.orders.map((o) =>
              o.id === action.payload.id ? action.payload : o,
            ),
          },
        };

      case 'REMOVE_ORDER':
        return {
          ...state,
          form: {
            ...state.form,
            orders: state.form.orders.filter((o) => o.id !== action.payload),
          },
        };

      case 'SET_TIME_LIMIT':
        return {
          ...state,
          form: { ...state.form, timeLimit: action.payload },
        };

      case 'SET_TIME_LIMIT_UNIT':
        return {
          ...state,
          form: { ...state.form, timeLimitUnit: action.payload },
        };

      case 'SET_LOADING':
        return { ...state, loading: action.payload };

      case 'SET_ERROR':
        return { ...state, error: action.payload };

      case 'SET_RESULT':
        return { ...state, result: action.payload };

      case 'RESET':
        return {
          ...initialState,
          form: DEFAULT_FORM,
        };

      case 'HYDRATE':
        return { ...state, form: action.payload };

      default:
        return state;
    }
  }

  return { initialState, reducer };
}

interface AppContextValue {
  state: AppState;
  dispatch: React.Dispatch<Action>;
  timeLimitSeconds: number;
}

const AppContext = createContext<AppContextValue | null>(null);

export function AppProvider({ children }: { children: ReactNode }) {
  const [persistedForm, setPersistedForm] = useLocalStorage<FormState>(
    'route-optimizer-form',
    DEFAULT_FORM,
  );

  const { initialState, reducer } = useMemo(
    () => createReducer(persistedForm),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [],
  );

  const [state, dispatch] = useReducer(reducer, initialState);

  useEffect(() => {
    setPersistedForm(state.form);
  }, [state.form, setPersistedForm]);

  const timeLimitSeconds =
    state.form.timeLimitUnit === 'minutes'
      ? state.form.timeLimit * 60
      : state.form.timeLimit;

  const value = useMemo(
    () => ({ state, dispatch, timeLimitSeconds }),
    [state, timeLimitSeconds],
  );

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}

export function useAppContext(): AppContextValue {
  const ctx = useContext(AppContext);
  if (!ctx) {
    throw new Error('useAppContext must be used within AppProvider');
  }
  return ctx;
}
