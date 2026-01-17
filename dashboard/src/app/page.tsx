'use client';

import React, { useEffect, useState, useRef } from 'react';
import { useWebSocketStore } from '@/hooks/useWebSocketStore';
import { GlassPanel } from '@/components/ui/glass-panel';

export default function Home() {
  const getData = useWebSocketStore();
  
  // Local state for rendering (Bridge from RAF to React)
  // In a real app, we'd use Canvas/DeckGL which doesn't need this state.
  // For this debug view, we force a re-render every 100ms to show numbers.
  const [ticks, setTicks] = useState<any[]>([]);
  const [health, setHealth] = useState<any>(null);

  useEffect(() => {
    const interval = setInterval(() => {
      const data = getData();
      setTicks([...data.marketTicks].reverse().slice(0, 10)); // Show last 10
      setHealth(data.systemHealth);
    }, 100); // 10 FPS UI update

    return () => clearInterval(interval);
  }, [getData]);

  return (
    <main className="flex min-h-screen flex-col items-center justify-between p-24 relative overflow-hidden">
      {/* Background Glow */}
      <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[800px] h-[400px] bg-neon-purple opacity-20 blur-[120px] rounded-full pointer-events-none" />

      <div className="z-10 w-full max-w-5xl items-center justify-between font-mono text-sm lg:flex">
        <p className="fixed left-0 top-0 flex w-full justify-center border-b border-glass-border bg-glass-subtle pb-6 pt-8 backdrop-blur-2xl lg:static lg:w-auto lg:rounded-xl lg:border lg:p-4">
          DataStorm Engine v2.0
          <span className="ml-2 text-neon-green">● Connected</span>
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-8 w-full max-w-5xl z-10 mt-10">
        
        {/* System Health Panel */}
        <GlassPanel variant="scanner" className="h-64 flex flex-col justify-center items-center relative">
          <h2 className="text-xl font-bold mb-4 text-neon-cyan text-glow">System Core</h2>
          {health ? (
             <div className="space-y-2 text-center">
               <div className="text-4xl font-mono">{health.cpuUsage?.toFixed(1)}% <span className="text-sm text-gray-400">CPU</span></div>
               <div className="text-2xl font-mono text-neon-pink">{health.ramUsage?.toFixed(1)}% <span className="text-sm text-gray-400">RAM</span></div>
               <div className="text-xs text-gray-500 mt-2">ID: {health.serviceId}</div>
             </div>
          ) : (
            <div className="animate-pulse text-gray-500">Waiting for Telemetry...</div>
          )}
        </GlassPanel>

        {/* Live Ticker Panel */}
        <GlassPanel className="h-64 overflow-hidden relative">
           <h2 className="text-xl font-bold mb-4 text-neon-purple text-glow">Market Feed (Live)</h2>
           <div className="space-y-2 font-mono text-xs">
             <div className="grid grid-cols-3 text-gray-500 border-b border-gray-800 pb-1">
               <span>SYMBOL</span>
               <span>PRICE</span>
               <span>VOL</span>
             </div>
             {ticks.map((t, i) => (
               <div key={i} className="grid grid-cols-3 hover:bg-white/5 transition-colors">
                 <span className="text-neon-cyan">{t.symbol}</span>
                 <span>${t.price?.toFixed(2)}</span>
                 <span className="text-gray-400">{t.volume?.toFixed(0)}</span>
               </div>
             ))}
             {ticks.length === 0 && <div className="text-gray-500 mt-4">Connecting to NATS Stream...</div>}
           </div>
        </GlassPanel>

      </div>
    </main>
  );
}
