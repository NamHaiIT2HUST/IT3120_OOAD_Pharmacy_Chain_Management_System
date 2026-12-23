import React from 'react'

export function BrandMark({ className = 'w-9 h-9' }) {
  return (
    <svg
      viewBox="0 0 40 40"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-label="PCMS Logo"
    >
      <defs>
        <linearGradient id="pcmsBg" x1="4" y1="2" x2="36" y2="38" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#34d399" />
          <stop offset="50%" stopColor="#10b981" />
          <stop offset="100%" stopColor="#0f766e" />
        </linearGradient>
        <linearGradient id="pcmsHighlight" x1="20" y1="2" x2="20" y2="20" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#ffffff" stopOpacity="0.28" />
          <stop offset="100%" stopColor="#ffffff" stopOpacity="0" />
        </linearGradient>
      </defs>

      {/* Rounded medical shield container */}
      <rect x="2" y="2" width="36" height="36" rx="11" fill="url(#pcmsBg)" />
      <rect x="2.75" y="2.75" width="34.5" height="34.5" rx="10.25" stroke="white" strokeOpacity="0.22" strokeWidth="1.5" />
      <path d="M5 13C5 7.477 9.477 3 15 3H25C30.523 3 35 7.477 35 13V15C28 18 12 18 5 15V13Z" fill="url(#pcmsHighlight)" />

      {/* Modern Pharmacy Cross with subtle organic corner cut */}
      <path
        d="M17.5 10.5C17.5 9.67157 18.1716 9 19 9H21C21.8284 9 22.5 9.67157 22.5 10.5V17.5H29.5C30.3284 17.5 31 18.1716 31 19V21C31 21.8284 30.3284 22.5 29.5 22.5H22.5V29.5C22.5 30.3284 21.8284 31 21 31H19C18.1716 31 17.5 30.3284 17.5 29.5V22.5H10.5C9.67157 22.5 9 21.8284 9 21V19C9 18.1716 9.6716 17.5 10.5 17.5H17.5V10.5Z"
        fill="white"
      />
      {/* Accent pulse dot at center */}
      <circle cx="20" cy="20" r="2.3" fill="#0f766e" />
    </svg>
  )
}

export default function BrandLogo({ compact = false }) {
  return (
    <div className="flex items-center gap-2.5 select-none">
      <BrandMark className={compact ? 'w-8 h-8 shrink-0 drop-shadow-sm' : 'w-10 h-10 shrink-0 drop-shadow-sm'} />
      <div className="leading-none">
        <div className="flex items-center gap-1.5">
          <span className="font-extrabold tracking-tight text-white text-[15px]">PCMS</span>
          <span className="text-[9px] font-bold uppercase tracking-wider px-1.5 py-0.5 rounded bg-emerald-500/20 text-emerald-300 border border-emerald-400/30">
            GPP
          </span>
        </div>
        <div className="text-[10px] text-slate-400 font-medium mt-0.5 tracking-wide">
          Pharmacy Chain
        </div>
      </div>
    </div>
  )
}
