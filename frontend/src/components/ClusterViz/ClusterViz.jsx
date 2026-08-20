import { motion } from 'framer-motion'
import { toRoman } from '../../utils/helpers'
import styles from './ClusterViz.module.css'

const PILLAR_COLORS = ['#2a4a8a', '#c8281e', '#6b3fa0', '#1a7a52', '#b5830a']

export default function ClusterViz({ data }) {
  if (!data) return null
  const { pillars = [], noise_article_count = 0 } = data

  return (
    <div className={styles.wrap}>
      <div className={styles.pillarsGrid}>
        {pillars.map((pillar, i) => {
          const color = PILLAR_COLORS[i % PILLAR_COLORS.length]
          const toneBadgeColor =
            (pillar.avg_tone ?? 0) <= -3.0 ? '#c8281e'
            : (pillar.avg_tone ?? 0) >= 3.0 ? '#1a7a52'
            : '#2a4a8a'

          const articles = Array.isArray(pillar.articles) && pillar.articles.length > 0
            ? pillar.articles
            : (pillar.representative_urls || []).map((url, idx) => ({
                id: `rep-${idx}`,
                title: 'Representative Perspective Article',
                source: 'External Source',
                url,
                excerpt: '',
              }))

          return (
            <motion.div
              key={pillar.cluster_id}
              className={styles.pillar}
              style={{ '--pillar-color': color }}
              initial={{ opacity: 0, y: 16 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{
                delay: i * 0.1,
                type: 'spring',
                stiffness: 340,
                damping: 28,
              }}
            >
              <div
                className={styles.pillarTopRule}
                style={{ background: color }}
              />
              <div className={styles.pillarHead}>
                <span className={styles.pillarNum}>
                  Perspective {toRoman(i + 1)}
                </span>
                <span className={styles.pillarCount}>
                  {pillar.article_count} articles
                </span>
              </div>

              {pillar.stance_label && (
                <div className={styles.stanceTitle}>
                  {pillar.stance_label}
                </div>
              )}

              {/* Tone & Stance Badge */}
              <div className={styles.metaRow}>
                <span
                  className={styles.toneBadge}
                  style={{ color: toneBadgeColor, borderColor: toneBadgeColor }}
                >
                  {pillar.tone_label || 'Analytical Stance'}
                  {pillar.avg_tone !== null && pillar.avg_tone !== undefined && ` (${pillar.avg_tone > 0 ? '+' : ''}${pillar.avg_tone})`}
                </span>
              </div>

              {/* Distinguishing Entities */}
              {Array.isArray(pillar.top_entities) && pillar.top_entities.length > 0 && (
                <div className={styles.entitiesBlock}>
                  <span className={styles.metaLabel}>Key Focus:</span>
                  <div className={styles.entityTags}>
                    {pillar.top_entities.slice(0, 4).map((ent, idx) => (
                      <span key={idx} className={styles.entityTag}>{ent}</span>
                    ))}
                  </div>
                </div>
              )}

              {/* Media Outlets */}
              {Array.isArray(pillar.publishers) && pillar.publishers.length > 0 && (
                <div className={styles.publishersRow}>
                  <span className={styles.metaLabel}>Outlets:</span>
                  <span className={styles.publishersList}>
                    {pillar.publishers.slice(0, 4).join(', ')}
                  </span>
                </div>
              )}

              {/* Divergence from Anchor */}
              <div className={styles.divRow}>
                <span className={styles.divLabel}>Divergence</span>
                <div className={styles.divTrack}>
                  <motion.div
                    className={styles.divFill}
                    initial={{ width: 0 }}
                    whileInView={{ width: `${Math.min((pillar.divergence_score ?? 0) * 100, 100)}%` }}
                    viewport={{ once: true }}
                    transition={{ delay: i * 0.1 + 0.3, duration: 0.7, ease: [0.34, 1.56, 0.64, 1] }}
                  />
                </div>
                <span className={styles.divVal}>{(pillar.divergence_score ?? 0).toFixed(3)}</span>
              </div>

              {/* Original Articles List */}
              <div className={styles.articlesSection}>
                <div className={styles.articlesHeader}>Articles in this View:</div>
                <div className={styles.articlesList}>
                  {articles.map((art) => (
                    <a
                      key={art.id || art.url}
                      href={art.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className={styles.articleCard}
                    >
                      <div className={styles.artTitleRow}>
                        <span className={styles.artTitle}>{art.title}</span>
                        <span className={styles.extIcon}>↗</span>
                      </div>
                      <div className={styles.artMeta}>
                        <span className={styles.artSource}>{art.source}</span>
                        {art.avg_tone !== null && art.avg_tone !== undefined && (
                          <span className={styles.artTone}>
                            Tone: {art.avg_tone > 0 ? '+' : ''}{art.avg_tone}
                          </span>
                        )}
                      </div>
                      {art.excerpt && (
                        <p className={styles.artExcerpt}>{art.excerpt}</p>
                      )}
                    </a>
                  ))}
                </div>
              </div>
            </motion.div>
          )
        })}
      </div>
      {noise_article_count > 0 && (
        <div className={styles.noiseNote}>
          {noise_article_count} unclustered articles excluded from analysis
        </div>
      )}
    </div>
  )
}
