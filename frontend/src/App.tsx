import { useState, useEffect } from 'react'
import type { View, Car, CarDetail, DashboardPick, DashboardSummary, PartWithMargin, Summary } from './types'
import { api } from './api'
import NavSidebar from './components/NavSidebar'
import DashboardView from './views/DashboardView'
import CarsView from './views/CarsView'
import CarDetailView from './views/CarDetailView'
import PartsView from './views/PartsView'
import './styles/theme.css'
import styles from './App.module.css'

export default function App() {
  const [view, setView] = useState<View>('dashboard')
  const [cars, setCars] = useState<Car[]>([])
  const [parts, setParts] = useState<PartWithMargin[]>([])
  const [dashboard, setDashboard] = useState<DashboardSummary | null>(null)
  const [picks, setPicks] = useState<DashboardPick[]>([])
  const [summary, setSummary] = useState<Summary | null>(null)
  const [selectedCar, setSelectedCar] = useState<CarDetail | null>(null)

  useEffect(() => {
    Promise.all([api.dashboardSummary(), api.picks(), api.summary(), api.cars(), api.parts()])
      .then(([dash, pk, sum, c, p]) => {
        setDashboard(dash)
        setPicks(pk)
        setSummary(sum)
        setCars(c)
        setParts(p)
      })
      .catch(console.error)
  }, [])

  const handleSelectCar = async (id: number) => {
    try {
      const detail = await api.carDetail(id)
      setSelectedCar(detail)
      setView('car-detail')
    } catch (e) {
      console.error(e)
    }
  }

  const handleRefreshPart = async (partId: number) => {
    try {
      const updated = await api.refreshPart(partId)
      setParts(prev => prev.map(p => p.id === partId ? { ...p, ...updated } : p))
      if (selectedCar) {
        setSelectedCar(prev => prev
          ? { ...prev, parts: prev.parts.map(p => p.id === partId ? { ...p, ...updated } : p) }
          : prev
        )
      }
    } catch (e) {
      console.error(e)
    }
  }

  const handleRefreshAllPrices = async () => {
    try {
      await fetch('/api/internal/scrape-ebay', { method: 'POST' })
      const [p, sum] = await Promise.all([api.parts(), api.summary()])
      setParts(p)
      setSummary(sum)
    } catch (e) {
      console.error(e)
    }
  }

  const navigate = (v: View) => {
    if (v !== 'car-detail') setSelectedCar(null)
    setView(v)
  }

  return (
    <div className={styles.app}>
      <NavSidebar activeView={view} onNavigate={navigate} />
      <main className={styles.main}>
        {view === 'dashboard' && dashboard && summary && (
          <DashboardView dashboard={dashboard} picks={picks} cars={cars} summary={summary} onRefresh={handleRefreshAllPrices} />
        )}
        {view === 'cars' && (
          <CarsView cars={cars} onSelectCar={handleSelectCar} />
        )}
        {view === 'car-detail' && selectedCar && (
          <CarDetailView car={selectedCar} onRefreshPart={handleRefreshPart} onBack={() => setView('cars')} />
        )}
        {view === 'parts' && (
          <PartsView parts={parts} onRefreshPart={handleRefreshPart} />
        )}
      </main>
    </div>
  )
}
