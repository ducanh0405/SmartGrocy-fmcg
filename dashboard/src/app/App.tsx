import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { Layout } from './components/Layout';
import { ThemeProvider } from '@/context/ThemeContext';
import { DashboardProvider } from '@/context/DashboardContext';
import { CustomerGrowth } from './components/CustomerGrowth';
import { InventoryCenter } from './components/InventoryCenter';
import { ExecutiveDashboard } from './components/ExecutiveDashboard';
import { DynamicPricing } from './components/DynamicPricing';
import { MerchandisingLab } from './components/MerchandisingLab';
import { AICopilot } from './components/AICopilot';

function App() {
  return (
    <ThemeProvider defaultTheme="system" storageKey="datastorm-theme">
      <DashboardProvider>
        <Router>
          <Routes>
            <Route path="/" element={<Layout />}>
              <Route index element={<ExecutiveDashboard />} />
              <Route path="inventory" element={<InventoryCenter />} />
              <Route path="customers" element={<CustomerGrowth />} />
              <Route path="copilot" element={<AICopilot />} />
              <Route path="pricing" element={<DynamicPricing />} />
              <Route path="merchandising" element={<MerchandisingLab />} />
            </Route>
          </Routes>
        </Router>
      </DashboardProvider>
    </ThemeProvider>
  );
}

export default App;