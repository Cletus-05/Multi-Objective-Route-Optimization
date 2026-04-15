import { useState } from 'react'
import { submitFeedback } from '../services/api.js'
import styles from './FeedbackButton.module.css'

export default function FeedbackButton({ routeId, preference }) {
  const [rating, setRating]     = useState(0)
  const [hovered, setHovered]   = useState(0)
  const [submitted, setSubmitted] = useState(false)
  const [error, setError]       = useState(null)

  const handleRate = async (stars) => {
    if (submitted) return
    setRating(stars)
    try {
      await submitFeedback({ routeId, rating: stars, preference })
      setSubmitted(true)
    } catch {
      setError('Could not save feedback')
      setTimeout(() => setError(null), 3000)
    }
  }

  if (submitted) {
    return (
      <div className={styles.submitted}>
        <span className={styles.checkmark}>✓</span>
        <span>Thanks! GNN updated.</span>
      </div>
    )
  }

  return (
    <div className={styles.wrapper}>
      <span className={styles.label}>Rate this route:</span>
      <div className={styles.stars}>
        {[1, 2, 3, 4, 5].map(star => (
          <button
            key={star}
            className={styles.star}
            style={{ color: star <= (hovered || rating) ? '#ffb800' : 'var(--text-muted)' }}
            onClick={() => handleRate(star)}
            onMouseEnter={() => setHovered(star)}
            onMouseLeave={() => setHovered(0)}
          >
            ★
          </button>
        ))}
      </div>
      {error && <span className={styles.error}>{error}</span>}
    </div>
  )
}
