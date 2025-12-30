import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'DataStorm BI Dashboard',
  description: 'FMCG Sales Analytics & Forecasting Platform',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang='en'>
      <body>
        <div className='min-h-screen bg-gray-50'>
          {/* Header */}
          <header className='bg-gradient-to-r from-blue-600 to-blue-800 text-white shadow-lg'>
            <div className='max-w-7xl mx-auto px-4 py-4 flex items-center justify-between'>
              <div className='flex items-center gap-3'>
                <div className='w-10 h-10 bg-white/20 rounded-lg flex items-center justify-center'>
                  <span className='text-2xl'></span>
                </div>
                <div>
                  <h1 className='text-xl font-bold'>DataStorm</h1>
                  <p className='text-xs text-blue-200'>BI Dashboard</p>
                </div>
              </div>
              <nav className='flex gap-5 text-sm font-medium'>
                <a href='/' className='hover:text-blue-200 transition'>Dashboard</a>
                <a href='/forecasts' className='hover:text-blue-200 transition'>Forecasts</a>
                <a href='/inventory' className='hover:text-blue-200 transition'>Inventory</a>
                <a href='/pricing' className='hover:text-blue-200 transition'>Pricing</a>
                <a href='/market-basket' className='hover:text-blue-200 transition'>Basket</a>
                <a href='/analytics' className='hover:text-blue-200 transition'>Analytics</a>
                <a href='/stores' className='hover:text-blue-200 transition'>Stores</a>
              </nav>
            </div>
          </header>
          <main className='max-w-7xl mx-auto px-4 py-6'>{children}</main>
        </div>
      </body>
    </html>
  );
}