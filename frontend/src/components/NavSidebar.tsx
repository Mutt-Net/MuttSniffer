import type { View } from '../types'
import styles from './NavSidebar.module.css'

interface Props {
  activeView: View
  onNavigate: (view: View) => void
}

const NAV_ITEMS: { view: Exclude<View, 'car-detail'>; label: string }[] = [
  { view: 'dashboard', label: 'Dashboard' },
  { view: 'cars', label: 'Cars' },
  { view: 'parts', label: 'Parts' },
]

export default function NavSidebar({ activeView, onNavigate }: Props) {
  return (
    <nav className={styles.sidebar}>
      <div className={styles.logo}>MuttSniffer</div>
      {NAV_ITEMS.map(({ view, label }) => (
        <button
          key={view}
          className={`${styles.navItem} ${
            activeView === view || (activeView === 'car-detail' && view === 'cars')
              ? styles.active
              : ''
          }`}
          onClick={() => onNavigate(view)}
        >
          {label}
        </button>
      ))}
    </nav>
  )
}
