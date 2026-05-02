import type { DashboardSummary, Summary } from '../types'
import styles from './DashboardView.module.css'

interface Props {
  dashboard: DashboardSummary
  summary: Summary
  onRefresh: () => void
}

export default function DashboardView({ dashboard, summary, onRefresh }: Props) {
  return (
    <div className={styles.view}>
      <div className={styles.header}>
        <h1>Dashboard</h1>
        <button className={styles.refreshBtn} onClick={onRefresh}>Refresh Prices</button>
      </div>

      <div className={styles.stats}>
        <div className={styles.statCard}>
          <div className={styles.statValue}>{summary.total_cars}</div>
          <div className={styles.statLabel}>Cars Seen</div>
        </div>
        {summary.avg_margin_pct !== null && (
          <div className={styles.statCard}>
            <div className={styles.statValue}>{summary.avg_margin_pct.toFixed(1)}%</div>
            <div className={styles.statLabel}>Avg Margin</div>
          </div>
        )}
      </div>

      {dashboard.alerts.length > 0 && (
        <section className={styles.section}>
          <h2>Alerts</h2>
          {dashboard.alerts.map((a, i) => (
            <div key={i} className={`${styles.alert} ${styles[a.severity]}`}>{a.message}</div>
          ))}
        </section>
      )}

      <section className={styles.section}>
        <h2>Recent Arrivals</h2>
        {dashboard.recent.length === 0
          ? <p className={styles.empty}>No cars seen yet.</p>
          : dashboard.recent.map(car => (
            <div key={car.id} className={styles.carRow}>
              {car.fresh && <span className={styles.freshBadge}>Fresh</span>}
              <span>{car.title}</span>
            </div>
          ))}
      </section>

      {dashboard.upcoming.length > 0 && (
        <section className={styles.section}>
          <h2>Top Parts by Margin</h2>
          {dashboard.upcoming.map(p => (
            <div key={p.id} className={styles.partRow}>
              <span>{p.name}</span>
              <span>{p.margin_cash !== null
                ? `£${p.margin_cash.toFixed(2)} / ${p.margin_pct?.toFixed(1)}%`
                : '—'}</span>
            </div>
          ))}
        </section>
      )}
    </div>
  )
}
