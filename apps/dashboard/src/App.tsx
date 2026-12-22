import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { MarketDataProvider } from '@/contexts/MarketDataContext'
import Dashboard from './pages/Dashboard'
import MarketOverview from './pages/MarketOverview'
import OpportunityRanking from './pages/OpportunityRanking'
import StockAnalysis from './pages/StockAnalysis'
import StrategyExplorer from './pages/StrategyExplorer'
import PortfolioManager from './pages/PortfolioManager'
import InvestmentSimulator from './pages/InvestmentSimulator'
import Alerts from './pages/Alerts'
import DataStatus from './pages/DataStatus'

function App() {
  return (
    <MarketDataProvider>
      <BrowserRouter>
        <div className="min-h-screen bg-background text-foreground">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/market-overview" element={<MarketOverview />} />
            <Route path="/opportunity-ranking" element={<OpportunityRanking />} />
            <Route path="/stock-analysis/:ticker" element={<StockAnalysis />} />
            <Route path="/strategy-explorer" element={<StrategyExplorer />} />
            <Route path="/portfolio-manager" element={<PortfolioManager />} />
            <Route path="/investment-simulator" element={<InvestmentSimulator />} />
            <Route path="/alerts" element={<Alerts />} />
            <Route path="/data-status" element={<DataStatus />} />
          </Routes>
        </div>
      </BrowserRouter>
    </MarketDataProvider>
  )
}

export default App
