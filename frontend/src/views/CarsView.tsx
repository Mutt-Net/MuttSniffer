import type { Car } from '../types'
import styles from './CarsView.module.css'

interface Props {
  cars: Car[]
  onSelectCar: (id: number) => void
}

export default function CarsView({ cars, onSelectCar }: Props) {
  return (
    <div className={styles.view}>
      <h1>Cars ({cars.length})</h1>
      {cars.length === 0
        ? <p className={styles.empty}>No cars seen yet.</p>
        : (
          <div className={styles.list}>
            {cars.map(car => (
              <button
                key={car.id}
                className={`${styles.carRow}${car.removed_at ? ` ${styles.removed}` : ''}`}
                onClick={() => onSelectCar(car.id)}
              >
                <div className={styles.carMeta}>
                  {car.fresh && <span className={styles.freshBadge}>Fresh</span>}
                  {car.removed_at && <span className={styles.goneBadge}>Gone</span>}
                  <span className={styles.carTitle}>{car.title}</span>
                  <span className={styles.carDetails}>{car.details}</span>
                </div>
                <span className={styles.carDate}>
                  {new Date(car.first_seen).toLocaleDateString('en-GB')}
                </span>
              </button>
            ))}
          </div>
        )}
    </div>
  )
}
