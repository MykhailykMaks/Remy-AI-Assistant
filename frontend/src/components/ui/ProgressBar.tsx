// ProgressBar — показывает прогресс использования лимита
interface ProgressBarProps {
  used: number
  total: number
  label?: string
  colorClass?: string
  hideLabel?: boolean
}

export const ProgressBar: React.FC<ProgressBarProps> = ({
  used,
  total,
  label = '',
  colorClass = 'bg-accent',
  hideLabel = false,
}) => {
  const percent = total > 0 ? Math.min((used / total) * 100, 100) : 0
  const isWarning = percent >= 80
  const isDanger = percent >= 95

  const barColor = isDanger
    ? 'bg-danger'
    : isWarning
    ? 'bg-warning'
    : colorClass

  return (
    <div className="space-y-1.5">
      {!hideLabel && (
        <div className="flex justify-between items-center">
          <span className="text-sm font-medium text-text-secondary">{label}</span>
          <span className={`text-xs font-semibold tabular-nums ${
            isDanger ? 'text-danger' : isWarning ? 'text-warning' : 'text-text-primary'
          }`}>
            {used}/{total}
          </span>
        </div>
      )}
      <div className="h-1.5 bg-bg-elevated rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-500 ${barColor}`}
          style={{ width: `${percent}%` }}
        />
      </div>
    </div>
  )
}
