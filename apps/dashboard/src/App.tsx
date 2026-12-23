import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { MarketDataProvider } from '@/contexts/MarketDataContext'
import { AuthProvider, useAuth } from '@/contexts/AuthContext'
import Dashboard from './pages/Dashboard'
import MarketOverview from './pages/MarketOverview'
import OpportunityRanking from './pages/OpportunityRanking'
import StockAnalysis from './pages/StockAnalysis'
import StrategyExplorer from './pages/StrategyExplorer'
import PortfolioManager from './pages/PortfolioManager'
import InvestmentSimulator from './pages/InvestmentSimulator'
import Alerts from './pages/Alerts'
import DataStatus from './pages/DataStatus'
import Login from './pages/Login'

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, isLoading } = useAuth()
  if (isLoading) {
    return null
  }
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />
  }
  return <>{children}</>
}

function App() {
  return (
    <AuthProvider>
      <MarketDataProvider>
        <BrowserRouter>
          <div className="min-h-screen bg-background text-foreground">
            <Routes>
              <Route path="/login" element={<Login />} />
              <Route
                path="/"
                element={
                  <ProtectedRoute>
                    <Dashboard />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/market-overview"
                element={
                  <ProtectedRoute>
                    <MarketOverview />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/opportunity-ranking"
                element={
                  <ProtectedRoute>
                    <OpportunityRanking />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/stock-analysis/:ticker"
                element={
                  <ProtectedRoute>
                    <StockAnalysis />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/strategy-explorer"
                element={
                  <ProtectedRoute>
                    <StrategyExplorer />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/portfolio-manager"
                element={
                  <ProtectedRoute>
                    <PortfolioManager />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/investment-simulator"
                element={
                  <ProtectedRoute>
                    <InvestmentSimulator />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/alerts"
                element={
                  <ProtectedRoute>
                    <Alerts />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/data-status"
                element={
                  <ProtectedRoute>
                    <DataStatus />
                  </ProtectedRoute>
                }
              />
            </Routes>
          </div>
        </BrowserRouter>
      </MarketDataProvider>
    </AuthProvider>
  )
}

export default App
