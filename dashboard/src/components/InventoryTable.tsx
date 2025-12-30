'use client';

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
      CRITICAL: 'badge-critical',
      WARNING: 'badge-warning',
      OK: 'badge-success',
    };
    return styles[status] || 'badge-success';
  };

  return (
    <div className='card'>
      <div className='flex items-center justify-between mb-4'>
        <h3 className='section-title mb-0'>Inventory Alerts</h3>
        <span className='text-sm text-gray-500'>{data.length} items</span>
      </div>
      <div className='overflow-x-auto'>
        <table className='w-full'>
          <thead>
            <tr className='text-left text-sm text-gray-500 border-b'>
              <th className='pb-3 font-medium'>SKU ID</th>
              <th className='pb-3 font-medium'>Store</th>
              <th className='pb-3 font-medium text-right'>Current Stock</th>
              <th className='pb-3 font-medium text-right'>Reorder Qty</th>
              <th className='pb-3 font-medium'>Status</th>
              <th className='pb-3 font-medium'>Action</th>
            </tr>
          </thead>
          <tbody>
            {data.map((item, idx) => (
              <tr key={idx} className='border-b last:border-0 hover:bg-gray-50'>
                <td className='py-3 font-mono text-sm'>{item.sku}</td>
                <td className='py-3 text-sm'>{item.store}</td>
                <td className='py-3 text-right font-medium'>{item.stock}</td>
                <td className='py-3 text-right'>{item.reorder}</td>
                <td className='py-3'>
                  <span className={getStatusBadge(item.status)}>{item.status}</span>
                </td>
                <td className='py-3 text-sm font-medium text-blue-600'>{item.action}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
