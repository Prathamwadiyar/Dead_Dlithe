const NAV_ITEMS = [
  { label: 'Platform', href: '#platform' },
  { label: 'Documentation', href: '#documentation' },
  { label: 'GitHub', href: 'https://github.com', external: true },
] as const;

export function Navbar() {
  return (
    <header className="nav-reveal fixed inset-x-0 top-0 z-20 flex items-center justify-between px-6 py-6 sm:px-10 md:px-14">
      <a
        href="/"
        className="text-sm font-bold tracking-[0.26em] text-white uppercase transition-opacity hover:opacity-80 focus:outline-none focus-visible:ring-2 focus-visible:ring-white/60 rounded-sm"
      >
        ATLAS
      </a>

      <nav aria-label="Primary Navigation" className="flex items-center gap-6 sm:gap-8 md:gap-10">
        {NAV_ITEMS.map((item) => (
          <a
            key={item.label}
            href={item.href}
            {...('external' in item && item.external
              ? { target: '_blank', rel: 'noopener noreferrer' }
              : {})}
            className="text-xs sm:text-sm font-medium tracking-wide text-white/75 transition-colors duration-200 hover:text-white focus:outline-none focus-visible:ring-2 focus-visible:ring-white/60 rounded-sm"
          >
            {item.label}
          </a>
        ))}
      </nav>
    </header>
  );
}
