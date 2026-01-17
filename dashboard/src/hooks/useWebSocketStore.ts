
import { useEffect, useRef, useCallback } from 'react';
import { natsClient } from '../lib/nats';
import { datastorm } from '../proto/dashboard';

// Hard Constraints: 
// 1. NO useState provided from this hook (prevents re-renders).
// 2. Returns a getter function that components can poll inside RAF.

export type LiveDataStore = {
  marketTicks: datastorm.dashboard.MarketTick[];
  systemHealth: datastorm.dashboard.SystemHealth | null;
  forecasts: datastorm.dashboard.ForecastUpdate[];
};

export const useWebSocketStore = () => {
  // The "Air-Gapped" Store - React doesn't know this exists.
  const store = useRef<LiveDataStore>({
    marketTicks: [],
    systemHealth: null,
    forecasts: []
  });

  // Initialize NATS Subscription
  useEffect(() => {
    let cleanup: (() => void) | undefined;

    const init = async () => {
      console.log('🚀 Initializing RAF Store...');
      
      cleanup = await natsClient.subscribeToUpdates((event) => {
        // --- HIGH FREQUENCY UPDATE LOGIC ---
        // This runs OUTSIDE React Render Cycle.
        
        if (event.marketTick) {
          store.current.marketTicks.push(event.marketTick);
          // Keep buffer size manageable (e.g., 50 last ticks for sparklines)
          if (store.current.marketTicks.length > 50) {
            store.current.marketTicks.shift();
          }
        }
        
        if (event.systemHealth) {
          store.current.systemHealth = event.systemHealth;
        }

        if (event.forecastUpdate) {
            store.current.forecasts.unshift(event.forecastUpdate); // Newest first
            if (store.current.forecasts.length > 10) {
                store.current.forecasts.pop();
            }
        }
      });
    };

    init();

    return () => {
      if (cleanup) cleanup();
    };
  }, []);

  // The Getter Pattern
  // Components call this inside their own requestAnimationFrame loop.
  const getData = useCallback(() => {
    return store.current;
  }, []);

  return getData;
};
