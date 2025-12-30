'use client';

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
      label: 'Total Revenue', 
      value: formatCurrency(data.totalRevenue), 
      icon: '',
      color: 'text-blue-600',
      bg: 'bg-blue-50'
    },
    { 
      label: 'Active Alerts', 
      value: data.activeAlerts.toString(), 
      icon: '',
      color: 'text-red-600',
      bg: 'bg-red-50'
    },
    { 
      label: 'Growth Rate', 
      value: '+' + data.growthRate + '%', 
      icon: '',
      color: 'text-green-600',
      bg: 'bg-green-50'
    },
    { 
      label: 'Forecast Accuracy', 
      value: data.accuracy + '%', 
      icon: '',
      color: 'text-purple-600',
      bg: 'bg-purple-50'
    },
  ];

  return (
    <div className='grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4'>
      {kpis.map((kpi, idx) => (
        <div key={idx} className='card flex items-start gap-4'>
          <div className={'w-12 h-12 rounded-lg flex items-center justify-center text-2xl ' + kpi.bg}>
            {kpi.icon}
          </div>
          <div>
            <div className={'text-3xl font-bold ' + kpi.color}>{kpi.value}</div>
            <div className='text-sm text-gray-500'>{kpi.label}</div>
          </div>
        </div>
      ))}
    </div>
  );
}
