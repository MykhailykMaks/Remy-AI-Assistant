import { useId } from 'react'
import './firefly.css'

// Joint and sprite coordinates are in the original illustration's 640px viewBox.
export function Firefly({ className = '' }: { className?: string }) {
  const id = useId().replace(/:/g, '')
  const paint = (name: string) => 'url(#' + id + name + ')'
  const sprite = '#' + id + 'art'
  return (
    <svg className={'firefly ' + className} viewBox="0 0 640 640" aria-hidden="true">
      <defs>
        <image id={id+'art'} href="/firefly.png" width="640" height="640"/>
        <clipPath id={id+'body'}>
          <path d="M100 0H506V161L536 242 515 316 458 352 Q444 384 440 442 L431 505 396 532 398 608 130 622 153 481 183 449 Q185 377 168 352 L116 313 90 231Z"/>
        </clipPath>
        <clipPath id={id+'left'}>
          <path d="M55 385L138 367 173 347 195 442 125 509H55Z"/>
        </clipPath>
        <clipPath id={id+'right'}>
          <path d="M453 348L567 372V520H475L431 440Z"/>
        </clipPath>
        <radialGradient id={id+'glass'}>
          <stop offset=".6" stopColor="#07382d"/>
          <stop offset="1" stopColor="#07382d" stopOpacity="0"/>
        </radialGradient>
        <radialGradient id={id+'glow'}>
          <stop stopColor="#6cffa1" stopOpacity=".85"/>
          <stop offset="1" stopColor="#35ff94" stopOpacity="0"/>
        </radialGradient>
        <linearGradient id={id+'iris'} x2="0" y2="1">
          <stop stopColor="#72f5ad"/><stop offset="1" stopColor="#effff4"/>
        </linearGradient>
        <linearGradient id={id+'sun'} x2="0" y2="1">
          <stop stopColor="#8cec99"/><stop offset="1" stopColor="#faffda"/>
        </linearGradient>
      </defs>
      <g className="fly-pose">
        <g className="fly-left"><use href={sprite} clipPath={paint('left')}/></g>
        <g className="fly-right"><use href={sprite} clipPath={paint('right')}/></g>
        <use href={sprite} clipPath={paint('body')}/>
        {[243,389].map((x,i) => (
          <g key={x} transform={'translate(' + x + ' ' + (i ? 246 : 248) + ')'}>
            <ellipse rx="61" ry="65" fill={paint('glass')}/>
            <g className="fly-gaze">
              <g className="fly-focus">
                <ellipse className="fly-glow" rx="52" ry="58" fill={paint('glow')}/>
                <g className="fly-blink">
                  <ellipse rx="21" ry="31" stroke="#d5ffdc" strokeWidth="1.4" fill={paint(i ? 'sun' : 'iris')}/>
                  <ellipse cx="-6" cy="-13" rx="7.5" ry="10" fill="white" transform="rotate(14)"/>
                </g>
              </g>
            </g>
          </g>
        ))}
      </g>
      {[[96,345,30],[533,150,26],[430,549,26]].map(([x,y,r],i) => (
        <g key={x} transform={'translate(' + x + ' ' + y + ')'}>
          <clipPath id={id+'orb'+i}><circle r={r}/></clipPath>
          <g className={'fly-orb orb-' + i}>
            <g clipPath={paint('orb'+i)}><use href={sprite} x={-x} y={-y}/></g>
          </g>
        </g>
      ))}
    </svg>
  )
}
