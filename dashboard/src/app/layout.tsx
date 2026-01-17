import { Inter } from 'next/font/google';
import './globals.css';
import { StoreProvider } from '@/components/StoreContext';
import Link from 'next/link';
import ChatWidget from '@/components/ChatWidget';

const inter = Inter({ subsets: ['latin'] });

export const metadata = {
  title: 'Smart Grocy',
  description: 'AI-Powered FMCG Analytics',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <body className={`${inter.className} bg-background min-h-screen text-text-primary`}>
        <StoreProvider>
          {/* Top Navigation - Glassmorphism */}
          <nav className="glass-panel border-b border-border/50 fixed w-full z-30 top-0 backdrop-blur-xl bg-surface/80">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
              <div className="flex justify-between h-16">
                <div className="flex">
                  <div className="flex-shrink-0 flex items-center">
                    <span className="text-xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-blue-400 to-emerald-400 animate-pulse">
                      🪐 Smart Grocy
                    </span>
                  </div>
                  <div className="hidden sm:ml-6 sm:flex sm:space-x-8">
                    {['Overview', 'Forecasts', 'Inventory', 'Pricing', 'Stores'].map((item) => {
                      const href = item === 'Overview' ? '/' : `/${item.toLowerCase()}`;
                      return (
                        <Link 
                          key={item}
                          href={href} 
                          className="border-transparent text-text-muted hover:text-primary hover:border-primary inline-flex items-center px-1 pt-1 border-b-2 text-sm font-medium transition-colors duration-200"
                        >
                          {item}
                        </Link>
                      );
                    })}
                  </div>
                </div>
                <div className="flex items-center">
                  <div className="flex-shrink-0">
                    <span className="relative inline-flex items-center px-4 py-1.5 border border-primary/20 text-xs font-medium rounded-full text-primary bg-primary/10 shadow-[0_0_15px_rgba(59,130,246,0.3)] hover:shadow-[0_0_20px_rgba(59,130,246,0.5)] transition-all">
                      <span className="w-2 h-2 rounded-full bg-emerald-500 mr-2 animate-ping" />
                      Pipeline Active
                    </span>
                  </div>
                </div>
              </div>
            </div>
          </nav>

          {/* Main Content */}
          <main className="pt-24 pb-8 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            {children}
          </main>

          {/* AI Chat Widget */}
          <ChatWidget />
        </StoreProvider>
      </body>
    </html>
  );
}