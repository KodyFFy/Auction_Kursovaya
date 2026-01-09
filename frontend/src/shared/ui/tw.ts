export const tw = {

  muted: 'text-[color:var(--muted)]',
  subtle: 'text-[color:var(--subtle)]',

  card: 'aa-card',
  cardHover: 'aa-card-hover',

  input:
    'w-full rounded-[14px] bg-white/5 border border-white/10 px-3 py-2 text-sm text-white/90 ' +
    'placeholder:text-white/30 outline-none focus:border-white/20',

  btnBase:
    'inline-flex items-center justify-center gap-2 select-none cursor-pointer ' +
    'rounded-[14px] px-3 py-2 text-sm border transition ' +
    'disabled:opacity-50 disabled:cursor-not-allowed',
  btnHoverLift: 'hover:-translate-y-[1px] active:translate-y-0',
  btnGhost: 'bg-white/10 border-white/10 text-white/85 hover:bg-white/15 hover:border-white/20',
  btnOutline: 'bg-transparent border-white/20 text-white/80 hover:bg-white/5 hover:border-white/25',
  btnPrimary: 'bg-[color:rgba(16,185,129,0.90)] border-[color:rgba(16,185,129,0.65)] text-[#05110d] font-semibold hover:bg-[color:rgba(16,185,129,1.0)] hover:border-[color:rgba(16,185,129,0.95)]',
  btnDanger: 'bg-[color:rgba(251,113,133,0.92)] border-[color:rgba(251,113,133,0.65)] text-[#12060b] font-semibold hover:bg-[color:rgba(251,113,133,1.0)] hover:border-[color:rgba(251,113,133,0.95)]',
}
