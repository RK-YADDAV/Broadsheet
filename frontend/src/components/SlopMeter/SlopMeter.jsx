import { useEffect, useState } from 'react'
import { motion, useSpring, useMotionValue, useTransform, AnimatePresence } from 'framer-motion'
import { slopColor, slopLabel } from '../../utils/helpers'
import styles from './SlopMeter.module.css'

export default function SlopMeter({ score, details }) {
  const [isExpanded, setIsExpanded] = useState(false)
  const hasScore = typeof score === 'number' && !Number.isNaN(score)
  const raw = useMotionValue(0)
  const spring = useSpring(raw, { stiffness: 100, damping: 22, restDelta: 0.001 })
  const needleLeft = useTransform(spring, [0, 1], ['0%', '100%'])
  const fillWidth  = useTransform(spring, [0, 1], ['0%', '100%'])

  useEffect(() => {
    const t = setTimeout(() => raw.set(hasScore ? score : 0), 120)
    return () => clearTimeout(t)
  }, [score, hasScore])

  const color = slopColor(score)
  const pct   = hasScore ? Math.round(score * 100) : 'N/A'

  const statusLabel =
    !hasScore ? 'Insufficient Content for Reliable Analysis' :
    score < 0.3 ? 'Predominantly Human-Written' :
    score < 0.7 ? 'Mixed — Verify Claims Independently' :
                  'High AI-Generated Content Detected'

  return (
    <div className={styles.wrap}>
      <div className={styles.header}>
        <span>Content Integrity Analysis</span>
        <span className={styles.scoreNum} style={{ color }}>{hasScore ? `${pct}%` : pct}</span>
      </div>

      <div className={styles.trackOuter}>
        <div className={styles.trackGradient} />
        <motion.div className={styles.trackFill} style={{ width: fillWidth }} />
        <motion.div className={styles.needle} style={{ left: needleLeft }} />
      </div>

      <div className={styles.legend}>
        <span>Human Written</span>
        <span>AI Generated</span>
      </div>

      <div className={styles.statusRow}>
        <div className={styles.statusLine} style={{ color }}>
          <div className={styles.statusDot} style={{ background: color }} />
          {statusLabel}
        </div>
        {details && (
          <button
            type="button"
            className={styles.detailsToggle}
            onClick={() => setIsExpanded(prev => !prev)}
          >
            {isExpanded ? 'Hide Signals ▲' : 'Explain Signals ▼'}
          </button>
        )}
      </div>

      <AnimatePresence>
        {isExpanded && details && (
          <motion.div
            className={styles.detailsPanel}
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.25 }}
          >
            <div className={styles.signalsGrid}>
              <div className={styles.signalItem}>
                <span className={styles.signalLabel}>Sentence Burstiness</span>
                <span className={styles.signalVal}>{Math.round((details.burstiness_score || 0) * 100)}%</span>
              </div>
              <div className={styles.signalItem}>
                <span className={styles.signalLabel}>4-Gram Repetition</span>
                <span className={styles.signalVal}>{Math.round((details.repetition_ratio || 0) * 100)}%</span>
              </div>
              <div className={styles.signalItem}>
                <span className={styles.signalLabel}>Entity Density</span>
                <span className={styles.signalVal}>{Math.round((details.entity_density || 0) * 100)}%</span>
              </div>
              <div className={styles.signalItem}>
                <span className={styles.signalLabel}>Passive Voice Ratio</span>
                <span className={styles.signalVal}>{Math.round((details.passive_voice_ratio || 0) * 100)}%</span>
              </div>
              <div className={styles.signalItem}>
                <span className={styles.signalLabel}>Length Uniformity</span>
                <span className={styles.signalVal}>{Math.round((details.uniformity_score || 0) * 100)}%</span>
              </div>
            </div>

            {Array.isArray(details.l2_reasons) && details.l2_reasons.length > 0 && (
              <div className={styles.reasonsList}>
                <span className={styles.reasonsTitle}>Diagnostic Reasoning:</span>
                <ul>
                  {details.l2_reasons.map((r, i) => (
                    <li key={i}>{r}</li>
                  ))}
                </ul>
              </div>
            )}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}
