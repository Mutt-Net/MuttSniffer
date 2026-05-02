import { useState, useMemo } from 'react'
import type { PartWithMargin } from '../types'
import { marginColour, formatMargin } from '../margin'
import styles from './PartsView.module.css'

interface Props {
  parts: PartWithMargin[]
  onRefreshPart: (partId: number) => void
}

export default function PartsView({ parts, onRefreshPart }: Props) {
  const [categoryFilter, setCategoryFilter] = useState('')

  const categories = useMemo(
    () => Array.from(new Set(parts.map(p => p.category))).sort(),
    [parts]
  )

  const filtered = useMemo(() => {
    const list = categoryFilter ? parts.filter(p => p.category === categoryFilter) : parts
    return [...list].sort((a, b) => {
      if (a.margin_pct === null) return 1
      if (b.margin_pct === null) return -1
      return b.margin_pct - a.margin_pct
    })
  }, [parts, categoryFilter])

  return (
    <div className={styles.view}>
      <div className={styles.header}>
        <h1>Parts Catalogue</h1>
        <select
          value={categoryFilter}
          onChange={e => setCategoryFilter(e.target.value)}
          className={styles.filter}
        >
          <option value="">All Categories</option>
          {categories.map(c => <option key={c} value={c}>{c}</option>)}
        </select>
      </div>

      <table className={styles.table}>
        <thead>
          <tr>
            <th>Part</th>
            <th>Category</th>
            <th>Pull Price</th>
            <th>eBay Avg</th>
            <th>Margin</th>
            <th>Last Scraped</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {filtered.map(part => (
            <tr key={part.id}>
              <td>{part.name}</td>
              <td className={styles.secondary}>{part.category}</td>
              <td>£{part.pull_price.toFixed(2)}</td>
              <td>{part.ebay_avg !== null ? `£${part.ebay_avg.toFixed(2)}` : '—'}</td>
              <td style={{ color: marginColour(part.margin_pct), fontWeight: 600 }}>
                {formatMargin(part.margin_cash, part.margin_pct)}
              </td>
              <td className={styles.secondary}>
                {part.last_scraped
                  ? new Date(part.last_scraped).toLocaleDateString('en-GB')
                  : '—'}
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
