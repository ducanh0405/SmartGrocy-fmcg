'use client';
import { motion } from 'framer-motion';

interface KPIData {
  totalRevenue: number;
  activeAlerts: number;
  growthRate: number;
  accuracy: number;
}

export function KPICards({ data }: { data: KPIData }) {
  const formatCurrency = (value: number) => {
    if (value >= 1000000000) return '$' + (value / 1000000000).toFixed(1) + 'B';
    if (value >= 1000000) return '$' + (value / 1000000).toFixed(0) + 'M';
    return '$' + value.toLocaleString();
  };

  const kpis = [
    { 
      label: 'TOTAL REVENUE', 
      value: formatCurrency(data.totalRevenue), 
      icon: '💰',
      gradient: 'from-blue-500/20 to-cyan-500/20',
      text: 'text-blue-400'
    },
    { 
      label: 'ACTIVE ALERTS', 
      value: data.activeAlerts.toString(), 
      icon: '⚠️',
      gradient: 'from-amber-500/20 to-orange-500/20',
      text: 'text-amber-400'
    },
    { 
      label: 'GROWTH RATE', 
      value: '+' + data.growthRate + '%', 
      icon: '📈',
      gradient: 'from-emerald-500/20 to-green-500/20',
      text: 'text-emerald-400'
    },
    { 
      label: 'FORECAST ACCURACY', 
      value: data.accuracy + '%', 
      icon: '🎯',
      gradient: 'from-purple-500/20 to-pink-500/20',
      text: 'text-purple-400'
    },
  ];

  return (
    <div className='grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6'>
      {kpis.map((kpi, idx) => (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.3, delay: idx * 0.1 }}
          key={idx}
          className="glass-card p-6 relative overflow-hidden group border border-slate-800/60"
        >
          {/* Hover Glow Background */}
          <div className={`absolute inset-0 bg-gradient-to-br ${kpi.gradient} opacity-0 group-hover:opacity-100 transition-opacity duration-500`} />
          
          <div className="relative z-10">
            <div className="flex justify-between items-start mb-4">
              <span className={`text-xs font-bold tracking-widest text-text-muted`}>{kpi.label}</span>
              <span className="text-2xl opacity-80 group-hover:scale-110 transition-transform duration-300">{kpi.icon}</span>
            </div>
            <div className={`text-3xl font-bold tracking-tight ${kpi.text} drop-shadow-sm`}>
              {kpi.value}
            </div>
          </div>
        </motion.div>
      ))}
    </div>
  );
}
