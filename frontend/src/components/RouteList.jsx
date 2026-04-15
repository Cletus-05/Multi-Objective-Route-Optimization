import RouteCard from './RouteCard.jsx'
import styles from './RouteList.module.css'

export default function RouteList({ routes, selectedRoute, hoveredRoute, onSelect, onHover }) {
  return (
    <div className={styles.routeList}>
      <div className={styles.header}>
        <span className={styles.headerLabel}>OPTIMAL ROUTES</span>
        <span className={styles.headerCount}>{routes.length} found</span>
      </div>
      <div className={styles.cards}>
        {routes.map((route, index) => (
          <RouteCard
            key={route.id}
            route={route}
            isSelected={selectedRoute === route.id}
            isHovered={hoveredRoute === route.id}
            isDimmed={selectedRoute !== null && selectedRoute !== route.id}
            index={index}
            onSelect={() => onSelect(route.id)}
            onHover={() => onHover(route.id)}
            onLeave={() => onHover(null)}
          />
        ))}
      </div>
    </div>
  )
}
