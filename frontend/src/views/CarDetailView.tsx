import type { CarDetail } from '../types'
import { marginColour, formatMargin } from '../margin'
import styles from './CarDetailView.module.css'

interface Props {
  car: CarDetail
  onRefreshPart: (partId: number) => void
  onBack: () => void
}

export default function CarDetailView({ car, onRefreshPart, onBack }: Props) {
  return (
    <div className={styles.view}>
      <button className={styles.backBtn} onClick={onBack}>← Cars</button>

      <div className={styles.carHeader}>
        {car.fresh && <span className={styles.freshBadge}>Fresh</span>}
        <h1>{car.title}</h1>
        <p className={styles.details}>{car.details}</p>
        <a href={car.url} target="_blank" rel="noreferrer" className={styles.link}>
          View on U-Pick-It ↗
        </a>
      </div>

      <table className={styles.table}>
        <thead>
          <tr>
            <th>Part</th>
            <th>Category</th>
            <th>Pull Price</th>
            <th>eBay Avg</th>
            <th>Margin</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {car.parts.map(part => (
            <tr key={part.id}>
              <td>{part.name}</td>
              <td className={styles.secondary}>{part.category}</td>
              <td>£{part.pull_price.toFixed(2)}</td>
              <td>{part.ebay_avg !== null ? `£${part.ebay_avg.toFixed(2)}` : '—'}</td>
              <td style={{ color: marginColour(part.margin_pct), fontWeight: 600 }}>
                {formatMargin(part.margin_cash, part.margin_pct)}
              </td>
              <td>
                <button className={styles.refreshBtn} onClick={() => onRefreshPart(part.id)}>
                  Refresh
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
