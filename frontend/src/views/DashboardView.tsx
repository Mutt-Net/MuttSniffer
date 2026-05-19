import type { Car, DashboardPick, DashboardSummary, Summary } from '../types'
import { marginColour } from '../margin'
import styles from './DashboardView.module.css'

interface Props {
  dashboard: DashboardSummary
  picks: DashboardPick[]
  cars: Car[]
  summary: Summary
  onRefresh: () => void
}

export default function DashboardView({ dashboard, picks, cars, summary, onRefresh }: Props) {
  const recent = cars.slice(0, 5)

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
        <div className={styles.statCard}>
          <div className={styles.statValue}>{picks.length}</div>
          <div className={styles.statLabel}>Profitable Picks</div>
        </div>
      </div>

      {dashboard.alerts.length > 0 && (
        <section className={styles.section}>
          <h2>Alerts</h2>
          {dashboard.alerts.map((a, i) => (
            <div key={i} className={`${styles.alert} ${styles[a.severity]}`}>
              <strong>{a.title}</strong> — {a.detail}
            </div>
          ))}
        </section>
      )}

      <section className={styles.section}>
        <h2>Recent Arrivals</h2>
        {recent.length === 0
          ? <p className={styles.empty}>No cars seen yet.</p>
          : recent.map(car => (
            <div key={car.id} className={styles.carRow}>
              {car.fresh && <span className={styles.freshBadge}>Fresh</span>}
              {car.is_vag && <span className={styles.vagBadge}>VAG</span>}
              <span>{car.title}</span>
            </div>
          ))}
      </section>

      {picks.length > 0 && (
        <section className={styles.section}>
          <h2>Profitable Picks ({picks.length})</h2>
          {picks.map((p, i) => (
            <div key={i} className={styles.pickRow}
                 style={{ borderLeftColor: marginColour(p.margin_pct) }}>
              <span className={styles.pickLabel}>
                {p.part_name}
                <span className={styles.pickCar}> on {p.car_title}</span>
              </span>
              <span className={styles.pickMargin}
                    style={{ color: marginColour(p.margin_pct) }}>
                £{p.margin_cash.toFixed(2)} / {p.margin_pct.toFixed(1)}%
              </span>
            </div>
          ))}
        </section>
      )}
    </div>
  )
}
