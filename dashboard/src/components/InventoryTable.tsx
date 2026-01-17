'use client';
import { motion } from 'framer-motion';

interface InventoryItem {
  sku: string;
  store: string;
  stock: number;
  reorder: number;
  status: string;
  action: string;
}

export function InventoryTable({ data }: { data: InventoryItem[] }) {
  const getStatusBadge = (status: string) => {
    const styles: Record<string, string> = {
      CRITICAL: 'bg-red-500/10 text-red-500 border-red-500/20 ring-red-500/20',
      WARNING: 'bg-amber-500/10 text-amber-500 border-amber-500/20 ring-amber-500/20',
      HEALTHY: 'bg-emerald-500/10 text-emerald-500 border-emerald-500/20 ring-emerald-500/20',
    };
    return `px-2 py-1 rounded text-xs font-semibold border ${styles[status] || styles.HEALTHY}`;
  };

  return (
    <div className='glass-card p-6 overflow-hidden border border-slate-800/60'>
      <div className='flex items-center justify-between mb-6'>
        <h3 className='section-title !mb-0'>Inventory Intelligence</h3>
        <span className='px-3 py-1 rounded-full bg-surface border border-border text-xs text-text-muted'>
          {data.length} items tracking
        </span>
      </div>
      <div className='overflow-x-auto'>
        <table className='w-full'>
          <thead>
            <tr className='text-left text-xs uppercase tracking-wider text-text-muted border-b border-border/50'>
              <th className='pb-4 pl-4 font-medium'>SKU ID</th>
              <th className='pb-4 font-medium'>Store</th>
              <th className='pb-4 text-right font-medium'>Stock Level</th>
              <th className='pb-4 text-right font-medium'>Reorder Point</th>
              <th className='pb-4 font-medium pl-4'>Status</th>
              <th className='pb-4 font-medium text-right pr-4'>Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border/30">
            {data.map((item, idx) => (
              <motion.tr 
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: idx * 0.05 }}
                key={idx} 
                className='group hover:bg-white/5 transition-colors'
              >
                <td className='py-4 pl-4 font-mono text-xs text-text-primary group-hover:text-primary transition-colors'>{item.sku}</td>
                <td className='py-4 text-sm text-text-muted'>{item.store}</td>
                <td className='py-4 text-right font-medium text-text-primary'>{item.stock}</td>
                <td className='py-4 text-right text-text-muted'>{item.reorder}</td>
                <td className='py-4 pl-4'>
                  <span className={getStatusBadge(item.status)}>{item.status}</span>
                </td>
                <td className='py-4 text-sm font-medium text-right pr-4'>
                  <button className="text-primary hover:text-blue-400 underline decoration-primary/30 underline-offset-4 hover:decoration-primary transition-all">
                    {item.action}
                  </button>
                </td>
              </motion.tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
